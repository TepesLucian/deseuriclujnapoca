"""Client for the Cluj-Napoca waste collection lookup (e-primariaclujnapoca.ro/deseuri)."""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser
import logging
import time

import aiohttp

from .const import ISSUES_URL
from .schedule import normalize

_LOGGER = logging.getLogger(__name__)

# The only address this integration ever contacts. Redirects are not followed,
# so the street name can't be forwarded anywhere else.
SEARCH_URL = "https://e-primariaclujnapoca.ro/deseuri/search-new.php"
REQUEST_TIMEOUT = 30
EXPECTED_COLUMNS = 8
# The site's column headers, normalized. Columns are read by position, so a
# change here means the schedule could be read into the wrong fields.
EXPECTED_HEADER = (
    "tip client",
    "denumire artera",
    "zi colectare deseu rezidual",
    "schimb/interval colectare deseu rezidual",
    "zi colectare reciclabil - carton",
    "zi colectare reciclabil - plastic metal",
    "zi colectare reciclabil - sticla",
    "schimb/interval colectare deseu reciclabil",
)

# Header layouts already warned about, so the warning isn't repeated every check.
_warned_headers: set[tuple[str, ...]] = set()


def excerpt(text: str, limit: int = 150) -> str:
    """The start of a text on one line, for log messages."""
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def describe_error(err: BaseException) -> str:
    """A readable reason for a network error (some have an empty message)."""
    if isinstance(err, TimeoutError):
        return f"no answer within {REQUEST_TIMEOUT} seconds"
    text = str(err).strip()
    return f"{type(err).__name__}: {text}" if text else type(err).__name__


class DeseuriError(Exception):
    """Base error."""


class DeseuriConnectionError(DeseuriError):
    """The site could not be reached or returned an error."""


class DeseuriParseError(DeseuriError):
    """The site answered with something we do not understand."""


@dataclass(frozen=True)
class ScheduleRow:
    """One row of the site's results table."""

    client_type: str  # "CS" (houses) or "AP" (apartment blocks)
    street: str
    residual_days: str
    residual_shift: str
    paper_days: str
    plastic_days: str
    glass_days: str
    recycling_shift: str

    @classmethod
    def from_cells(cls, cells: list[str]) -> ScheduleRow:
        return cls(*cells[:EXPECTED_COLUMNS])

    @property
    def key(self) -> tuple[str, str]:
        """Identifies the street and client type (several rows may share it)."""
        return (self.client_type, self.street)


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self.saw_table = False
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self.saw_table = True
        elif tag == "tr":
            self._row = []
        elif tag == "td" and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self._row is not None and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)


def parse_results(html: str) -> list[ScheduleRow]:
    """Parse the HTML fragment returned by the search endpoint."""
    parser = _TableParser()
    parser.feed(html)
    parser.close()
    if not parser.saw_table:
        raise DeseuriParseError(
            "the site's answer has no results table, so its page format may have "
            f"changed ({len(html)} characters, starting with: {excerpt(html)!r}). "
            f"If this keeps happening, please report it at {ISSUES_URL}"
        )

    rows: list[ScheduleRow] = []
    skipped: list[list[str]] = []
    for cells in parser.rows:
        if cells and normalize(cells[0]) == EXPECTED_HEADER[0]:
            _check_header(cells)
            continue
        if len(cells) < EXPECTED_COLUMNS:
            skipped.append(cells)
            continue
        rows.append(ScheduleRow.from_cells(cells))
    if skipped:
        _LOGGER.debug(
            "Skipped %d table rows with fewer than %d cells, e.g. %s",
            len(skipped),
            EXPECTED_COLUMNS,
            skipped[0],
        )
    return rows


def _check_header(cells: list[str]) -> None:
    header = tuple(normalize(c) for c in cells)
    if header == EXPECTED_HEADER or header in _warned_headers:
        return
    _warned_headers.add(header)
    _LOGGER.warning(
        "The columns of the schedule table on e-primariaclujnapoca.ro have changed, "
        "so collection days may be read into the wrong calendars. Expected %s, got %s. "
        "Please report this at %s",
        list(EXPECTED_HEADER),
        list(header),
        ISSUES_URL,
    )


class DeseuriClient:
    """Fetch schedules from the site."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def search(self, query: str) -> list[ScheduleRow]:
        """Search streets containing `query` (diacritics are stripped, as the site expects).

        Sends only the search text, the same two form fields as the site's own
        search box, and only to SEARCH_URL.
        """
        term = normalize(query)
        started = time.monotonic()
        try:
            async with self._session.post(
                SEARCH_URL,
                data={"searchq": term, "campuri": "0"},
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
                allow_redirects=False,
            ) as resp:
                if resp.status != 200:
                    raise DeseuriConnectionError(_status_message(resp))
                html = await resp.text(encoding="utf-8", errors="replace")
        except (aiohttp.ClientError, TimeoutError) as err:
            _LOGGER.debug(
                "Search %r failed after %.1f s: %r", term, time.monotonic() - started, err
            )
            raise DeseuriConnectionError(
                f"could not reach e-primariaclujnapoca.ro ({describe_error(err)})"
            ) from err
        except DeseuriConnectionError as err:
            _LOGGER.debug("Search %r failed: %s", term, err)
            raise
        rows = parse_results(html)
        _LOGGER.debug(
            "Search %r: HTTP 200, %d characters, %d rows, %.1f s",
            term,
            len(html),
            len(rows),
            time.monotonic() - started,
        )
        return rows

    async def search_street(self, query: str) -> list[ScheduleRow]:
        """Search like the site, but also accept a name typed with its prefix.

        "Str. Orastiei" finds nothing on the site, so retry with "Orastiei".
        """
        rows: list[ScheduleRow] = []
        for term in _search_terms(query):
            rows = await self.search(term)
            if rows:
                break
        return rows

    async def get_rows(self, street: str, client_type: str) -> list[ScheduleRow]:
        """Return the rows that exactly match a street name and client type, in site order.

        The site searches the name without its prefix ("Orastiei" finds
        "Str. Orastiei", but "Str. Orastiei" finds nothing), so try the full
        name first and then the name without its first word.
        """
        for query in _search_terms(street):
            rows = await self.search(query)
            matches = [
                r for r in rows if r.street == street and r.client_type == client_type
            ]
            if matches:
                return matches
        return []


def _status_message(resp: aiohttp.ClientResponse) -> str:
    message = f"e-primariaclujnapoca.ro answered HTTP {resp.status}"
    if reason := getattr(resp, "reason", None):
        message += f" {reason}"
    if 300 <= resp.status < 400:
        location = resp.headers.get("Location", "an unknown address")
        message += f" (a redirect to {location}, which is not followed)"
    elif resp.status >= 500:
        message += " (a problem on the city's server; usually temporary)"
    return message


def _search_terms(street: str) -> list[str]:
    terms = [street]
    _, sep, rest = street.strip().partition(" ")
    if sep and rest.strip():
        terms.append(rest.strip())
    return terms

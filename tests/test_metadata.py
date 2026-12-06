"""Checks on manifest, translations, HACS metadata and brand images."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from PIL import Image
import pytest

from custom_components.deseuri_cluj import config_flow
from custom_components.deseuri_cluj.const import (
    CLIENT_TYPE_LABELS,
    DOMAIN,
    EVENT_TITLES,
    LANGUAGES,
    Stream,
    lang,
)

ROOT = Path(__file__).parents[1]
INTEGRATION = ROOT / "custom_components" / DOMAIN


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def keys(tree: Any, prefix: str = "") -> set[str]:
    if not isinstance(tree, dict):
        return {prefix}
    out: set[str] = set()
    for key, value in tree.items():
        out |= keys(value, f"{prefix}.{key}" if prefix else key)
    return out


def leaves(tree: Any) -> dict[str, str]:
    if not isinstance(tree, dict):
        return {"": tree}
    out: dict[str, str] = {}
    for key, value in tree.items():
        for sub, text in leaves(value).items():
            out[f"{key}.{sub}" if sub else key] = text
    return out


# --- manifest / hacs ---------------------------------------------------------------


def test_manifest() -> None:
    manifest = load(INTEGRATION / "manifest.json")
    assert manifest["domain"] == DOMAIN
    assert manifest["config_flow"] is True
    assert manifest["iot_class"] == "cloud_polling"
    assert manifest["requirements"] == []
    assert re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"])
    assert manifest["documentation"].startswith("https://github.com/")
    assert manifest["issue_tracker"] == manifest["documentation"] + "/issues"
    assert all(owner.startswith("@") for owner in manifest["codeowners"])
    # hassfest: domain and name first, the rest sorted.
    order = list(manifest)
    assert order[:2] == ["domain", "name"]
    assert order[2:] == sorted(order[2:])


def test_hacs_json() -> None:
    hacs = load(ROOT / "hacs.json")
    assert hacs["name"] == load(INTEGRATION / "manifest.json")["name"]
    assert re.fullmatch(r"\d{4}\.\d+\.\d+", hacs["homeassistant"])
    assert hacs["country"] == ["RO"]


def test_one_integration_only() -> None:
    """HACS requires exactly one integration under custom_components/."""
    dirs = [p for p in (ROOT / "custom_components").iterdir() if p.is_dir() and p.name != "__pycache__"]
    assert [p.name for p in dirs] == [DOMAIN]


def test_license_is_mit() -> None:
    assert (ROOT / "LICENSE").read_text().startswith("MIT License")


# --- translations ------------------------------------------------------------------


def test_english_translation_matches_strings() -> None:
    assert load(INTEGRATION / "translations" / "en.json") == load(INTEGRATION / "strings.json")


@pytest.mark.parametrize("language", ["ro", "hu"])
def test_translation_has_same_keys(language: str) -> None:
    english = load(INTEGRATION / "strings.json")
    other = load(INTEGRATION / "translations" / f"{language}.json")
    assert keys(other) == keys(english)


@pytest.mark.parametrize("language", ["en", "ro", "hu"])
def test_translation_placeholders_match(language: str) -> None:
    english = leaves(load(INTEGRATION / "strings.json"))
    other = leaves(load(INTEGRATION / "translations" / f"{language}.json"))
    for key, text in english.items():
        assert set(re.findall(r"{(\w+)}", other[key])) == set(re.findall(r"{(\w+)}", text)), key
        assert other[key].strip(), key


def test_every_stream_has_a_calendar_name() -> None:
    strings = load(INTEGRATION / "strings.json")
    assert set(strings["entity"]["calendar"]) == {s.value for s in Stream}


def test_every_flow_error_is_translated() -> None:
    strings = load(INTEGRATION / "strings.json")["config"]
    source = Path(config_flow.__file__).read_text()
    errors = set(re.findall(r'errors\[[^\]]+\] = "(\w+)"', source))
    aborts = set(re.findall(r'async_abort\(reason="(\w+)"\)', source)) | {"already_configured"}
    assert errors and errors <= set(strings["error"])
    assert aborts <= set(strings["abort"])


def test_flow_steps_are_translated() -> None:
    strings = load(INTEGRATION / "strings.json")
    source = Path(config_flow.__file__).read_text()
    steps = set(re.findall(r"async_step_(\w+)", source))
    assert steps == set(strings["config"]["step"]) | set(strings["options"]["step"])
    assert set(strings["options"]["step"]) == {"init"}


def test_options_field_is_translated() -> None:
    from custom_components.deseuri_cluj.const import CONF_UPDATE_INTERVAL

    for path in (
        INTEGRATION / "strings.json",
        INTEGRATION / "translations" / "ro.json",
        INTEGRATION / "translations" / "hu.json",
    ):
        step = load(path)["options"]["step"]["init"]
        assert set(step["data"]) == {CONF_UPDATE_INTERVAL}
        assert set(step["data_description"]) == {CONF_UPDATE_INTERVAL}


# --- constants ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("language", "expected"),
    [
        ("ro", "ro"),
        ("ro-RO", "ro"),
        ("RO", "ro"),
        ("hu", "hu"),
        ("hu-HU", "hu"),
        ("en", "en"),
        ("en-GB", "en"),
        ("de", "en"),
        ("r", "en"),
        ("", "en"),
        (None, "en"),
    ],
)
def test_lang(language: str | None, expected: str) -> None:
    assert lang(language) == expected


def test_every_language_has_its_strings() -> None:
    assert set(EVENT_TITLES) == set(CLIENT_TYPE_LABELS) == set(LANGUAGES)
    for language in LANGUAGES:
        assert (INTEGRATION / "translations" / f"{language}.json").is_file()


def test_event_titles_cover_every_stream() -> None:
    for titles in EVENT_TITLES.values():
        assert set(titles) == set(Stream)


def test_client_type_labels() -> None:
    for labels in CLIENT_TYPE_LABELS.values():
        assert set(labels) == {"CS", "AP"}


# --- brand images --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "size"),
    [("icon.png", 256), ("icon@2x.png", 512), ("logo.png", 256), ("logo@2x.png", 512)],
)
def test_brand_image(name: str, size: int) -> None:
    with Image.open(INTEGRATION / "brand" / name) as image:
        assert image.format == "PNG"
        assert image.size == (size, size)
        assert image.mode == "RGBA"
        # Transparent background, trimmed to the artwork.
        assert image.getpixel((0, 0))[3] == 0
        assert image.getbbox() is not None
        bbox = image.getchannel("A").getbbox()
        assert bbox[1] == 0 and bbox[3] == size  # artwork touches top and bottom

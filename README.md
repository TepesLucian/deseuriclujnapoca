<p align="center">
  <img src="custom_components/deseuri_cluj/brand/icon@2x.png" alt="Deșeuri Cluj-Napoca icon" width="160">
</p>

<h1 align="center">Deșeuri Cluj-Napoca for Home Assistant</h1>

<p align="center">
  <b>English</b> | <a href="README.ro.md">Română</a> | <a href="README.hu.md">Magyar</a>
</p>

<p align="center">
  See which days your street's garbage and recycling are collected in Cluj-Napoca, in the Home Assistant calendar.
</p>

<p align="center">
  <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS Custom"></a>
  <a href="https://github.com/TepesLucian/deseuriclujnapoca/actions/workflows/validate.yml"><img src="https://github.com/TepesLucian/deseuriclujnapoca/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://github.com/TepesLucian/deseuriclujnapoca/releases"><img src="https://img.shields.io/github/v/release/TepesLucian/deseuriclujnapoca" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/TepesLucian/deseuriclujnapoca" alt="License: MIT"></a>
</p>

> [!IMPORTANT]
> **This is an unofficial, community project.** It is not made, endorsed, supported or maintained by Primăria Cluj-Napoca (Cluj-Napoca City Hall) or its waste collection operators, and is not associated with them in any way. It only reads the public schedule page at [e-primariaclujnapoca.ro/deseuri](https://e-primariaclujnapoca.ro/deseuri/). If the calendar disagrees with the city's official information, trust the city. Please send problems with this integration to [this repository's issues](https://github.com/TepesLucian/deseuriclujnapoca/issues), not to the City Hall.

> 🤖 **Built with AI.** This project was written with [Claude](https://claude.ai) (Anthropic),
> under human direction. It is tested with an automated test suite and against the live
> e-primariaclujnapoca.ro site. If you'd rather not use AI-assisted software, this
> integration isn't for you.

---

## Contents

- [Features](#features)
- [Installation](#installation)
- [Setup](#setup)
- [Options](#options)
- [What you get](#what-you-get)
- [Schedule change notifications](#schedule-change-notifications)
- [Privacy](#privacy)
- [How the schedule is read](#how-the-schedule-is-read)
- [Dashboard and automation examples](#dashboard-and-automation-examples)
- [Troubleshooting](#troubleshooting)
  - [Logs](#logs)
  - [Debug logging](#debug-logging)
  - [Diagnostics](#diagnostics)
- [Removing the integration](#removing-the-integration)
- [Development](#development)
- [License](#license)

## Features

- **Four calendars per street:** residual waste, paper and cardboard, plastic and metal, and glass. In the Calendar panel you can colour each one and switch it on or off.
- **Correct hours:** collections with a time window become timed events, e.g. 06:00–18:00. Night shifts (22:00–06:00) run into the next morning.
- **Every schedule style the site uses:** weekly days (`Luni`), several days (`Ma-J-S`, `Marti, Vineri`), daily (`Zilnic L-D`), and fortnightly glass (`Miercuri 1-3`, `Joi 2-4`).
- **Houses and apartment blocks:** they have different schedules, and you pick the right one during setup. The same applies to streets split into parts with their own days.
- **Stays up to date:** the schedule is re-read once a day, so changes the city makes show up on their own. You can [change how often](#options), from every hour to once a week.
- **Tells you when the schedule changes:** a *Schedule change* event entity and a `deseuri_cluj_schedule_changed` event let an automation notify you, e.g. "Glass: Miercuri 1-3 → Joi 2-4". Changes made while Home Assistant was off are caught too.
- **Keeps working when the city's site is down:** the calendars keep the last known schedule, the site is asked again after 30 minutes, and each problem is logged once with a clear reason and what to do. A [diagnostics download](#diagnostics) helps with bug reports.
- **English, Romanian and Hungarian:** setup screens, calendar names and event titles follow your Home Assistant language.
- **Private:** only the street name is sent, and only to the city's own site. No tracking, no other servers. See [Privacy](#privacy).
- **No account, no API key, no extra Python packages.**
- **Works with calendar triggers**, e.g. "remind me the evening before glass collection".

## Installation

### Option 1: HACS (recommended)

Click the button to open this repository in HACS on your Home Assistant:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=TepesLucian&repository=deseuriclujnapoca&category=integration)

Then click **Download** and **restart Home Assistant**.

<details>
<summary>Without the button</summary>

1. Open **HACS** in Home Assistant.
2. Click the **⋮** menu in the top right → **Custom repositories**.
3. Repository: `https://github.com/TepesLucian/deseuriclujnapoca`, Type: **Integration** → **Add**.
4. Search HACS for **Deșeuri Cluj-Napoca**, open it and click **Download**.
5. Restart Home Assistant.

</details>

### Option 2: Manual

1. Download the [latest release](https://github.com/TepesLucian/deseuriclujnapoca/releases) (or clone this repository).
2. Copy the `custom_components/deseuri_cluj` folder into the `custom_components` folder of your Home Assistant configuration directory (the one with `configuration.yaml`). Create `custom_components` if it doesn't exist.
3. Restart Home Assistant.

### Requirements

- Home Assistant **2025.3** or newer.
- Home Assistant **2026.3** or newer to see the integration's own icon. Older versions show a generic placeholder; everything else works the same.
- Home Assistant must be able to reach `https://e-primariaclujnapoca.ro`.

## Setup

After installing and restarting, click:

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=deseuri_cluj)

or go to **Settings → Devices & services → Add integration → Deșeuri Cluj-Napoca**.

1. **Type your street name**, or part of it, and submit:
   - Diacritics and the prefix are optional: `Orăștiei`, `Orastiei` and `Str. Orastiei` all work.
   - Type at least 3 letters. If more than 500 streets match, you'll be asked to type more.
2. **Pick your row.** You see every match with its schedule, e.g.
   `Str. Orastiei — houses — residual Joi · paper Vineri · plastic Luni · glass Miercuri 1-3`
   - **houses** (`CS`, *case*) and **apartment blocks** (`AP`, *blocuri*) are listed separately.
   - Some streets have **several rows of the same type**, for different parts of the street. The site doesn't say which part each row covers, so pick the row whose days match the collections you actually see on your street. If you're unsure, add one and compare it with the next few collections; you can delete it and pick another at any time.
   - If only one row matches, this step is skipped.

To follow several streets (home, parents, office), add the integration again for each one.

> [!NOTE]
> Why isn't the street taken from Home Assistant? Home Assistant only stores your home's coordinates, not a street address. Turning coordinates into a street would mean sending your location to a geocoding service, which this integration avoids (see [Privacy](#privacy)).

## Options

Each street has one option: how often to check the site. Open **Settings → Devices & services → Deșeuri Cluj-Napoca**, then click **Configure** (⚙) on the street.

| Option | Default | Allowed | Meaning |
| --- | --- | --- | --- |
| Check every (hours) | `24` (once a day) | `1` – `168` (one week) | How often the schedule is fetched from e-primariaclujnapoca.ro. The calendars and the [schedule change trigger](#schedule-change-notifications) update after each check. |

A new value applies immediately, with no restart. The integration checks the site once right away, then keeps to the new interval. The city rarely changes schedules, so the one-day default is plenty. A shorter interval only means you hear about a change sooner, at the cost of more requests to the city's site.

To check right now without changing the option, use the **Update entity** action (`homeassistant.update_entity`) on any of the street's entities.

You can also pause automatic checks entirely: open the street's ⋮ menu → **System options** → turn off **Enable polling for changes**.

## What you get

Each street becomes a device with four calendar entities and one [event entity](#schedule-change-notifications):

| Calendar (English) | Calendar (Romanian) | Calendar (Hungarian) | Site column |
| --- | --- | --- | --- |
| Residual waste | Deșeu rezidual | Vegyes hulladék | Zi colectare deseu rezidual |
| Paper and cardboard | Hârtie și carton | Papír és karton | Zi colectare reciclabil - Carton |
| Plastic and metal | Plastic și metal | Műanyag és fém | Zi colectare reciclabil - Plastic Metal |
| Glass | Sticlă | Üveg | Zi colectare reciclabil - Sticla |

Entity IDs are built from the device name, e.g. for *Calea Dorobantilor (houses)*:

```
calendar.calea_dorobantilor_houses_residual_waste
calendar.calea_dorobantilor_houses_paper_and_cardboard
calendar.calea_dorobantilor_houses_plastic_and_metal
calendar.calea_dorobantilor_houses_glass
event.calea_dorobantilor_houses_schedule_change
```

These are the IDs with Home Assistant in English. They are built when you add the street, in Home Assistant's language at the time, so in Romanian or Hungarian they look different (e.g. `calendar.calea_dorobantilor_case_sticla` or `calendar.calea_dorobantilor_hazak_uveg`; see the [Romanian](README.ro.md) and [Hungarian](README.hu.md) READMEs). Look for yours under **Settings → Devices & services → Deșeuri Cluj-Napoca**.

Each calendar's **state** is `on` while a collection is happening and `off` otherwise. Its attributes describe the current or next collection:

| Attribute | Example |
| --- | --- |
| `message` | `Glass` |
| `start_time` | `2026-12-04 22:00:00` |
| `end_time` | `2026-12-05 06:00:00` |
| `all_day` | `false` |
| `location` | `Calea Dorobantilor` |
| `description` | the site's text for the day and shift, plus a link to the site |

**When the site can't be reached:**
- The calendars **keep showing the last known schedule**, so reminders keep working. City schedules rarely change, so it's almost certainly still right.
- The integration tries again in **30 minutes** instead of waiting a whole interval.
- The problem is written to the log once, along with a message when the site answers again. See [Logs](#logs).
- If Home Assistant starts while the site is down, the calendars use the schedule saved before the restart.
- On the very first setup, with no schedule saved yet, Home Assistant retries the setup by itself.

## Schedule change notifications

At every check ([once a day by default](#options)), the integration compares the site's schedule for your street with the last one it saw. If anything differs, it:

1. Fires the street's **Schedule change** event entity (`event.<street>_schedule_change`, *Schimbare program* in Romanian, *Szállítási rend változása* in Hungarian). Its state becomes the time of the change, and its attributes describe what changed.
2. Fires a **`deseuri_cluj_schedule_changed`** event on the Home Assistant event bus, for YAML automations that watch every street at once.
3. Writes the change to the log (info level).

By the time these fire, the calendars already show the new schedule, so an automation can read them straight away.

The last schedule seen is saved in Home Assistant's storage (`.storage/deseuri_cluj.<entry id>`). So a change the city makes while Home Assistant is off is reported at the next start. Nothing fires when you first add a street, or when the site is temporarily unreachable.

Both the entity attributes and the event data contain:

| Key | Example | Meaning |
| --- | --- | --- |
| `street` | `Calea Dorobantilor` | the street |
| `client_type` | `CS` | `CS` houses, `AP` apartment blocks |
| `changes` | `{"glass_days": {"old": "Miercuri 1-3", "new": "Joi 2-4"}}` | each changed field with its old and new site text |
| `streams` | `["glass"]` | affected calendars: `residual`, `paper`, `plastic`, `glass` |
| `summary` | `Glass: Miercuri 1-3 → Joi 2-4` | ready-to-send text, one line per change, in your HA language |

The bus event also has `config_entry_id`. Possible `changes` keys are `residual_days`, `residual_shift`, `paper_days`, `plastic_days`, `glass_days` and `recycling_shift`. A change in `recycling_shift` affects paper, plastic and glass together.

### Notify me when the schedule changes (one street)

In the automation editor, choose the trigger **Entity → State** and pick the *Schedule change* entity. In YAML:

```yaml
automation:
  - alias: "Bins: schedule changed"
    triggers:
      - trigger: state
        entity_id: event.calea_dorobantilor_houses_schedule_change
        not_from: unavailable
    conditions:
      # Only real changes: skip Home Assistant starting up and the site coming back after an outage.
      - condition: template
        value_template: >-
          {{ trigger.from_state is not none
             and trigger.to_state.state not in ['unavailable', 'unknown'] }}
    actions:
      - action: notify.mobile_app_my_phone
        data:
          title: "Garbage schedule changed"
          message: "{{ trigger.to_state.attributes.summary }}"
```

### Notify me when any street's schedule changes

```yaml
automation:
  - alias: "Bins: any schedule changed"
    triggers:
      - trigger: event
        event_type: deseuri_cluj_schedule_changed
    actions:
      - action: persistent_notification.create
        data:
          title: "Schedule changed: {{ trigger.event.data.street }}"
          message: "{{ trigger.event.data.summary }}"
```

### Only when glass changes

```yaml
    triggers:
      - trigger: event
        event_type: deseuri_cluj_schedule_changed
    conditions:
      - condition: template
        value_template: "{{ 'glass' in trigger.event.data.streams }}"
```

To try an automation without waiting for the city, fire a test event from **Developer tools → Events**. Use event type `deseuri_cluj_schedule_changed` and data like:

```yaml
street: Calea Dorobantilor
client_type: CS
changes:
  glass_days:
    old: Vineri
    new: Joi 2-4
streams: [glass]
summary: "Glass: Vineri → Joi 2-4"
```

## Privacy

> [!NOTE]
> **Your street name is sent only to the city's own site, [e-primariaclujnapoca.ro](https://e-primariaclujnapoca.ro/deseuri/). Nothing else about you or your home is sent anywhere.**

### What is sent, and where

The integration makes exactly one kind of request:

| | |
| --- | --- |
| **To** | `https://e-primariaclujnapoca.ro/deseuri/search-new.php`, the city's public schedule search, over HTTPS. Nothing else, ever. |
| **Content** | two form fields, the same as the site's own search box: `searchq` (the street name, lower-case and without diacritics) and `campuri=0` |
| **When** | during setup, after you type the street, and then once per check interval ([once a day by default](#options)) |

- **Only the street name.** During setup that's the text you type. Afterwards it's the street's name as the site lists it, e.g. `Str. Orastiei`, sometimes followed by a second request with just `Orastiei`, because the site ignores prefixes.
- **Never** sent: your house number, your Home Assistant home name, location, coordinates or time zone, your name, or any other personal data.
- **No other servers:** no analytics, telemetry, geocoding or third-party APIs, and no server run by this project's author.
- **Redirects are refused.** If the site ever answered with a redirect to another address, the integration would treat it as an error rather than follow it. So your street can't be passed on to anyone else.
- **No extra software.** The integration needs no additional Python packages and talks to the network only through Home Assistant's built-in HTTP client.
- **Compared with visiting the site in a browser:** the page loads Google Analytics, Google reCAPTCHA and a chat widget. The integration loads none of these. It sends only the search request itself, so those third parties never see your street.

As with any website you visit, the city's server can see your **public IP address**, plus standard HTTP headers that identify the client as Home Assistant and its version. These say nothing about your address. During setup, type only the street name, not your house number. The integration doesn't need it.

### What is stored, and where

Everything stays inside your own Home Assistant:

- the street, its type (houses or blocks) and which row you picked, in the integration's configuration entry;
- the last schedule seen, in `.storage/deseuri_cluj.<entry id>`, so that [schedule changes](#schedule-change-notifications) can be noticed across restarts. It's deleted when you delete the street;
- the street name in calendar events, the schedule change entity's attributes, and log messages. These are local, like all other Home Assistant data.
- The [diagnostics file](#diagnostics) you can download contains the street name. Nothing is uploaded unless you attach the file somewhere yourself.

### Checked by tests

`tests/test_privacy.py` backs every point in this section. It checks that:
- every request made during setup, option changes, refreshes and reloads goes to that one address with only those two fields;
- your home's name, coordinates and a house number never appear in a request;
- redirects are not followed;
- no other part of the code makes network requests or uses another network library.

## How the schedule is read

| Site text | Meaning in the calendar |
| --- | --- |
| `Luni`, `Marti`, `Miercuri`, `Joi`, `Vineri`, `Sambata` | that weekday, every week |
| `Marti, Vineri` | each listed weekday, every week |
| `L-Mi-Vi`, `Ma-J-S` | abbreviated weekdays (L, Ma, Mi, J, Vi, S, D), every week. This is a list, not a range. |
| `Zilnic L-D` | every day, Monday to Sunday |
| `Miercuri 1-3`, `Joi 2-4`, `Vineri 1-3` … | the **1st and 3rd** (or **2nd and 4th**) such weekday of the month |
| `1 / 06:00 - 18:00` | shift 1: a timed event from 06:00 to 18:00 |
| `3 / 22:00 - 06:00` | shift 3: a timed event from 22:00 on the collection day to 06:00 the next morning |
| `1 /`, `2 /`, `3 /` (no hours) | an all-day event |

Times are always Cluj-Napoca time (Europe/Bucharest), including summer time, even if your Home Assistant uses another time zone.

The site doesn't explain its notation. Two readings are **assumptions**:

1. **`1-3` / `2-4`** is read as the Nth occurrence of that weekday in the month. A 5th Wednesday has no glass collection.
2. A **night shift** starts on the listed day at 22:00, not in the night before it.

If your bins are collected on different days than the calendar shows, please [open an issue](https://github.com/TepesLucian/deseuriclujnapoca/issues) with your street and what actually happens.

**Not included:** public holidays, one-off changes, and bulky-waste or special campaigns. The site doesn't list them.

## Dashboard and automation examples

### Calendar card

```yaml
type: calendar
initial_view: listWeek
entities:
  - calendar.calea_dorobantilor_houses_residual_waste
  - calendar.calea_dorobantilor_houses_paper_and_cardboard
  - calendar.calea_dorobantilor_houses_plastic_and_metal
  - calendar.calea_dorobantilor_houses_glass
```

### Reminder before a collection

A [calendar trigger](https://www.home-assistant.io/docs/automation/trigger/#calendar-trigger) fires relative to the event's start. Pick the offset to suit your street's hours:

| Collection starts | Offset for a reminder at 18:00 the evening before | Offset for 20:00 the evening before |
| --- | --- | --- |
| 06:00 (shift 1) | `-12:00:00` | `-10:00:00` |
| 22:00 (shift 3) | `-04:00:00` (18:00 the same day) | `-02:00:00` (20:00 the same day) |
| all day (00:00) | `-06:00:00` | `-04:00:00` |

```yaml
automation:
  - alias: "Bins: reminder before collection"
    triggers:
      - trigger: calendar
        event: start
        entity_id:
          - calendar.calea_dorobantilor_houses_residual_waste
          - calendar.calea_dorobantilor_houses_paper_and_cardboard
          - calendar.calea_dorobantilor_houses_plastic_and_metal
          - calendar.calea_dorobantilor_houses_glass
        offset: "-04:00:00"
    actions:
      - action: notify.mobile_app_my_phone
        data:
          title: "Put the bin out"
          message: >-
            {{ trigger.calendar_event.summary }} is collected tonight
            from {{ as_timestamp(trigger.calendar_event.start) | timestamp_custom('%H:%M') }}.
```

### Is anything collected today?

```yaml
actions:
  - action: calendar.get_events
    target:
      entity_id: calendar.calea_dorobantilor_houses_glass
    data:
      start_date_time: "{{ today_at() }}"
      end_date_time: "{{ today_at() + timedelta(days=1) }}"
    response_variable: glass
  - if: "{{ glass['calendar.calea_dorobantilor_houses_glass'].events | count > 0 }}"
    then:
      - action: notify.mobile_app_my_phone
        data:
          message: "Glass is collected today."
```

## Troubleshooting

| Problem | What to do |
| --- | --- |
| Setup: *No street matches that name* | Type a shorter, distinctive part of the name, e.g. `Dorobantilor` instead of `Calea Dorobantilor nr. 5`. Check the spelling on [the site](https://e-primariaclujnapoca.ro/deseuri/). |
| Setup: *Too many streets match* | Type more of the name. The site returns at most 500 rows. |
| Setup: *Could not reach e-primariaclujnapoca.ro* | The site is down, or Home Assistant has no internet access. The [log](#logs) says which. Try again later. |
| Setup: *The site returned something unexpected* | The site may be under maintenance or have changed. The log shows what it sent back. If it lasts, [open an issue](https://github.com/TepesLucian/deseuriclujnapoca/issues). |
| The schedule seems out of date | Look in the [log](#logs) for errors from this integration. During an outage the calendars keep the last known schedule. To check right away, run the **Update entity** action on one of the street's entities. |
| A calendar has no events | That waste stream has no day listed for your street on the site, or the site uses a day format the integration doesn't know yet. In that case the log has a *cannot understand the … collection days* warning; please report it. |
| Days don't match reality | See [assumptions](#how-the-schedule-is-read). Compare with the site and with the [diagnostics](#diagnostics), then open an issue. |

### Logs

Problems are written to the Home Assistant log: **Settings → System → Logs**, then search for `deseuri_cluj`. Each problem is logged **once**, not at every check, along with a message when it's resolved. Every message starts with the street, so you can tell several streets apart.

| Level | Message (shortened) | Meaning and what to do |
| --- | --- | --- |
| error | `Error fetching Str. X (houses) schedule data: could not reach e-primariaclujnapoca.ro (no answer within 30 seconds). The calendars keep showing the last known schedule; next try in 30 minutes` | The site is down, slow, or unreachable from your network. Nothing to do; it retries by itself. The reason in brackets tells you more, e.g. a DNS or connection error. |
| error | `… answered HTTP 503 (a problem on the city's server; usually temporary)` | The city's server has a problem. It retries by itself. |
| error | `… answered HTTP 302 (a redirect to …, which is not followed)` | The site moved or is showing a maintenance page. For your [privacy](#privacy) the integration doesn't follow it. If it lasts, open an issue. |
| error | `… the site's answer has no results table, so its page format may have changed (… starting with: '…')` | The site sent a page the integration doesn't recognise. The message shows the start of that page. If it lasts more than a day, open an issue with this line. |
| error | `Str. X (houses) is no longer listed on https://e-primariaclujnapoca.ro/deseuri/ …` | The street disappeared from the site, maybe because it was renamed. Check the site. Then delete the street in Home Assistant and add it again. |
| error | `… now has 2 schedules on the site and the one you picked (#3) is gone …` | The city changed how the street is split. Delete the street and add it again to pick the right row. |
| warning | `… you picked schedule #2 for this street, but the site now lists only one; using that one` | The street is no longer split. Nothing to do. |
| warning | `… cannot understand the glass collection days '…' …` | The site uses a new day format, so that calendar is empty. Please open an issue with this line. |
| warning | `The columns of the schedule table on e-primariaclujnapoca.ro have changed …` | The site's table layout changed, so days may land in the wrong calendar. Please open an issue with this line. |
| warning | `… Using the schedule saved before the restart until the site answers …` | Home Assistant started while the site was down. Nothing to do. |
| warning | `Setup: searching for '…' failed: …` | Shown when the setup screen says *Could not reach* or *unexpected*, with the actual reason. |
| info | `… e-primariaclujnapoca.ro answers again; the schedule is up to date` and `Fetching … schedule data recovered` | The problem is resolved. |
| info | `… the schedule changed on e-primariaclujnapoca.ro: Glass: Miercuri 1-3 → Joi 2-4` | The city changed your schedule. See [Schedule change notifications](#schedule-change-notifications). |
| info | `… checking e-primariaclujnapoca.ro every 6 hours from now on` | You changed the [check interval](#options). |

Info messages only appear if your log level includes `info`.

### Debug logging

For full detail (every request with its result, size and duration, and every schedule fetched), turn on debug logging:

1. **Settings → Devices & services → Deșeuri Cluj-Napoca → ⋮ → Enable debug logging**.
2. Reproduce the problem, e.g. run the **Update entity** action on one of the street's calendars, or add a street.
3. Go back to the same menu and choose **Disable debug logging**. Your browser downloads the log file.

Alternatively, in `configuration.yaml` (needs a restart):

```yaml
logger:
  logs:
    custom_components.deseuri_cluj: debug
```

### Diagnostics

**Settings → Devices & services → Deșeuri Cluj-Napoca → ⋮** on the street → **Download diagnostics** gives you a JSON file with:
- the integration version and the street's settings;
- whether the last check worked, when the last successful one was, the last error, and when the next check is due;
- the schedule exactly as the site lists it, and **how each day text was understood** (weekdays, weeks of the month, hours), so a misread schedule is easy to spot;
- the schedule saved for restarts, and the last schedule change.

Please attach it to bug reports. It contains your **street name** (not your house number or location). Edit it out first if you prefer.

## Removing the integration

1. **Settings → Devices & services → Deșeuri Cluj-Napoca** → ⋮ on each street → **Delete**.
2. If you installed with HACS: **HACS → Deșeuri Cluj-Napoca → ⋮ → Remove**. Otherwise delete `custom_components/deseuri_cluj`.
3. Restart Home Assistant.

Deleting a street also deletes its saved schedule from `.storage`.

## Development

```text
custom_components/deseuri_cluj/
├── __init__.py       setup / unload
├── api.py            site client and HTML parser
├── schedule.py       day and shift parsing, date generation (no HA imports)
├── coordinator.py    periodic fetch, picks the chosen row, detects changes
├── changes.py        compares two schedules and describes the difference
├── calendar.py       the four calendar entities
├── event.py          the schedule change event entity
├── entity.py         shared entity base: device info, availability
├── diagnostics.py    the diagnostics download
├── config_flow.py    street search and row picker
├── const.py
├── brand/            icon and logo (shown by HA 2026.3+)
├── strings.json
└── translations/     en, ro, hu
tests/                pytest suite, 100% line and branch coverage (test_privacy.py backs the Privacy section)
scripts/make_icon.py  redraws the brand images
```

Run the tests (Python 3.13):

```sh
uv venv -p 3.13 .venv
uv pip install -r requirements_test.txt
.venv/bin/pytest --cov=custom_components.deseuri_cluj --cov-branch --cov-report=term-missing
```

The tests use a fake copy of the site that behaves like the real one. To also check against the real site (this is what CI does weekly):

```sh
DESEURI_LIVE=1 .venv/bin/pytest tests/test_live.py
```

`tests/fixtures/site_values.json` lists every day and shift format the site used when the integration was written. Each of them is tested to parse.

GitHub Actions runs the tests, the [HACS validation](https://github.com/hacs/action) and [hassfest](https://developers.home-assistant.io/blog/2020/04/16/hassfest/) on every push.

Contributions are welcome. Please add a test with any change.

## License

[MIT](LICENSE) © 2026 Lucian Victor Tepes

This project is not affiliated with, endorsed by or connected to Primăria Cluj-Napoca. The schedule data belongs to its publisher; this integration only displays it.

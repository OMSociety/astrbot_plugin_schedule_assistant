<p align="center"><a href="README.md">中文</a> · <strong>English</strong> · <a href="README_ru.md">Русский</a> · <a href="README_ja.md">日本語</a></p>

<div align="center">

<h1><img src="https://raw.githubusercontent.com/OMSociety/astrbot_plugin_schedule_assistant/main/logo.png" width="192" alt="Schedule Assistant Logo"><br>Schedule Assistant</h1>

**Your considerate schedule keeper** — morning briefing · habit reminders · LLM schedule management · two-way Apple Calendar sync · Notion to-dos

[![Version](https://img.shields.io/github/v/tag/OMSociety/astrbot_plugin_schedule_assistant?label=version&color=blue)](https://github.com/OMSociety/astrbot_plugin_schedule_assistant/releases)
[![AstrBot](https://img.shields.io/badge/AstrBot-%E2%89%A54.30.0-green.svg)](https://github.com/AstrBotDevs/AstrBot)
[![License](https://img.shields.io/badge/license-MIT--NA-orange.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/OMSociety/astrbot_plugin_schedule_assistant)](https://github.com/OMSociety/astrbot_plugin_schedule_assistant/stargazers)
[![Issues](https://img.shields.io/github/issues/OMSociety/astrbot_plugin_schedule_assistant)](https://github.com/OMSociety/astrbot_plugin_schedule_assistant/issues)

[How it works](#how-it-works) • [Quick start](#quick-start) • [Configuration](#configuration) • [LLM tools](#llm-tools) • [Changelog](CHANGELOG.md)

</div>

> Logo from Pixiv Pid: [130776279](https://www.pixiv.net/artworks/130776279)

---

## How it works

Reminders are delivered by AstrBot's proactive Agent mechanism: the plugin assembles the data and a task note at the right time and hands them to an active job; the cron manager wakes the main Agent of the target session, which writes the message with that session's persona and history and sends it through `send_message_to_user`.

Tone therefore follows the persona you configured for the bot; the plugin has no separate persona setting.

All pushes are plain text. A failed delivery is treated as lost for that occurrence; there is no automatic retry and no duplicate catch-up.

### Daily morning briefing

Pushed every morning at a configurable time:

- Current weather and forecast
- Local and Apple schedules within 24 hours from the push time, merged and deduplicated
- Notion to-dos with DDL countdown
- All-day schedules count only on the day of the briefing

The built-in prompts are short task instructions with data; a custom prompt replaces the whole built-in template.

### Habit reminders

| Habit | Default time | Notes |
|-------|--------------|-------|
| Bath | 22:00 | Configurable |
| Sleep | 23:00 | Configurable |
| Water | Every 90 min | Between 09:30 and 21:30 |
| Schedule reminder | N minutes before | Disabled by default |

### Apple iCloud Calendar two-way sync

**Read (Apple to local):**
- Pulls iCloud events into local storage on a timer
- Syncs additions, changes and deletions, with Apple Calendar as the source of truth

**Write (local to Apple):**
- Schedules created through the bot are written to the configured Apple calendar
- Event UIDs are stored for later matching and deduplication
- Each event remembers the calendar it came from, so changes and deletes go back to that calendar instead of adding a copy elsewhere

**How events are read:**
- Only the events inside a window are read (two days for the morning briefing, seven for the periodic sync), one request per calendar each round
- Recurring events are expanded into individual occurrences, and commas, semicolons, backslashes and line breaks in summaries and notes are preserved
- Events that already happened are removed on sync; locally kept calendar events are those inside the window plus future ones
- WebCal feeds are read-only: their events live locally, and edits or deletions are not written back to the feed

**Required fields:**
- `username` — Apple ID email (for example `you@icloud.com`)
- `app_password` — an **app-specific password** from [appleid.apple.com](https://appleid.apple.com), not your login password
- `calendar_id` — target calendar UUID; leave empty for the first one. The available values are listed in the log as `name → UUID`, or take the UUID segment from `.../calendars/<UUID>/`
- `caldav_host` — CalDAV host; defaults to `caldav.icloud.com`. For mainland China accounts use `caldav.icloud.com.cn`; if that still fails, use your partition host such as `pXX-caldav.icloud.com.cn` from the iCloud web calendar sharing link

### Notion to-do sync

Notion to-dos appear in the morning briefing with a DDL countdown. Requests go straight to the official Notion API, and five database tools are exposed to the LLM: read the schema, query with filters, list recent to-dos, create pages and edit properties.

- **Briefing scope:** each database is queried for open entries, skipping 已完成 and 已搁置 by default, keeping only rows due within the next N days or with no due date, sorted by due date
- **Schema detection:** status, title and date properties are located by type and common names, so no fixed property names are required
- **Writes cover every writable type:** text, number, select, multi-select, status, date, checkbox, URL, email, phone, people, files and relation; values maintained by Notion (formula, rollup, created and edited times) are refused with an explanation

---

## Quick start

### 1. Install

AstrBot WebUI → Plugin Market → search for `schedule_assistant`

Requires AstrBot 4.30.0 or later.

> **Note:** Dependencies are declared in `requirements.txt` (`aiohttp`, `python-dateutil`). AstrBot checks and installs missing dependencies when loading the plugin.

### 2. Fill in the session list

Send `/sid` in the session (private chat or group) that should receive reminders and may use the schedule tools, and note the UMO it returns. Then open the plugin configuration → **Basic Settings** → `user_umos` and add one line per session:

```
qq:FriendMessage:123456789
qq:GroupMessage:987654321
```

`platform:message_type:session` (UMO format). Malformed entries are skipped with one warning at startup.

`user_umos` also controls which sessions may use the LLM schedule tools: listed sessions can create, view, update and delete schedules; calls from other sessions return a not-enabled message and write nothing.

A group is treated as an independent user: members share one schedule list, and morning, bath, sleep and water pushes all go to the group. Reminders and tools operate on the group as a whole when the group is listed in `user_umos`, so make sure members know.

### 3. Optional: Notion

1. Open [notion.so/developers](https://www.notion.so/developers), go to **Personal access tokens**, create one with the **Notion API** capability and copy the token (starting with `ntn_`); if the developer tools page is empty, enable developer features under **Settings → Developer** first
2. Fill `notion_token` under **External Services**, and list the databases line by line in `notion_databases`:

```
Tasks:1a2b3c4d5e6f70819aabbccddeeff001
Reading:2b3c4d5e6f70819aabbccddeeff00102
```

The label is optional: a bare ID works too. The ID is the 32-character hex string in the database URL, with dashes or a view parameter either way.

> **Note:** the token is only used against `api.notion.com`, with `Notion-Version: 2026-03-11`; the plugin only reads and writes the databases listed in `notion_databases`.

---

## Configuration

### Basic settings

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `user_umos` | list | `[]` | Session UMOs that receive pushes and may use the schedule tools, one `platform:message_type:session` per line |

### Schedule reminder settings

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `enable_schedule_reminder` | bool | `false` | Enable schedule reminders |
| `schedule_reminder_minutes` | int | `10` | Minutes before the schedule to push, `0` fires at start; all-day schedules are skipped |

### Habit reminder settings

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `enable_morning_report` | bool | `true` | Morning briefing switch |
| `morning_report_time` | string | `09:00` | Briefing time (HH:MM) |
| `enable_bath_reminder` | bool | `true` | Bath reminder switch |
| `bath_time` | string | `22:00` | Bath reminder time |
| `enable_sleep_reminder` | bool | `true` | Sleep reminder switch |
| `sleep_time` | string | `23:00` | Sleep reminder time |
| `enable_water_reminder` | bool | `true` | Water reminder switch |
| `water_interval` | int | `90` | Water interval in minutes |
| `water_start_time` | string | `09:30` | First water reminder |
| `water_end_time` | string | `21:30` | Last water reminder |

### Calendar sync settings

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `enable_apple_calendar_sync` | bool | `false` | Two-way Apple Calendar sync |
| `apple_calendar_sync_interval` | int | `30` | Sync interval in minutes |
| `apple_calendar.username` | string | - | Apple ID email |
| `apple_calendar.app_password` | string | - | App-specific password |
| `apple_calendar.caldav_host` | string | - | CalDAV host; see above for China-specific hosts |
| `apple_calendar.calendar_id` | string | - | Target calendar UUID; empty means the first one |
| `webcal_urls` | list | `[]` | WebCal subscription URLs |

> **WebCal safety:** `webcal_urls` accepts only public `https://` feeds (`webcal://` is converted). `localhost`, private networks (`192.168.x`, `10.x`) and cloud metadata addresses (`169.254.169.254`) are rejected to prevent SSRF.

### External services

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `notion_token` | string | `""` | Notion personal access token (required for Notion) |
| `notion_databases` | list | `[]` | Databases to read and write, one `name:database_id` per line, e.g. `["Tasks:xxx", "Reading:yyy"]` |
| `notion_ignored_statuses` | list | `["已完成", "已搁置"]` | Status options skipped in the briefing; empty means filtering by status group alone |
| `notion_due_horizon_days` | int | `7` | Due-date window in days, overdue included; `0` means no date limit |
| `notion_max_todos` | int | `5` | How many to-do rows the morning briefing lists at most |
| `weather_api_key` | string | `""` | Seniverse API key |
| `weather_city` | string | `Beijing` | Weather city |

### Reminder prompts

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `prompt_morning` | text | `""` | Morning prompt. Placeholders: `{date} {weekday} {weather_current} {weather_forecast} {agenda} {notion_todos}` |
| `prompt_bath` | text | `""` | Bath prompt. Placeholders: `{current_time}` |
| `prompt_sleep` | text | `""` | Sleep prompt. Placeholders: `{current_time}` |
| `prompt_water` | text | `""` | Water prompt. Placeholders: `{current_time}` |
| `prompt_schedule` | text | `""` | Schedule prompt. Placeholders: `{item_title} {time_label} {ahead_label} {item_context}` |

> Empty means the built-in prompt (data block, writing requirement and output requirement). A non-empty value takes over completely: the plugin appends no writing or output constraints. Pushes are plain text, so write rules such as "output the body only, never mention the system" yourself.

### Config example

```json
{
  "basic_settings": {
    "user_umos": ["qq:FriendMessage:123456789", "qq:GroupMessage:987654321"]
  },
  "schedule_reminder_settings": {
    "enable_schedule_reminder": false,
    "schedule_reminder_minutes": 10
  },
  "habit_reminder_settings": {
    "enable_morning_report": true,
    "morning_report_time": "09:00",
    "enable_bath_reminder": true,
    "bath_time": "22:00",
    "enable_sleep_reminder": true,
    "sleep_time": "23:00",
    "enable_water_reminder": true,
    "water_interval": 90,
    "water_start_time": "09:30",
    "water_end_time": "21:30"
  },
  "calendar_sync_settings": {
    "enable_apple_calendar_sync": false,
    "apple_calendar_sync_interval": 30,
    "apple_calendar": {
      "username": "",
      "app_password": "",
      "caldav_host": "",
      "calendar_id": ""
    },
    "webcal_urls": []
  },
  "external_services_settings": {
    "notion_token": "",
    "notion_databases": [],
    "notion_ignored_statuses": ["已完成", "已搁置"],
    "notion_due_horizon_days": 7,
    "notion_max_todos": 5,
    "weather_api_key": "",
    "weather_city": "Beijing"
  },
  "prompt_settings": {
    "prompt_morning": "",
    "prompt_bath": "",
    "prompt_sleep": "",
    "prompt_water": "",
    "prompt_schedule": ""
  }
}
```

---

## LLM tools

The plugin registers nine LLM tools: four for schedules and five for Notion databases (the Notion ones are skipped when Notion is not configured). The model decides when to call them; you just speak naturally.

> **Time formats:** ISO 8601. Use `2026-09-10 14:30` for timed entries and `2026-09-10` with `all_day=true` for all-day entries. Start times cannot be in the past, and years cannot exceed 2100.
>
> **Scope:** Tools are available only in sessions listed in `user_umos`; calls from other sessions return a not-enabled message and write nothing, in schedules or in Notion.

```
User: add a team meeting tomorrow at 9
-> create_schedule(title="team meeting", start="2026-09-11 09:00")
   Created "team meeting", time: 09-11 09:00 ✅

User: meeting from 9 to 11 tomorrow
-> create_schedule(title="meeting", start="2026-09-11 09:00", end="2026-09-11 11:00")
   Created "meeting", time: 09-11 09:00-11:00 ✅

User: all-day offsite the day after tomorrow
-> create_schedule(title="offsite", start="2026-09-12", all_day=true)
   Created "offsite", time: 09-12 all day ✅

User: move the 3pm meeting to 4
-> update_schedule(title_keyword="meeting", new_start="2026-09-11 16:00")
   Updated schedule: time is now 09-11 16:00 ✅

User: what's on this week
-> list_schedules(days=7)
   📋 Next 7 days (3 items):

   ━━━ 08-17 Mon ━━━
     ⏰ 09:00 │ team meeting

User: delete tomorrow's reading group
-> delete_schedule(title_keyword="reading group")
   Deleted "reading group" ✅

User: what's coming up in Notion?
-> notion_recent_todos(limit=5)
   最近 5 条待办（按截止日升序）：
   1. 交开题报告（2026-09-12 | 未开始 | 事务，id=...）

User: note a to-do, hand in the proposal on Friday
-> notion_create_page(database="Tasks", properties={"内容": "交开题报告", "截止日": "2026-09-12"})
   Created "交开题报告" in "Tasks" (id=...) ✅
```

### create_schedule

| Parameter | Type | Description |
|-----------|------|-------------|
| `title` | string | **Required**, schedule title |
| `start` | string | **Required**, ISO 8601 start time (`2026-09-10 14:30`); for all-day entries a date such as `2026-09-10` |
| `end` | string? | Optional ISO 8601 end time; omitted means a single point (Apple gets one hour) |
| `all_day` | bool? | Whether this is an all-day entry |
| `description` | string? | Optional note |

### delete_schedule

| Parameter | Type | Description |
|-----------|------|-------------|
| `schedule_id` | string? | Exact schedule ID |
| `title_keyword` | string? | Title keyword (fuzzy match) |

### list_schedules

| Parameter | Type | Description |
|-----------|------|-------------|
| `days` | int? | Days ahead, default 7 |

### update_schedule

| Parameter | Type | Description |
|-----------|------|-------------|
| `schedule_id` | string? | Exact schedule ID |
| `title_keyword` | string? | Title keyword (fuzzy match) |
| `new_title` | string? | New title |
| `new_start` | string? | New start time (ISO 8601) |
| `new_end` | string? | New end time (ISO 8601), requires `new_start` |
| `new_all_day` | bool? | Whether to make it an all-day entry |
| `new_description` | string? | New note |

### notion_list_databases
Lists the configured Notion databases; with `query` it searches the workspace instead.

| Parameter | Type | Description |
|-----------|------|-------------|
| `with_schema` | bool? | Whether to include the property schema (names, types, options) |
| `query` | string? | Search keyword; when given, databases in the workspace are searched |

### notion_query_database
Queries pages with filters and sorting.

| Parameter | Type | Description |
|-----------|------|-------------|
| `database` | string? | Database name or ID; omitted means the first configured one |
| `filter` | object? | Such as `{"property": "进度", "equals": "未开始"}`; combine with `{"and": [...]}` or `{"or": [...]}`. Operators by type: text `equals` `does_not_equal` `contains` `does_not_contain` `starts_with` `ends_with`, numbers `greater_than` `greater_than_or_equal_to` `less_than` `less_than_or_equal_to`, dates `equals` `before` `after` `on_or_before` `on_or_after`, options `equals` `does_not_equal`, multi-select `contains` `does_not_contain`, checkbox `equals`, plus `is_empty` `is_not_empty` |
| `sorts` | object? | Such as `[{"property": "截止日", "direction": "ascending"}]` |
| `limit` | int? | Maximum rows, default 20, capped at 100 |

### notion_recent_todos
Lists recent to-dos: merges every configured database by default, skips completed and shelved rows, sorts by due date and shows status with the page id.

| Parameter | Type | Description |
|-----------|------|-------------|
| `database` | string? | Database name or id; omitted merges all configured databases |
| `limit` | int? | Rows to return, 10 by default, 50 at most |
| `include_completed` | bool? | When `true`, no status filter is applied and rows come back by last edit time (completed included), which finds the one whose status was just changed |

### notion_create_page
Creates a page; `properties` maps property names to values and must include the title property.

| Parameter | Type | Description |
|-----------|------|-------------|
| `database` | string? | Database name or ID; omitted means the first configured one |
| `properties` | object | Text as a string, numbers as numbers, select and status as the option name, multi-select as a string like "作业、论文" or an array, dates as `2026-03-11`, `2026-03-11 09:00` or `2026-03-11 ~ 2026-03-15`, checkbox as `true` or `false` |

### notion_update_page
Updates properties, or archives and restores a page.

| Parameter | Type | Description |
|-----------|------|-------------|
| `page_id` | string | **Required**, the page `id` returned by `notion_query_database` |
| `properties` | object? | Only the properties to change; a date set to `null` clears it |
| `archive` | bool? | `true` moves it to the trash, `false` restores it, omitted leaves it as is |

## Changelog

> **[Full changelog →](CHANGELOG.md)**

## Support

If this plugin helps you, please consider a Star. Issues and pull requests are welcome.

- [AstrBot](https://github.com/AstrBotDevs/AstrBot)
- Logo from Pixiv Pid: [130776279](https://www.pixiv.net/artworks/130776279)

## License

This project is licensed under the [MIT-NA (MIT No Anthropic) License](LICENSE).

[@OMSociety](https://github.com/OMSociety)

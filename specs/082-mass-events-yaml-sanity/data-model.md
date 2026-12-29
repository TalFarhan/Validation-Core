# Data Model: Mass Events Dashboard YAML Sanity

**Date**: 2026-12-23 | **Source**: `data/mass_events/dashboard_mass_events.yaml` key `dashboard`

The page never loads this file. The helper loads it and passes each
screen block into the page. Leaf values stay in the file. This document
names keys, types, and which fields are locators, measures, or skipped.
It does not copy every golden row.

## Locator keys (not compared as data)

- `dashboard.title` is compared as the painted heading after open.
  Catalog search still uses `MassEventsPage.DASHBOARD_SEARCH_TERM`.
- Screen `title` locates the screen. It is also asserted visible.
- Category `label` locates the status group. It is also asserted
  visible.
- Filter keys locate controls through the domain-page name map.

## Measure keys (compared as numbers)

Screen 1: `summary.total_planned_activities`,
`activities_status.*.count`, `full_activity.visible_rows_count`,
row `participants`, row `alerts_last_48h`.

Screen 2: `summary.planned_events`, `summary.upcoming_events`,
`summary.cancelled_events`, the same three counts on each status group,
row `participants`, `duration_days`, `alerts_last_48h`.

Thousand separators and spaces are ignored. `0` is a real value.

## Skipped leaves

`null` (`excepted`, `notes`, `open_area_or_structure` on the Screen 2
event). A missing leaf is skipped. `"X"` is not used in this file.

## Truncated strings

Any golden string ending in `...` matches a painted prefix. Current
truncated leaves:

- Screen 1 institution `אלי"ן - איגוד ישראלי לילדים נ...`
- Screen 1 activity `הליכה לילית - בין שקיעה לח...`
- Screen 1 location `הר / נחל צפחות שביל ישרא...`
- Screen 2 location `אילת- מלון קלא...`

## `dashboard` children

### `title`, `notice`

Visible text. Quotes folded. Bidi marks stripped.

### `screen_1_nature_center_activities`

| Key | Shape | Read |
|-----|--------|------|
| `title` | string | Open the screen. Assert visible. |
| `date` | string | Apply, then read back. |
| `filters.guidance_area` | list of strings | One selection per item. Read back. |
| `filters.district` and the other string filters | string | One selection. Read back. |
| `filters.participants_min` / `participants_max` | int | Apply range. Read back. |
| `summary.total_planned_activities` | int | KPI. |
| `activities_status.*.label` / `description` | string | Visible text. |
| `activities_status.*.count` | int | Category count. |
| `full_activity.visible_rows_count` | int | Count of painted rows in that table, not the KPI. |
| `full_activity.activities[]` | 7 mappings | Identity: `institution` + `activity` + `activity_date` + `participants`. Other fields compared on the matched row. |
| empty category `activities` | `[]` | No golden rows required. Extra UI rows fail only if the category count is 0 and a data row is painted. |

Activity row fields: `institution`, `activity`, `activity_date`,
`participants`, `alerts_last_48h`, `guidance_area`, `district`,
`sub_district`, `authority`, `location`, `defense_policy`.

### `screen_2_mass_events`

| Key | Shape | Read |
|-----|--------|------|
| `title` | string | Open the screen. Assert visible. |
| `date` / `filters` | same shape as Screen 1 | Same apply and read-back. |
| `summary.*` | three ints | KPIs. |
| `events_status.*.label` / `description` | string | Visible text. |
| `events_status.*.planned_events` / `upcoming_events` / `cancelled_events` | int | Group counts. |
| `full_activity.events[]` | 1 mapping | Identity: `name`. Other non-null fields compared. |
| empty category `events` | `[]` | Same empty-table rule as Screen 1. |

Event row fields: `name`, `status`, `participants`, `start_time`,
`end_time`, `duration_days`, `alerts_last_48h`, `includes_overnight`,
`excepted`, `notes`, `guidance_area`, `district`, `sub_district`,
`authority`, `settlement`, `location`, `open_area_or_structure`,
`defense_policy`.

### `map_legend`

| Key | Shape | Read |
|-----|--------|------|
| `mass_events[].label` / `marker` | string | Legend text. Marker glyph query may be `Blocked`. |
| `nature_center_reports.marker` | string | Legend text. |
| `current_defense_policy[]` | list of strings | Each label visible. |

## Derived rules on the UI reading

1. Sum of Screen 1 category `count` equals `total_planned_activities`.
2. Sum of Screen 2 category `planned_events` equals
   `summary.planned_events`. The same for upcoming and cancelled.
3. Every listed row's `guidance_area` is in the applied list.
4. Every listed `participants` is `>= participants_min` and
   `<= participants_max`.
5. Every listed Screen 1 row's `defense_policy` matches the category
   label, allowing the Screen 2 full-activity label
   `פעילות מלאה / שגרה` to cover policy `פעילות מלאה`.
6. Screen 2 `start_time` and `end_time` parse as datetimes. Record
   whether start is after end. Do not change the snapshot compare.
7. No compared numeric read is `NaN`, `undefined`, or empty.

## Reader return shape

`read_screen(block)` returns a mapping with the same keys as the screen
block for `date`, `filters`, `summary`, and the status tree, filled
from the UI. `read_notice()` returns the painted notice. 
`read_map_legend()` returns the painted legend labels. The helper
compares those dicts to the YAML. The page does not compare.

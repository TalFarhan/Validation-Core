# Data Model: Mass Events Live Filter Sanity

**Date**: 2026-12-27 | **Source**: `data/mass_events/dashboard_mass_events.yaml` key `dashboard`

The page never loads this file. The helper loads it and passes each
screen block into the page. Static leaves stay in the file. Live
counts are read from the UI and are not expected YAML numbers.

## Required keys (must remain so readers do not raise)

Dashboard: `title`, `notice`, `screen_1_nature_center_activities`,
`screen_2_mass_events`, `map_legend`.

Each screen: `title`, `date`, `filters`, `summary`.

Screen 1 also needs `activities_status` with the four group keys.
Each group keeps `label` and `description`. `full_activity` keeps the
key `visible_rows_count` so `_read_activity_group` still returns the
painted visible count. The value is `null`.

Screen 2 also needs `events_status` with the four group keys. Each
group keeps `label`, `description`, and the three count keys as
`null`.

`read_screen` builds `summary` from the keys present in
`block["summary"]`. Those keys stay: Screen 1
`total_planned_activities`; Screen 2 `planned_events`,
`upcoming_events`, `cancelled_events`.

Tests index `block["title"]`. Filters still supply `guidance_area`
and the participant bounds used by derived rules.

## Static compared leaves

- Dashboard `title`, `notice`, `map_legend` labels.
- Screen `title`.
- Filter parameters: `guidance_area: [אילת]`, all-items geography and
  policy labels, `participants_min: 0`, `participants_max: 100000`.
- Status `label` and `description`.
- Known out-of-scope strings stay as they are, including dashboard
  title spelling and Screen 2 `פעילות מלאה /שגרה`.

## Dynamic leaves (not exact-compared)

| Leaf | YAML after this slice | UI rule |
|------|------------------------|---------|
| Screen `date` | `today` or `null` | Painted current start date, unless a check named a specific day. |
| Screen 1 summary and category counts | `null` | Non-negative; categories sum to the total. |
| Screen 1 `visible_rows_count` | `null` | `> 0` when filtered total `> 0`; `<=` filtered total. |
| Screen 2 summary and group counts | `null` | Non-negative; group sums match summary. |
| Snapshot `activities` / `events` rows | removed or `[]` | Visible rows match Eilat and the selected date. |

`null` is skipped by exact compare. Derived rules read `actual`.

## Locator keys

- Screen `title` opens the tab.
- Filter keys locate controls through `_FILTER_NAMES` on the page.
- Date control accessible name stays `בחר תאריך התחלה`.
- Calendar day cells use the full Hebrew label, not the closed
  display string.

## Reader return shape

Unfiltered reading, after date settle and before Eilat:

- `date`
- `filters.guidance_area` as currently painted
- `summary` counts
- Screen 1 category counts and `visible_rows_count`
- Screen 2 group counts
- visible rows used to decide whether any row is outside Eilat

Filtered reading, after Eilat and idle:

- same shape
- `filters.guidance_area` contains `אילת`

The page does not compare. The helper and tests compare.

## Derived rules on the UI reading

1. Painted counts are integers `>= 0`. Empty, `NaN`, and `undefined`
   fail.
2. `filtered <= unfiltered` for the screen total (Screen 1
   `total_planned_activities`; Screen 2 `planned_events`).
3. If `unfiltered > 0` and at least one unfiltered visible row is
   outside Eilat, then `filtered > 0` and `filtered < unfiltered`.
4. If `unfiltered == 0`, then `filtered == 0`.
5. If every unfiltered visible row is already Eilat, `filtered ==
   unfiltered` is accepted.
6. Screen 1 category counts sum to `total_planned_activities`.
7. Screen 2 group planned / upcoming / cancelled sum to the matching
   summary fields.
8. Screen 1: if filtered total `> 0`, visible rows `> 0` and
   `<=` filtered total.
9. Every visible filtered row has `guidance_area` `אילת`.
10. Every visible Screen 1 `activity_date` is on or after the selected
    start date.
11. Listed `participants`, when a row is painted, sit inside
    `participants_min`–`participants_max`.
12. If an earlier start date is selected, that filtered count is
    `>=` the later current-start count.
13. Screen 2 chronology may still be recorded as a finding. This
    slice does not rewrite painted times.

## State transitions

1. Report open, screen open, current start date painted.
2. Unfiltered reading captured.
3. Eilat applied, idle wait, region value confirmed.
4. Filtered reading captured and rules evaluated.
5. Optional earlier-date reading, then restore current start date.

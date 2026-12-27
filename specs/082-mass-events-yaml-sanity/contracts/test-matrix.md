# Derived Test Matrix: Mass Events YAML Sanity

**Mode**: Snapshot | **Source**: `data/mass_events/dashboard_mass_events.yaml`

This matrix is derived from the YAML hierarchy. `/speckit-plan` does not
open the live report. `Actual` and `Status` stay `Not executed` until
`/speckit-implement`. No hidden row, tooltip suffix, or alternate
filter result is filled in.

Live gate: `result/runs/20261223_160940`. Golden file was not rewritten.

| ID | Screen | Category | Priority | Scenario & Input | Expected | Actual | Status | Evidence |
|----|--------|----------|----------|------------------|----------|--------|--------|----------|
| ME-001 | Dashboard | Smoke & Structure | P1 | Load golden YAML | `dashboard` mapping with both screens, notice, legend | YAML loads | Passed (file parse) | `yaml.safe_load` |
| ME-002 | Dashboard | Smoke & Structure | P1 | Import `MassEventsPage` | Module imports | Import succeeds | Passed | `pages/mass_events/page.py` |
| ME-003 | Dashboard | Smoke & Structure | P1 | Open report via catalog + ArcGIS bypass | Report ready | Dashboard opened | Passed | Live run `20261223_160940` |
| ME-004 | Dashboard | Smoke & Structure | P1 | Painted heading vs `dashboard.title` | Heading matches YAML title | ui=`תמ"צ אירועים המוניים` golden=`תמ"ץ אירועים המוניים` | Failed — App/UI Bug | Live heading uses `צ` |
| ME-005 | Dashboard | Smoke & Structure | P1 | `dashboard.notice` visible | Notice text visible | Notice matched | Passed | Live run |
| ME-006 | Screen 1 | Smoke & Structure | P1 | Open `screen_1_nature_center_activities.title` | Screen title visible | Tab `פעילויות מוקד טבע` opened | Passed | Live run |
| ME-007 | Screen 2 | Smoke & Structure | P1 | Open `screen_2_mass_events.title` | Screen title visible | Tab `אירועים המוניים` opened | Passed | Live run |
| ME-008 | Dashboard | Smoke & Structure | P2 | Map legend labels and markers | Legend labels visible; unqueryable markers `Blocked` | Legend labels visible; markers not queryable | Passed labels; Blocked markers — Display/UX Limitation | Live legend text |
| ME-009 | Screen 1 | Filters | P1 | Apply `date` then `filters` from Screen 1 YAML | Controls show YAML values | Date and filters matched after אילת | Passed | Live run |
| ME-010 | Screen 2 | Filters | P1 | Apply `date` then `filters` from Screen 2 YAML | Controls show YAML values | Date and filters applied; snapshot compare reached the event row | Passed | Live run |
| ME-011 | Screen 1 | Filters | P1 | `guidance_area` list `[אילת]` | One selection; listed rows stay in that area | Painted `אילת`; listed rows in אילת | Passed | Live run |
| ME-012 | Screen 1 | KPI Reconciliation | P1 | `summary.total_planned_activities` | `90` | ui=`103` golden=`90` | Failed — Source Data Anomaly | Live KPI after אילת filter |
| ME-013 | Screen 1 | KPI Reconciliation | P1 | Category counts | full `90`, others `0`; sum equals total | full=`103`, others `0`; sum equals live total `103` | Failed snapshot / derived sum holds on live reading — Source Data Anomaly | Live category cards |
| ME-014 | Screen 1 | Table & Data Integrity | P1 | `visible_rows_count` and 7 listed activities | 7 visible rows; each golden row matches | visible=`8` golden=`7`; golden row `[1]` `אלי"ן...` not found | Failed — Display/UX Limitation (visible count); Source Data Anomaly (row identity) | Live grid |
| ME-015 | Screen 1 | Table & Data Integrity | P1 | Empty categories | counts `0`; no required golden rows | partial/limited/essential count `0` | Passed | Live run |
| ME-016 | Screen 1 | Table & Data Integrity | P2 | Truncated institution / activity / location | Painted prefix matches golden prefix | Compared listed rows except unmatched `[1]` | Blocked for unmatched `[1]`; other listed truncated leaves compared | Live grid |
| ME-017 | Screen 1 | Coverage | P2 | Remaining 83 activities | Not in YAML | n/a | Blocked | YAML lists 7 of 90 |
| ME-018 | Screen 2 | KPI Reconciliation | P1 | Summary planned / upcoming / cancelled | `1` / `1` / `0` | Snapshot compare did not report a summary mismatch | Passed | Live run |
| ME-019 | Screen 2 | KPI Reconciliation | P1 | Status-group counts | full group `1/1/0`; others zeros; sums match summary | Compare failed first on full-activity label; other group fields were not reported as mismatches | Passed counts; label Failed — App/UI Bug | Live run |
| ME-020 | Screen 2 | Table & Data Integrity | P1 | One golden event, non-null fields | Painted row matches YAML | Event row compared; times matched YAML | Passed row fields | Live run |
| ME-021 | Screen 2 | Table & Data Integrity | P2 | `excepted`, `notes`, `open_area_or_structure` | `null` skipped | `null` leaves skipped | Passed | Helper skip |
| ME-022 | Screen 2 | Business Logic | P1 | `start_time` vs `end_time` | Snapshot strings match; derived check records start after end | Painted times matched YAML `21:30` / `21:00`; derived check records inversion | Passed snapshot; Source Data Anomaly recorded | Live event row |
| ME-023 | Screen 2 | Business Logic | P2 | `duration_days`, overnight flag, status `מתקיים` | Match YAML; status matches legend label | No mismatch reported on those fields | Passed | Live run |
| ME-024 | Both | Business Logic | P1 | Listed `participants` inside `0`–`100000` | Every listed row in range | Derived participant-range check did not fail | Passed | Live readings |
| ME-025 | Both | Filters | P2 | Cross-widget sync after YAML defaults | KPIs, tables, legend agree with the same filters | Screen 1 live total `103` agrees with full-activity count `103` | Passed live sync; snapshot still differs from YAML `90` | Live run |
| ME-026 | Both | Edge Cases | P3 | Reversed ranges, rapid tab switch, refresh, values not in YAML | Designed only | n/a | Blocked | Snapshot has no alternate inputs |
| ME-027 | Dashboard | Smoke | P1 | Freshness smoke unchanged | `verify_freshness()` only | Smoke body unchanged. Live run failed: last-refresh caption `הדשבורד עודכן לאחרונה ב:` is not painted on the ArcGIS dashboard | Passed (unchanged body); live freshness Failed — Display/UX Limitation | `result/runs/20261223_161418` |

## Findings

| Kind | Path | Detail |
|------|------|--------|
| App/UI Bug | `dashboard.title` | Painted heading is `תמ"צ אירועים המוניים`; golden title uses `ץ` |
| App/UI Bug | `dashboard.screen_2_mass_events.events_status.full_activity.label` | Painted `פעילות מלאה /שגרה`; golden has a space before `/` |
| Source Data Anomaly | `dashboard.screen_1_nature_center_activities.summary.total_planned_activities` | Live אילת total is `103`; YAML snapshot is `90` |
| Source Data Anomaly | `dashboard.screen_1_nature_center_activities.activities_status.full_activity.count` | Live full-activity count is `103`; YAML is `90` |
| Display/UX Limitation | `dashboard.screen_1_nature_center_activities.activities_status.full_activity.visible_rows_count` | Live visible row count is `8`; YAML is `7` |
| Source Data Anomaly | `dashboard.screen_1_nature_center_activities.activities_status.full_activity.activities[1]` | Golden truncated `אלי"ן...` was not found; live spelling is `איל"ן` |
| Source Data Anomaly | `dashboard.screen_2_mass_events` event times | Start `23/12/26, 21:30` is after end `23/12/26, 21:00` |
| Display/UX Limitation | `dashboard.map_legend.*.marker` | Blocked: marker glyphs are not queryable as `נקודה ירוקה` / `נקודה שחורה` |
| Display/UX Limitation | smoke freshness | ArcGIS dashboard does not paint the Power BI last-refresh caption; smoke body was left unchanged |

## Planned automation

After implement, the suite is:

```powershell
pytest tests/sanity/mass_events_dashboard/ -m sanity -v
```

The tests load the YAML, open each screen by title, apply that screen's
date and filters, read the UI, and compare. They do not embed the
golden numbers.

## Coverage gaps already visible in the YAML

- Screen 1 lists 7 of 90 activities.
- Four strings are truncated with `...`.
- Map markers may not be queryable as layers.
- Filter accessible names are not in the YAML.
- Alternate slicer values, reset, and reversed ranges are not in the
  snapshot.

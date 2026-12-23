# Derived Test Matrix: Mass Events YAML Sanity

**Mode**: Snapshot | **Source**: `data/mass_events/dashboard_mass_events.yaml`

This matrix is derived from the YAML hierarchy. `/speckit-plan` does not
open the live report. `Actual` and `Status` stay `Not executed` until
`/speckit-implement`. No hidden row, tooltip suffix, or alternate
filter result is filled in.

| ID | Screen | Category | Priority | Scenario & Input | Expected | Actual | Status | Evidence |
|----|--------|----------|----------|------------------|----------|--------|--------|----------|
| ME-001 | Dashboard | Smoke & Structure | P1 | Load golden YAML | `dashboard` mapping with both screens, notice, legend | YAML loads | Passed (file parse) | `yaml.safe_load` |
| ME-002 | Dashboard | Smoke & Structure | P1 | Import `MassEventsPage` | Module imports | `IndentationError` at `self.url` | Failed (static) | `pages/mass_events/page.py` |
| ME-003 | Dashboard | Smoke & Structure | P1 | Open report via catalog + ArcGIS bypass | Report ready | Not executed | Not executed | Live run |
| ME-004 | Dashboard | Smoke & Structure | P1 | Painted heading vs `dashboard.title` | Heading matches YAML title | Not executed | Not executed | Live run |
| ME-005 | Dashboard | Smoke & Structure | P1 | `dashboard.notice` visible | Notice text visible | Not executed | Not executed | Live run |
| ME-006 | Screen 1 | Smoke & Structure | P1 | Open `screen_1_nature_center_activities.title` | Screen title visible | Not executed | Not executed | Live run |
| ME-007 | Screen 2 | Smoke & Structure | P1 | Open `screen_2_mass_events.title` | Screen title visible | Not executed | Not executed | Live run |
| ME-008 | Dashboard | Smoke & Structure | P2 | Map legend labels and markers | Legend labels visible; unqueryable markers `Blocked` | Not executed | Not executed | Live run |
| ME-009 | Screen 1 | Filters | P1 | Apply `date` then `filters` from Screen 1 YAML | Controls show YAML values | Not executed | Not executed | Live run |
| ME-010 | Screen 2 | Filters | P1 | Apply `date` then `filters` from Screen 2 YAML | Controls show YAML values | Not executed | Not executed | Live run |
| ME-011 | Screen 1 | Filters | P1 | `guidance_area` list `[אילת]` | One selection; listed rows stay in that area | Not executed | Not executed | Live run |
| ME-012 | Screen 1 | KPI Reconciliation | P1 | `summary.total_planned_activities` | `90` | Not executed | Not executed | Live run |
| ME-013 | Screen 1 | KPI Reconciliation | P1 | Category counts | full `90`, others `0`; sum equals total | Not executed | Not executed | Live run |
| ME-014 | Screen 1 | Table & Data Integrity | P1 | `visible_rows_count` and 7 listed activities | 7 visible rows; each golden row matches | Not executed | Not executed | Live run |
| ME-015 | Screen 1 | Table & Data Integrity | P1 | Empty categories | counts `0`; no required golden rows | Not executed | Not executed | Live run |
| ME-016 | Screen 1 | Table & Data Integrity | P2 | Truncated institution / activity / location | Painted prefix matches golden prefix | Not executed | Not executed | Live run |
| ME-017 | Screen 1 | Coverage | P2 | Remaining 83 activities | Not in YAML | n/a | Blocked | YAML lists 7 of 90 |
| ME-018 | Screen 2 | KPI Reconciliation | P1 | Summary planned / upcoming / cancelled | `1` / `1` / `0` | Not executed | Not executed | Live run |
| ME-019 | Screen 2 | KPI Reconciliation | P1 | Status-group counts | full group `1/1/0`; others zeros; sums match summary | Not executed | Not executed | Live run |
| ME-020 | Screen 2 | Table & Data Integrity | P1 | One golden event, non-null fields | Painted row matches YAML | Not executed | Not executed | Live run |
| ME-021 | Screen 2 | Table & Data Integrity | P2 | `excepted`, `notes`, `open_area_or_structure` | `null` skipped | Not executed | Not executed | Live run |
| ME-022 | Screen 2 | Business Logic | P1 | `start_time` vs `end_time` | Snapshot strings match; derived check records start after end | YAML already has start `21:30` after end `21:00` | Data warning (snapshot) | Golden file |
| ME-023 | Screen 2 | Business Logic | P2 | `duration_days`, overnight flag, status `מתקיים` | Match YAML; status matches legend label | Not executed | Not executed | Live run |
| ME-024 | Both | Business Logic | P1 | Listed `participants` inside `0`–`100000` | Every listed row in range | Not executed | Not executed | Live run |
| ME-025 | Both | Filters | P2 | Cross-widget sync after YAML defaults | KPIs, tables, legend agree with the same filters | Not executed | Not executed | Live run |
| ME-026 | Both | Edge Cases | P3 | Reversed ranges, rapid tab switch, refresh, values not in YAML | Designed only | n/a | Blocked | Snapshot has no alternate inputs |
| ME-027 | Dashboard | Smoke | P1 | Freshness smoke unchanged | `verify_freshness()` only | Not executed | Not executed | Existing smoke module |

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

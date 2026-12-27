# Derived Test Matrix: Mass Events Live Filter Sanity

**Mode**: Live consistency | **Source**: painted UI plus static YAML
configuration in `data/mass_events/dashboard_mass_events.yaml`

Live gate: `result/runs/20261227_105251`. Both screen tests passed.
YAML was not rewritten with live counts.

| ID | Screen | Category | Priority | Scenario & Input | Expected | Actual | Status | Evidence |
|----|--------|----------|----------|------------------|----------|--------|--------|----------|
| ML-001 | Dashboard | Structure | P1 | Load YAML after the static-config edit | `dashboard` mapping with both screens; required keys present | Keys present; live counts `null` | Passed | quickstart YAML key check |
| ML-002 | Dashboard | Structure | P1 | Import `MassEventsPage` | Module imports | Import succeeds | Passed | `pages/mass_events/page.py` |
| ML-003 | Screen 1 | Date | P1 | Default run on the open dashboard | Current start date kept; calendar is not searched for `23.12.2026 ומעלה` | `27.12.2026 ומעלה` | Passed | Live run `20261227_105251` |
| ML-004 | Screen 2 | Date | P1 | Default run on the open dashboard | Current start date kept and read back | `27.12.2026 ומעלה` | Passed | Live run |
| ML-005 | Both | Date | P1 | Explicit earlier day through the calendar | Cell label matched; month navigated if needed; calendar closed; displayed value updated | Screen 1 selected `26.12.2026`; Screen 2 selected `26.12.2026` | Passed | Live run |
| ML-006 | Screen 1 | Filters | P1 | Unfiltered read, then `אילת` | Region paints `אילת`; idle wait before filtered read | Painted `אילת` | Passed | Live run |
| ML-007 | Screen 2 | Filters | P1 | Unfiltered read, then `אילת` | Region paints `אילת`; idle wait before filtered read | Painted `אילת` | Passed | Live run |
| ML-008 | Screen 1 | Filter effect | P1 | Unfiltered vs filtered `total_planned_activities` | `filtered >= 0` and `filtered <= unfiltered`; stricter `> 0` / `< unfiltered` when unfiltered rows include non-Eilat | unfiltered `1682`, filtered `36` | Passed | Live run |
| ML-009 | Screen 2 | Filter effect | P1 | Unfiltered vs filtered `planned_events` | Same count rules as ML-008 | unfiltered `0`, filtered `0` | Passed | Live run |
| ML-010 | Screen 1 | Cards | P1 | Filtered summary and category counts | Non-negative; category sum equals total | Live rules held on filtered total `36` | Passed | Live run |
| ML-011 | Screen 1 | Table | P1 | Filtered visible rows | If total `> 0`, visible `> 0` and `<=` total; rows are Eilat and on/after the selected date | visible `8`; rows `אילת` dated `27/12/26` | Passed | Live run |
| ML-012 | Screen 2 | Cards | P1 | Filtered planned / upcoming / cancelled | Non-negative; group sums match summary; no hardcoded event count `1` | planned/upcoming/cancelled `0` | Passed | Live run |
| ML-013 | Screen 2 | Table | P1 | Visible events after Eilat | Every visible event has `guidance_area` `אילת` | No painted event rows | Passed | Live run |
| ML-014 | Both | Date range | P2 | Earlier start date vs current start date | Earlier-range count `>=` later-range count | Screen 1 `52 >= 36`; Screen 2 `0 >= 0` | Passed | Live run |
| ML-015 | Screen 1 | Static YAML | P1 | Title, notice, legend labels, status labels and descriptions, filters | Static leaves match | Notice, legend labels, Screen 1 labels, and filters matched | Passed | Live run |
| ML-016 | Screen 2 | Static YAML | P1 | Screen title, status labels and descriptions, filters | Static leaves match, except the known label-space gap which stays open | Screen 2 labels and filters matched | Passed | Live run |
| ML-017 | Dashboard | Out of scope | P2 | Title letter, legend colors, smoke | Left unchanged | Title gap remains; smoke body unchanged | Open — known gap | Live heading `תמ"צ`; YAML `תמ"ץ` |
| ML-018 | Screen 1 | Out of scope | P2 | `אלי"ן` / `איל"ן` | Not repaired in this slice | Snapshot rows removed from the compared contract; spelling not rewritten | Open — known gap | YAML no longer lists the snapshot row |
| ML-019 | Screen 2 | Out of scope | P2 | Reversed start/end times | Not repaired in this slice | No live event row on this run; times not rewritten | Open — known gap | Live Screen 2 count `0` |

## Run counts

| Screen | Displayed date | Unfiltered | Filtered | Visible rows |
|--------|----------------|------------|----------|--------------|
| Screen 1 | `27.12.2026 ומעלה` | `1682` | `36` | `8` |
| Screen 2 | `27.12.2026 ומעלה` | `0` | `0` | n/a |

## Known gaps that stay open

- Dashboard title `תמ"ץ` / `תמ"צ`
- Screen 1 `אלי"ן` / `איל"ן`
- Missing space in `"פעילות מלאה /שגרה"`
- Reversed start/end times
- Map legend colors
- Smoke freshness caption

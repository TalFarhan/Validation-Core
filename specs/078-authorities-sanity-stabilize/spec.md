# Feature Specification: Stabilize Authorities Status Dashboard Sanity Tests

**Feature Branch**: `test/rescue-dashborad` (spec directory `078-authorities-sanity-stabilize`; planning does not switch the checkout)

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Fix 4 failing sanity tests in `tests/sanity/authorities_status_dashboard/` (Screens 1, 2, 4, and 7) caused by Power BI UI interaction and DOM extraction issues in `pages/authorities_status/page.py`. Target: `pytest tests/sanity/authorities_status_dashboard/ -m sanity -v` goes from 3 passed / 4 failed to 7 passed."

## Clarifications

### Session 2026-12-20

- Q: Which feature directory and git checkout? → A: New directory
  `specs/078-authorities-sanity-stabilize`. `.specify/feature.json` is
  repointed here. Checkout stays `test/rescue-dashborad`. Spec 077 is the
  public inquiries date-range slice and already has a plan. It is not
  rewritten.
- Q: Which run is the evidence? → A: `result/runs/20261220_084406`.
  Screens 3, 5, and 6 passed. Screens 1, 2, 4, and 7 failed.
- Q: Did Screen 1 fail because the district reader missed a selected chip?
  → A: No. The failure screenshot shows national unfiltered counts
  (`241` filled of `259`) and empty `בחירת מחוז` / `בחירת נפה`
  dropdowns. Golden Haifa counts are `18` of `18`. The date `15/06/2025`
  was applied. District selection did not stick, and
  `read_screen_1_metrics` then returned `district=""`.
- Q: Does `_pick_open_date` already scroll? → A: Yes. It already runs a
  bounded scroll loop. Screen 2 still failed in 8.82 s with the date list
  open at the top: `היום`, `15/06/2025`, `26/10/2026`, `10/06/2026`,
  `09/06/2026`, `08/06/2026`, `07/06/2026`, `26/04/2026`, `25/04/2026`.
  Golden `10/03/2026` is older than the last visible row. The existing
  scroll did not move that list.
- Q: Is the Screen 4 survey count missing from the report? → A: No. The
  failure screenshot shows `1 רשויות מתוך 259` under
  `רשויות הזינו את הסקר`. The reader returned `ui=''`.
- Q: Was Screen 7 date `10/06/2026` absent from the open list? → A: No.
  The screenshot shows `10/06/2026` visible and `09/06/2026` still
  selected. Screen 6 left the reused tab on `09/06/2026`. Apply finished
  in 2.74 s with combobox text `09/06/2026`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Screen 1 keeps the golden district (Priority: P1)

A validation author opens Screen 1, applies `15/06/2025`, then selects
`מחוז חיפה` and `נפת גדור`. The district control still shows
`מחוז חיפה` when Screen 1 metrics are read. The page is the Haifa view,
not the national unfiltered view.

**Why this priority**: The current run applied the date, then compared
`filters.district` as empty while the screenshot still showed the
national dashboard.

**Independent Test**: After Screen 1 filters are applied,
`read_screen_1_metrics()["filters"]["district"]` equals `מחוז חיפה`.
A placeholder `בחירת מחוז` or an empty chip fails before the survey
compare.

**Acceptance Scenarios**:

1. **Given** Screen 1 shows the district dropdown `בחירת מחוז`,
   **When** `מחוז חיפה` is selected, **Then** the live district control
   shows `מחוז חיפה`.
2. **Given** the district list is a dropdown, **When** the control is
   opened, **Then** the click opens the list and does not activate a
   clear or eraser control beside the chevron.
3. **Given** district selection returns, **When** Screen 1 metrics are
   read, **Then** `filters.district` is `מחוז חיפה` from that same live
   control, including a combobox label when the sandbox chip is absent.

---

### User Story 2 - Screen 2 reaches a date below the first viewport (Priority: P1)

Screen 2 opens on the date left by Screen 1. The golden date is
`10/03/2026`. That row is not in the first painted page of the open date
list. The picker scrolls the open list until the row is visible, then
selects it.

**Why this priority**: Screen 2 currently raises
`Open date option '10/03/2026' was not visible` while the list is still
showing April and June 2026 rows.

**Independent Test**: `select_screen_2_filter("date", "10/03/2026")`
leaves the date combobox showing `10/03/2026`. A miss after the list
stops moving still raises with the visible rows.

**Acceptance Scenarios**:

1. **Given** the open date list shows rows through `25/04/2026` and not
   `10/03/2026`, **When** Screen 2 applies the golden date, **Then** the
   list scrolls until `10/03/2026` is visible and selected.
2. **Given** a scroll does not change the last visible date row,
   **When** the target is still absent, **Then** the picker stops and
   raises with the rows then on screen.
3. **Given** a nearby date such as `15/06/2025` is already in the first
   viewport, **When** Screen 1 selects it, **Then** that selection still
   succeeds without requiring a full-list walk.

---

### User Story 3 - Screen 4 reads the painted survey count (Priority: P1)

Screen 4 shows `רשויות הזינו את הסקר` with the painted count `1` and
the caption `1 רשויות מתוך 259`. The summary reader returns that count
for `רשויות_הזינו_את_הסקר`.

**Why this priority**: The golden value is `1`. The current reader
returns `''` even though the screenshot shows the digit.

**Independent Test**: `read_screen_4_metrics` returns
`summary.רשויות_הזינו_את_הסקר` equal to `1`. An empty string fails on
that YAML path.

**Acceptance Scenarios**:

1. **Given** the Screen 4 survey card paints `1` beside
   `רשויות מתוך 259`, **When** summary metrics are read, **Then**
   `רשויות_הזינו_את_הסקר` is `1`.
2. **Given** the digit lives in SVG `text` / `tspan` and is missing from
   the visual `inner_text`, **When** the card is read, **Then** the
   reader still returns the painted digit.
3. **Given** the count is read, **When** the golden walk continues,
   **Then** `רשויות_מתוך` can still be compared to `259`.

---

### User Story 4 - Screen 7 changes the leftover Screen 6 date (Priority: P1)

The authorities fixture reuses one report tab. Screen 6 leaves the date
on `09/06/2026`. Screen 7 must apply `10/06/2026`. The date combobox
shows `10/06/2026` before Screen 7 metrics are read.

**Why this priority**: Screen 7 currently raises
`Slicer 'date' combobox '09/06/2026' does not contain '10/06/2026'`
while `10/06/2026` is visible in the open list.

**Independent Test**: After Screen 7 opens on a tab whose date is
`09/06/2026`, `apply_block_filters` leaves the date combobox showing
`10/06/2026`.

**Acceptance Scenarios**:

1. **Given** the Screen 7 date combobox shows `09/06/2026` and the open
   list includes `10/06/2026`, **When** the golden date is applied,
   **Then** the combobox shows `10/06/2026`.
2. **Given** a date-row click does not change the combobox, **When**
   apply continues, **Then** the picker retries the visible row and
   fails with the shown date if the combobox still does not contain
   `10/06/2026`.
3. **Given** Screens 3, 5, and 6 already select their golden dates,
   **When** those tests run after this change, **Then** they still pass.

---

### User Story 5 - Shared helpers and passing screens keep their contracts (Priority: P2)

The four fixes stay on the authorities page. `core/` slicer, KPI, and
portal helpers keep their current callers. Screens 3, 5, and 6 keep
passing. The golden file stays the oracle.

**Why this priority**: Date picking is shared by Screens 1, 2, 3, and
7. A Screen 2 scroll fix that breaks a nearby Screen 1 date is a
regression.

**Independent Test**: The diff does not modify `core/` or
`data/reshuyot/db_sanity.yaml`. The full authorities sanity suite
passes.

**Acceptance Scenarios**:

1. **Given** this slice is implemented, **When** `core/` is inspected,
   **Then** it has no `בחירת מחוז`, `בחירת תאריך`, or
   `רשויות הזינו את הסקר` label added by this slice.
2. **Given** `_select_date` still accepts a `DD/MM/YYYY` string,
   **When** Screens 1, 3, 5, and 6 run, **Then** they still apply their
   golden dates.

### Edge Cases

- Screen 1 district may be a report combobox, a sandbox chip input, or
  both. Selection and read use the live control that the screenshot
  shows.
- `Slicer.select` can return after two attempts even when the combobox
  still shows the placeholder. Screen 1 treats that as an unsuccessful
  district apply.
- A center click on a dropdown that has a clear or eraser icon can clear
  the value. Open the list from the chevron or from a point away from
  that icon.
- The date list is virtualized. A target older than the last painted row
  is reached by scrolling the open list, not by editing the golden date.
- `_scroll_date_list` currently returns false when the first visible row
  does not change within 800 ms. A list that did not move is not treated
  as a completed search.
- Date rows on this report are radios. A click that leaves the previous
  radio selected is not a successful apply.
- Escape after a date-row click must not cancel a selection that has not
  yet committed. The combobox text is the success check.
- Screen 4 `summary` is an English container. The survey caption is
  `רשויות הזינו את הסקר`. The painted line can be
  `1 רשויות מתוך 259`, which is not a pure measure line.
- `data/reshuyot/db_sanity.yaml` stays the oracle. Golden dates
  `15/06/2025`, `10/03/2026`, and `10/06/2026` stay in that file.
- Screens 3, 5, and 6 passed on run `20261220_084406` and remain the
  regression gate for shared date and filter helpers.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Screen 1 applies `מחוז חיפה` and reads that label back
  from the live district control.
- **FR-002**: District open and select do not activate a clear or eraser
  control. After select, a placeholder or empty district fails with the
  shown value and `מחוז חיפה`.
- **FR-003**: `_pick_open_date` scrolls the open virtualized date list
  until the requested `DD/MM/YYYY` row is visible, the list stops
  moving, or the bounded attempt budget ends.
- **FR-004**: Screen 2 selects golden date `10/03/2026` from that list.
- **FR-005**: `_select_date` succeeds only when the date combobox
  contains the requested value. A leftover `09/06/2026` after a
  `10/06/2026` apply is retried once, then raised.
- **FR-006**: Screen 4 `summary.רשויות_הזינו_את_הסקר` returns the
  painted survey count, including a digit that `inner_text` omitted.
- **FR-007**: `data/reshuyot/db_sanity.yaml` is not edited. New Python
  comments are English.
- **FR-008**: `core/` behavior and signatures stay as they are. Report
  labels stay on `pages/authorities_status/page.py`.
- **FR-009**: Screens 3, 5, and 6 keep their current public methods and
  golden compares.

### Key Entities

- **Golden Screen 1 filters**: `date` `15/06/2025`, `district`
  `מחוז חיפה`, `sub_district` `נפת גדור`.
- **Golden Screen 2 date**: `10/03/2026`.
- **Golden Screen 4 survey count**: `רשויות_הזינו_את_הסקר` `1`,
  `רשויות_מתוך` `259`.
- **Golden Screen 7 date**: `10/06/2026`. Screen 6 golden date is
  `09/06/2026`.
- **Date combobox**: accessible name `בחירת תאריך`. Success is the
  shown `DD/MM/YYYY`.
- **District control**: accessible name `בחירת מחוז`. Success is the
  shown district label.
- **Survey card**: caption `רשויות הזינו את הסקר` and the painted
  authority count.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Date scroll, date verify, district select/read, and the
  Screen 4 survey count live on `pages/authorities_status/page.py`.
  Layer 0 is unchanged.
- **AC-002**: `core/` does not gain `בחירת מחוז`, `בחירת תאריך`,
  `בחירת נפה`, or `רשויות הזינו את הסקר`.
- **AC-003**: `select_screen_1_filter`, `select_screen_2_filter`,
  `apply_block_filters`, `read_screen_1_metrics`, and
  `read_screen_4_metrics` keep their names and return shapes.
- **AC-004**: The page stays in `pages/authorities_status/`. No SQL
  client is added. Root `conftest.py` does not import
  `AuthoritiesStatusPage`.
- **AC-005**: Golden values stay in `data/reshuyot/db_sanity.yaml`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `test_authorities_screen1_matches_golden` reads
  `filters.district` as `מחוז חיפה`.
- **SC-002**: `test_authorities_screen2_matches_golden` selects
  `10/03/2026` and compares the Screen 2 golden block.
- **SC-003**: `test_authorities_screen4_matches_golden` reads
  `רשויות_הזינו_את_הסקר` as `1`.
- **SC-004**: `test_authorities_screen7_matches_golden` applies
  `10/06/2026` on a tab left at `09/06/2026`.
- **SC-005**: `pytest tests/sanity/authorities_status_dashboard/ -m sanity -v`
  passes 7 tests. A portal load failure is reported as environment.
- **SC-006**: `core/` has no diff from this slice. The golden file is
  unchanged.

## Assumptions

- The operator uses the same portal session the authorities sanity tests
  already use.
- The dashboard fixture reuses an open report tab. A later screen can
  inherit the previous screen's date.
- `core/` `Slicer.select` stays the generic dropdown helper. Authorities
  district and date flows that need scroll, radio rows, or a verified
  combobox stay on the authorities page.
- Screen 1 already selected `15/06/2025` on the failing run, so nearby
  date picking can succeed.
- Screens 3, 5, and 6 remain the live regression check for shared
  helpers.

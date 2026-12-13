# Feature Specification: Screen 7 Gap Tab Grid Scope

**Feature Branch**: `main` (spec directory `070-screen7-gap-tab-scope`; git checkout stays put)

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Scope the Screen 7 gap-reasons grid lookup to the active tab container in `pages/authorities_status/page.py` (`_read_tab_section`, `bottom_tabs_section`). After `פילוח סיבות לפערי פתיחה`, read `פער` and `פער_מופיע` from that tab's grid so `סיום לימודים` resolves `פער_מופיע` to `1`. Keep tab order. Keep `alerts` and `institutions_analysis` working, including a full-frame fallback when a visual renders outside a nested tab panel. Comments stay English."

Planning revision (2026-12-13): while Show as a table is open on `התרעות`, resolve the split grid in the active report frame instead of `visuals=` empty. Return with `< חזרה לדוח` only after that read, in `try` / `finally`. On the gap tab, reject the institutions grid (`סה"כ` `12` or zero columns) and the lower summary cards, and log the selected headers plus the `סיום לימודים` row when they do not match. `test_screen7_sanity.py` may change only if the page edit cannot satisfy the existing assertions. Screens 1–6, compliance, and the daily trend stay.

## Clarifications

### Session 2026-12-13

- Q: Which feature directory and git checkout? → A: New directory
  `specs/070-screen7-gap-tab-scope`. `.specify/feature.json` is
  repointed here. Checkout stays `main`. Spec 069 is the Screen 5
  targets page and the Screen 7 alerts chart. It already has a plan.
  It is not edited.
- Q: What is in scope to change? → A: `pages/authorities_status/page.py`.
  The alerts branch resolves the open split grid. The gap branch
  accepts only the grid for the tab that was just clicked.
  `yaml_screen.py`, the golden YAML, and `core/` stay.
  `test_screen7_sanity.py` changes only if that page edit cannot
  satisfy the current assertions.
- Q: Which cell is wrong? → A: `bottom_tabs_section.gap_reasons_breakdown`.
  The row `פער: סיום לימודים` is found. `פער_מופיע` is read as `0`.
  The golden value is `1`. The other eight gap rows stay `0`.
- Q: What must stay green? → A: `alerts` (`התרעות`, `מתחילת המלחמה`,
  `מטה יהודה` / `5434`) and `institutions_analysis`
  (`נתוני פתיחת מוס"ח`, `סיום לימודים` / `גליל עליון`, `סהכ` `12`).
  Tab order stays alerts, then gap reasons, then institutions analysis.
- Q: What if the visual is not inside a tab panel? → A: Keep the
  current full-frame grid search for that tab. A panel that shares
  the report frame, or a grid that appears only after the tab click,
  is still the active tab's grid when that region can be resolved.
- Q: May `התרעות` open Show as a table? → A: Yes, and only there.
  After `התרעות` and `מתחילת המלחמה`, if that chart visual has no
  grid whose headers expose `מתחילת_המלחמה`, call the existing Show
  as a table action on that chart. While `< חזרה לדוח` is visible,
  locate the split data table in the active report frame and read
  it. Return to the report in `try` / `finally` only after that
  read finishes. Do not rewrite the shared menu helpers. Screens
  1–6 stay on the helpers they already call.
- Q: What if the open split table is not under the tab title? → A:
  `_visuals_under_tab` is not the locator for that view. An empty
  `visuals=` string is the current miss. The active report frame
  that shows the back control is the scope.
- Q: Which grids are not the gap matrix? → A: The institutions
  table (`נתוני פתיחת מוס"ח`, `סה"כ` `12`, or a grid with zero
  columns) and the lower summary cards (`כל הרשויות`,
  `שינוי מגמה חיובי`). A mismatch logs that grid's column headers
  and the `סיום לימודים` row. The digit `1` is still the cell, not
  a hardcoded substitute.
- Q: May the Screen 7 test change? → A: Only
  `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`,
  and only when the page edit cannot make the existing assertions
  pass. The golden file stays.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gap reasons come from the open tab (Priority: P1)

A validation author runs the Screen 7 golden check. Alerts already
match. The next bottom tab is `פילוח סיבות לפערי פתיחה`. The grid
under that tab is the one that is read. The row `סיום לימודים` has
`פער_מופיע` `1`. A grid elsewhere in the frame that also contains
those headers, and that maps the same row to `0`, is not the grid.

**Why this priority**: Screen 7 is red on
`gap_reasons_breakdown` after alerts match. The row is found. The
measure is `0` against golden `1`. The lookup scans the whole report
frame.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** `פילוח סיבות לפערי פתיחה` was just clicked and the tab
   has no `time_range_filter`,
   **When** `gap_reasons_breakdown.table_data` is read,
   **Then** `פער` and `פער_מופיע` come from the grid in that tab,
   and `סיום לימודים` has `פער_מופיע` `1`.
2. **Given** another visible grid in the same frame maps
   `סיום לימודים` to `פער_מופיע` `0`,
   **When** the gap tab's grid is chosen,
   **Then** that other grid is not the one that is read.
3. **Given** the golden gap block lists eight further rows with
   `פער_מופיע` `0`,
   **When** the scoped grid is read,
   **Then** those rows still match. `1` and `0` are not hardcoded.

---

### User Story 2 - Alerts and institutions analysis stay on their readers (Priority: P1)

The same Screen 7 run still reads three bottom tabs in golden order.
Alerts still use the time-range path. Institutions analysis still
returns `סיום לימודים` / `גליל עליון` with `סהכ` `12`. A visual that
is not inside a nested tab panel still uses the full-frame search.

**Why this priority**: Alerts just started matching. Institutions
analysis is the next tab and is already green. Scoping every
frame-wide grid search would move compliance and the daily trend.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** the bottom tabs are read in YAML order,
   **When** Screen 7 finishes,
   **Then** the order is still `alerts`, then
   `gap_reasons_breakdown`, then `institutions_analysis`.
2. **Given** alerts has `time_range_filter` `מתחילת המלחמה`,
   **When** `alerts.table_data` is read,
   **Then** it still returns `מטה יהודה` and `5434` (the painted
   cell may be `5,434`). It does not use the gap tab's scoped grid
   search. When the alerts chart has no grid for that measure, the
   existing Show as a table action opens `< חזרה לדוח` and the
   split table, the rows are read from that table in the active
   report frame, and the report view returns only after the read.
3. **Given** the institutions visual is outside a nested tab panel,
   or the panels share one frame,
   **When** `institutions_analysis.table_data` is read,
   **Then** the full-frame search remains available and the row
   `סיום לימודים` / `גליל עליון` still matches.

---

### User Story 3 - A late tab grid is still the active tab (Priority: P2)

The gap grid is not in the tab panel on the first paint after the
click. The read waits inside the page timeout for that panel's
headers. It does not take a frame-level `פער_מופיע` header while
that wait is still open.

**Why this priority**: Power BI paints the tab body after the title
click. An immediate frame scan is the current `0`.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** the active tab region is known and its grid appears
   after the click,
   **When** the headers are read,
   **Then** the wait stays inside the page timeout and the grid is
   the one in that region.
2. **Given** no tab region can be resolved,
   **When** the headers are read,
   **Then** the existing full-frame search runs, as it does today
   for a visual that is not nested in a tab panel.

### Edge Cases

- The three tab titles share one report frame and no
  `role=tabpanel` exists. The content region under the selected tab
  is the scope. The report frame itself is not that region.
- The gap grid appears only after the tab title is clicked. The
  scoped search waits inside `self.timeout`. There is no sleep.
- A resolved tab region stays empty through that wait. The
  full-frame search runs afterward.
- A page-level ancestor contains both the gap grid and another
  grid. That ancestor is not the tab region.
- Alerts is a bar chart until its own Show as a table opens. That
  menu runs only on the alerts chart, and only when that chart has
  no grid for the time-range header. The `...` toolbar may appear
  only while the pointer is over the chart; the existing helper
  already hovers. A grid that is already rendered is read in place.
  While the split table is open, the tab title is not the locator.
  The gap tab does not open Show as a table when its scoped grid
  already has rows.
- A grid with no column headers, the institutions matrix, or a
  summary card is visible during the gap read. None of those is the
  gap grid. The gap read finishes before `נתוני פתיחת מוס"ח` is
  clicked.
- The failure screenshot is taken after every bottom tab has been
  read, so it shows `נתוני פתיחת מוס"ח`. That table is not the gap
  grid. The assertion path is
  `bottom_tabs_section.gap_reasons_breakdown.table_data`.
- Comments added in the page are English.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: After `פילוח סיבות לפערי פתיחה` is clicked,
  `gap_reasons_breakdown.table_data` MUST be read from the grid in
  the active tab region. The row `סיום לימודים` MUST yield
  `פער_מופיע` `1` because that is the cell in that grid, not because
  the digit is hardcoded.
- **FR-002**: The grid search for a bottom tab without
  `time_range_filter` MUST prefer the active tab panel, or the
  closest visible content region under the tab that was just
  clicked. A match elsewhere in the frame MUST NOT win while that
  region contains the headers.
- **FR-003**: When no tab region can be resolved, or the visual
  renders outside a nested tab panel, the existing full-frame grid
  search MUST still run.
- **FR-004**: When a tab region is resolved and the grid is not
  there yet, the reader MUST wait inside the page timeout. It MUST
  NOT scan the frame for `פער_מופיע` during that wait.
- **FR-005**: `alerts` MUST stay on the `time_range_filter` branch.
  `institutions_analysis` MUST keep returning its golden row.
  `available_tabs` and the child order MUST stay as they are in the
  golden block.
- **FR-006**: `_read_section`, `_read_table_rows`, compliance, and
  the daily trend MUST keep the frame-wide grid search. The
  bottom-tab branch that has no `time_range_filter` keeps its
  tab-scoped grid search.
- **FR-007**: Comments added in the page MUST be English.
- **FR-008**: The golden file, `yaml_screen.py`, and `core/` MUST
  stay unchanged. `test_screen7_sanity.py` stays unchanged unless
  the page edit cannot make its existing assertions pass.
- **FR-009**: After `התרעות` and `מתחילת המלחמה`, when the chart
  has no grid exposing `מתחילת_המלחמה`, the page MUST open that
  chart's existing Show as a table action. While `< חזרה לדוח` is
  visible, the page MUST locate the split data table in the active
  report frame and read its rows. `_visuals_under_tab` MUST NOT be
  that locator. Return to the report MUST run from `finally`, and
  only after the read finishes or raises. The shared menu helpers
  MUST stay unchanged. If the header is still missing, the failure
  MUST name the column headers visible in that open view.
- **FR-010**: The gap read MUST run in the `פילוח סיבות לפערי פתיחה`
  iteration, before `נתוני פתיחת מוס"ח` is clicked. A grid whose
  headers are the institutions columns, a grid with zero columns,
  and the lower summary cards MUST be rejected. On that mismatch
  the failure MUST log the selected grid's column headers and the
  `סיום לימודים` row. `פער_מופיע` MUST NOT be filled with `0` by
  the labeled-bar fallback for this tab.

### Key Entities

- **Gap tab**: Bottom tab `פילוח סיבות לפערי פתיחה`. No
  `time_range_filter`. Identity column `פער`. Measure `פער_מופיע`.
- **Gap grid**: The grid in the active tab region whose headers are
  those two columns. `סיום לימודים` is `1`. The other golden gap
  labels are `0`.
- **Other grid**: A visible grid in the same frame whose
  `פער_מופיע` cell for `סיום לימודים` is `0`. The frame-wide first
  columnheader selects it today.
- **Alerts tab**: `התרעות` plus `מתחילת המלחמה`. Already read by the
  time-range branch. First row `מטה יהודה` / `5434`.
- **Institutions tab**: `נתוני פתיחת מוס"ח`. Row
  `סיום לימודים` / `גליל עליון` with `סהכ` `12`. It may sit outside
  a nested tab panel and still use the full-frame search.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v` passes. `gap_reasons_breakdown` matches the golden block, including `פער_מופיע` `1` for `סיום לימודים`. `alerts` and `institutions_analysis` still match.
- **SC-002**: The product diff is `pages/authorities_status/page.py`. The golden file is not edited. `test_screen7_sanity.py` is edited only when the page change cannot satisfy the current assertions. The edit is the alerts branch of `_read_tab_section` (split grid while Show as a table is open) and the no-time-range branch's grid rejection for the gap tab. `_read_section` and `_read_table_rows` stay.
- **SC-003**: After Screen 7 is green, `test_screen1_sanity.py` through `test_screen6_sanity.py` with `-m sanity` still pass.

## Assumptions

- The golden block is already correct. `פער_מופיע: 1` on
  `סיום לימודים` stays in `data/reshuyot/db_sanity.yaml`. The page
  does not copy that digit.
- `_read_tab_section` already clicks each `tab_name` and waits with
  `wait_for_block_idle` before the grid search. This pass changes
  where that search looks, not the click order.
- Spec 069 stays the Screen 5 targets page and the first alerts
  chart plan. This pass opens Show as a table only on the Screen 7
  alerts chart, through the helpers that plan already named, and
  does not rewrite those helpers. The alerts branch does not call
  `_read_menu_rows`, because that helper returns to the report
  before the split grid can be read.
- The gap iteration rejects another tab's grid and does not
  synthesize `פער_מופיע` `0`. Institutions analysis still uses the
  same branch with its own headers.

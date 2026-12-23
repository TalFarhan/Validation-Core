# Feature Specification: Screen 1 Filter Read After Date, Screen 7 Show as a Table

**Feature Branch**: `test/rescue-dashborad` (spec directory `080-authorities-filter-read-screen7-table`; planning does not switch the checkout)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Fix Filter Ordering (Screen 1) and Power BI Stability (Screen 7). Screen 1 reads empty district and sub-district after filters are applied. Apply non-date filters first and the date last. Read non-date filters first and the date last. Wait for dependent filters to settle. Stabilize Screen 7 `_open_show_as_table` and `_back_to_report`. Evidence is run `20261223_095449`."

## Clarifications

### Session 2026-12-23

- Q: Which feature directory and git checkout? → A: New directory
  `specs/080-authorities-filter-read-screen7-table`. `.specify/feature.json`
  is repointed here. Checkout stays `test/rescue-dashborad`. Spec 079 is the
  earlier run `20261222_094125` slice and is not rewritten.
- Q: Which run is the evidence? → A: `result/runs/20261223_095449`.
  Screen 1 and Screen 7 both failed.
- Q: Did Screen 1 fail because Haifa filters never applied? → A: No. The
  screenshot paints `מחוז חיפה`, `נפת גדור`, and date `15/06/2025`. The
  assertion is `filters.district: ui='' golden='מחוז חיפה'`. Run
  `20261223_091057` failed with `filters.sub_district: ui=[]` on the same
  painted Haifa view.
- Q: Does the current Screen 1 test already apply the date last? → A: Yes,
  in the working tree used by run `20261223_095449`. District, then
  sub-district, then date. The remaining failure is the read after that
  date apply.
- Q: Is Screen 7 failing on a date-filter order compare? → A: No. Screen 7
  reached the alerts tab. `_open_show_as_table` missed `הצג כטבלה` and
  `_back_to_report` then raised. Screen 7 passed in run `20261223_094703`.
- Q: May the golden file change in this slice? → A: No. Filter labels and
  table-menu stability are reader and interaction fixes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Screen 1 reads the painted district and sub-district (Priority: P1)

A validation author opens Screen 1, applies `מחוז חיפה`, then `נפת גדור`,
then date `15/06/2025`. After the report settles, `read_screen_1_metrics`
returns those live filter labels. The golden compare sees `מחוז חיפה` and
`נפת גדור`.

**Why this priority**: Run `20261223_095449` failed on empty district
while the screenshot already painted the Haifa view. Run
`20261223_091057` failed on empty sub-district on the same painted view.

**Independent Test**: After the Screen 1 golden filters and date,
`read_screen_1_metrics()["filters"]["district"]` is `מחוז חיפה` and
`filters.sub_district` contains `נפת גדור`.

**Acceptance Scenarios**:

1. **Given** Screen 1 paints `מחוז חיפה` after the golden apply, **When**
   Screen 1 metrics are read, **Then** `filters.district` is `מחוז חיפה`.
2. **Given** Screen 1 paints `נפת גדור`, **When** Screen 1 metrics are
   read, **Then** `filters.sub_district` contains `נפת גדור`.
3. **Given** district is selected, **When** sub-district is applied,
   **Then** the live district label stays `מחוז חיפה`.
4. **Given** district and sub-district are selected, **When** the date is
   applied last, **Then** those two labels are live again before metrics
   are read.
5. **Given** filter labels are read, **When** the date is read, **Then**
   the date read happens after district and sub-district.

---

### User Story 2 - Screen 7 alerts table opens or is already readable (Priority: P1)

A validation author opens Screen 7, selects `התרעות`, then
`מתחילת המלחמה`. The alerts table is read. If Show as a table must open,
the menu contains `הצג כטבלה`. After the read, the report view returns.
A menu miss does not become a `חזרה לדוח` failure.

**Why this priority**: Run `20261223_095449` failed with hierarchy menu
items and then `'חזרה לדוח' did not leave Show as a table`. The same
test passed in run `20261223_094703`.

**Independent Test**: Screen 7 `bottom_tabs_section.alerts.table_data` is
read without `'הצג כטבלה' was not in the context menu` and without
`'חזרה לדוח' did not leave Show as a table`.

**Acceptance Scenarios**:

1. **Given** the alerts tab already shows a grid whose headers include
   `מתחילת המלחמה`, **When** alerts `table_data` is read, **Then** that
   grid is read and Show as a table is not opened.
2. **Given** the alerts chart must open Show as a table, **When** the
   context menu is a hierarchy menu, **Then** the helper retries from the
   visual header or more-options control until `הצג כטבלה` is chosen or
   a named failure is raised.
3. **Given** Show as a table never opened, **When** the alerts read
   returns, **Then** leftover menus are dismissed and the original menu
   failure is kept.
4. **Given** Show as a table did open, **When** the alerts read finishes,
   **Then** `חזרה לדוח` leaves table view before the next tab.

---

### User Story 3 - Other authorities screens keep their current apply order unless they show the same empty-filter read (Priority: P2)

Screens 2 and 3 still apply the date before slicers and passed in run
`20261223_091057`. Screens 4–7 apply the date first through
`apply_block_filters`. Screen 7 in run `20261223_095449` failed on the
alerts table, not on an empty filter read.

**Why this priority**: The user asked to check other screens, especially
Screen 7, for the same date-filter ordering issue. Changing a passing
apply order without that failure would widen the slice.

**Independent Test**: Screens 2–6 keep their current apply helpers.
Screen 7 is gated on the alerts table path.

**Acceptance Scenarios**:

1. **Given** Screens 2 and 3 currently pass with date-first apply,
   **When** this slice is implemented, **Then** those tests keep their
   current apply order.
2. **Given** Screen 7 fails on Show as a table, **When** this slice is
   implemented, **Then** the fix stays on the alerts table helpers.

### Edge Cases

- After the date apply, SmartFilter chips can disappear while the report
  refreshes. A placeholder `בחירת מחוז` or `בחירת נפה` is not a selected
  label.
- `_assert_tree` stops at the first mismatch. An empty district hides a
  later empty sub-district on the same read.
- The alerts tab can paint a grid with `סה"כ אירועים` instead of
  `מתחילת המלחמה`. That grid is not the golden measure table.
- Right-clicking the alerts plot can open `הצג את הרמה הבאה` /
  `הרחב לרמה הבאה`.
- `_read_tab_section` calls `_back_to_report` in `finally` even when
  `_open_show_as_table` raises. That return must not replace the menu
  error.
- Compact `חזרה לדוח` detection must not treat a leftover menu as an
  open export view when the export grid is closed.
- Screen 5 already treats visible `חזרה לדוח` as table view. Screen 7
  must not reopen Show as a table on an already-open export grid.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Screen 1 MUST apply `district`, then remaining non-date
  filters, then the date last.
- **FR-002**: After each Screen 1 filter selection, the page MUST wait
  until the report is idle. After `district`, `sub_district` MUST wait
  until the district label is live.
- **FR-003**: After the Screen 1 date apply, metrics MUST NOT be read
  until live `district` and `sub_district` labels are present again.
- **FR-004**: `read_screen_1_metrics` MUST read district and
  sub-district before the date.
- **FR-005**: An empty Screen 1 filter read MUST NOT be returned while
  the live controls still paint the selected labels. A timeout MUST
  raise with the shown labels.
- **FR-006**: Screens 2–7 MUST keep their current apply order in this
  slice unless a live run shows the same empty-filter read.
- **FR-007**: Screen 7 alerts MUST read an already visible grid whose
  headers include the golden measure before opening Show as a table.
- **FR-008**: `_open_show_as_table` MUST recover from a hierarchy-only
  context menu by using the visual header or more-options path.
- **FR-009**: `_back_to_report` MUST leave table view when Show as a
  table opened. When it did not open, leftover menus MUST be dismissed
  and a missing export view MUST be a clean return.
- **FR-010**: A Screen 7 menu miss MUST keep the `_open_show_as_table`
  error. `finally` MUST NOT replace it with a `חזרה לדוח` error.
- **FR-011**: `data/reshuyot/db_sanity.yaml` MUST stay unchanged in this
  slice.
- **FR-012**: `core/` MUST NOT be edited.

### Key Entities

- **Screen 1 filters**: `district` `מחוז חיפה`, `sub_district`
  `נפת גדור`, date `15/06/2025`.
- **Screen 1 live labels**: SmartFilter chips or combobox text for
  `בחירת מחוז` and `בחירת נפה`.
- **Screen 7 alerts tab**: `התרעות`, time range `מתחילת המלחמה`,
  measure column `מתחילת_המלחמה`.
- **Show as a table menu**: `הצג כטבלה` versus hierarchy items
  `הצג את הרמה הבאה` and `הרחב לרמה הבאה`.
- **Golden record**: `data/reshuyot/db_sanity.yaml`.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) stays report-agnostic and is not
  edited.
- **AC-002**: Domain page objects continue to inherit or compose
  `ReportShell`.
- **AC-003**: Hebrew labels `בחירת מחוז`, `בחירת נפה`, `בחירת תאריך`,
  `הצג כטבלה`, `חזרה לדוח`, and `התרעות` stay on
  `pages/authorities_status/page.py`.
- **AC-004**: Tests keep driving the browser through page objects.
- **AC-005**: Authorities sanity remains UI versus
  `data/reshuyot/db_sanity.yaml`. This slice does not change golden
  values.
- **AC-006**: Failure screenshots and traces stay attached to the run.

## Success Criteria *(mandatory)*

- **SC-001**: Screen 1 reads `מחוז חיפה` and `נפת גדור` after the golden
  apply, including after the date is applied last.
- **SC-002**: Screen 7 reads alerts `table_data` without a hierarchy-menu
  miss and without a false `חזרה לדוח` failure.
- **SC-003**: Screens 2 and 3 still pass with their current apply order.
- **SC-004**: `core/` has no diff.
- **SC-005**: `data/reshuyot/db_sanity.yaml` has no diff from this slice.
- **SC-006**: After approved implementation, Screen 1 and Screen 7 are
  the live gate, then the full authorities sanity suite.

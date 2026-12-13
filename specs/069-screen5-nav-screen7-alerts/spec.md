# Feature Specification: Screen 5 Targets Page and Screen 7 Alerts Table

**Feature Branch**: `main` (spec directory `069-screen5-nav-screen7-alerts`; git checkout stays put)

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Screen 5 searches `בחירת משימות מתוך יעדים` for `אספקת מים ומזון למשק חי` while the open page is `הזנות יקל״ר מלאות לייצוא`, not the targets page. Screen 7's alerts table under `מתחילת המלחמה` returns the single row `גליל עליון` instead of `מטה יהודה`. Confirm Screen 5 is the targets page before the slicer search. Match `מתחילת המלחמה` on group headers, aria-label, or the alerts container so the alerts rows are read. Comments in the page stay English."

## Clarifications

### Session 2026-12-10

- Q: Which feature directory and git checkout? → A: New directory
  `specs/069-screen5-nav-screen7-alerts`. `.specify/feature.json` is
  repointed here. Checkout stays `main`. Spec 068 is the institutions
  total (`ui='0' golden=12`) and the Screen 3 leave flag. It already
  has a plan. It is not edited.
- Q: What is in scope to change? → A: `pages/authorities_status/page.py`
  only. Screen 5: the page that is active before
  `בחירת משימות מתוך יעדים` is searched. Screen 7: the alerts-table
  grid chosen for `מתחילת המלחמה`. The tests, `yaml_screen.py`, the
  golden YAML, and `core/` stay.
- Q: What is the Screen 5 page? → A: The targets page, the one where
  `אספקת מים ומזון למשק חי` is a row of `בחירת משימות מתוך יעדים`.
  The export page `הזנות יקל״ר מלאות לייצוא` is not that page. The
  golden title stays that export caption and is not rewritten.
- Q: What does the alerts table return? → A: The rows of the alerts
  visual after `התרעות` and `מתחילת המלחמה`, including `מטה יהודה`
  and its `מתחילת_המלחמה` measure. A one-row table whose only shared
  header is `רשות` (`גליל עליון` on the compliance table, the daily
  trend, or the institutions-analysis tab) is not that table.
- Q: What stays compared? → A: Screen 5 keeps the date range, the
  other filters, `table_data`, and `show_as_table_summary`. Screen 7
  keeps the date, the policy filter, `summary`, the donut, the
  compliance table, the daily trend, and the other bottom tabs.
  Golden values are not hardcoded and are not rewritten.

### Session 2026-12-13

- Q: Why does `התרעות.table_data` still fail after the header walk? → A:
  Under `התרעות` and `מתחילת המלחמה` the visual is a bar chart. It does
  not paint `מתחילת המלחמה` as a grid header, so the read raises
  `התרעות.table_data: header was not visible`. The chart uses the
  existing Show as a table command (`הצג כטבלה`), then returns with
  `חזרה לדוח`.
- Q: Which visual is right-clicked? → A: The alerts chart in the tab
  that was just opened. The first visible grid (`_menu_host`) is the
  compliance or daily-trend stand-in and is not that chart.
- Q: What if the grid is already showing? → A: Read it. Do not open
  Show as a table. A slow menu or grid still waits inside `self.timeout`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Screen 5 selects the task on the targets page (Priority: P1)

A validation author runs the Screen 5 golden check. The report opens
from the golden title. Before any option of `בחירת משימות מתוך יעדים`
is searched, the active page is the targets page. It is not
`הזנות יקל״ר מלאות לייצוא`. The slicer then selects
`אספקת מים ומזון למשק חי` along with the other golden task labels.
The detail table and the show-as-a-table summary still match.

**Why this priority**: `result/runs/20261210_191145` fails in 7.54s at
`Slicer 'בחירת משימות מתוך יעדים' had no option 'אספקת מים ומזון למשק חי'`.
The screenshot's page caption is the export title. The search box
already holds that option, and the visible rows are the other three
task labels. `result/runs/20261210_163836` passed the same test in
29.07s with the same slicer code.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** Screen 5 has been opened from the golden title and the
   header page caption is `הזנות יקל״ר מלאות לייצוא`,
   **When** `בחירת משימות מתוך יעדים` is about to be searched,
   **Then** the targets page is made active first, and the search
   does not run on the export page.
2. **Given** the targets page is active,
   **When** the golden task list is applied,
   **Then** `אספקת מים ומזון למשק חי` is a selected option.
3. **Given** the task list was selected on the targets page,
   **When** `table_data` and `show_as_table_summary` are read,
   **Then** they still match the golden block, including the
   `אספקת_מים_ומזון_למשק_חי` cell.

---

### User Story 2 - The alerts chart is read through Show as a table (Priority: P1)

A validation author runs the Screen 7 golden check. Compliance and
the daily trend already match. The alerts tab is `התרעות`, the time
range is `מתחילת המלחמה`, and the chart is a bar chart. Show as a
table opens on that chart. The grid's first authority is
`מטה יהודה` with measure `5434`. The report view is restored
afterwards.

**Why this priority**: The live failure is
`התרעות.table_data: header was not visible`. `מתחילת המלחמה` is not
painted as a column header while the visual is a chart. An earlier
read that accepted the first `רשות` grid returned only `גליל עליון`.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** the alerts tab and `מתחילת המלחמה` are selected and no
   grid already shows `מתחילת המלחמה`,
   **When** the alerts `table_data` is read,
   **Then** Show as a table runs on the alerts chart, the rows
   include `מטה יהודה` and `מתחילת_המלחמה`, and the report view is
   restored.
2. **Given** the compliance table and the daily trend each have one
   `גליל עליון` row,
   **When** the alerts chart is chosen,
   **Then** neither of those tables is right-clicked, and the first
   visible grid is not the host.
3. **Given** the rest of Screen 7 already matches,
   **When** the alerts rows are fixed,
   **Then** the compliance table and the daily trend still match.

---

### User Story 3 - An alerts grid that is already visible is not switched (Priority: P2)

The same tab sometimes already shows a grid whose header is
`מתחילת המלחמה`. The read uses that grid. When the chart must be
switched, a slow context menu or a slow grid still finishes inside
the page timeout, and leaving the table view cannot be skipped.

**Why this priority**: Opening Show as a table on a grid that is
already correct adds a leave step the next tab does not need. A
menu that opens and is not closed leaves the next tab on the export
view.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** a grid in the alerts tab already exposes
   `מתחילת המלחמה`,
   **When** `table_data` is read,
   **Then** Show as a table is not opened.
2. **Given** the context menu or the export grid is slow,
   **When** the chart is switched,
   **Then** the wait stays inside the page timeout.
3. **Given** Show as a table opened,
   **When** the read ends, including on a failure,
   **Then** the report view is restored.

### Edge Cases

- The export caption is visible in the page rail or as the golden
  title while the targets page is already active. The guard does not
  click away from the targets page.
- Reaching the targets page clears the header dates. The golden date
  range is applied again before the task search.
- The targets control never leaves the export page. The check fails
  and names that page. It does not search the export slicer.
- `מתחילת המלחמה` is already a visible grid header in the alerts tab.
  That grid is read. Show as a table is not opened.
- The context menu or the export grid takes longer than the first
  paint. The wait stays inside the page timeout. There is no sleep.
- Show as a table opened and the row read then fails. The report
  view is still restored.
- `מתחילת המלחמה` matches more than one visual. The visual is the
  alerts chart in the tab that was just clicked, not the first grid.
- A real alerts table has a single authority row. It is still the
  alerts table when the non-identity header matches. The reject rule
  is "only `רשות` matched", not "only one row".
- Compliance and the daily trend keep their own distinctive headers
  (`התאמה להנחיות`, `שינוי מגמה יומי`). The alerts menu does not
  right-click them.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Before any option of `בחירת משימות מתוך יעדים` is
  searched or clicked, the active report page MUST be the targets
  page. The export page `הזנות יקל״ר מלאות לייצוא` MUST NOT be the
  page that is searched.
- **FR-002**: The active page MUST be read from the report header's
  current page caption (or the selected page-nav item). A visible
  copy of the golden title in the rail or on an export visual MUST
  NOT count as the targets page.
- **FR-003**: When the active caption is the export page, the reader
  MUST activate the targets page with a bounded wait and, when that
  page is not already active, a re-navigation. The visible targets
  control on the failing screenshot is `לצפייה ביעדים`.
- **FR-004**: After that navigation, if the header date range is no
  longer the golden pair, the date range MUST be applied again before
  the task search.
- **FR-005**: The task search MUST run only after a row for the label
  about to be selected is visible in that slicer. The label text
  comes from the golden list. `אספקת מים ומזון למשק חי` is not
  hardcoded.
- **FR-006**: When a grid in the alerts tab already exposes the
  non-identity golden header (`מתחילת המלחמה` for this block), that
  grid MUST be read and Show as a table MUST NOT be opened. A match
  on `columnheader` text, a group or merged header, an `aria-label`,
  or a `title` is enough. A grid whose only shared header is `רשות`
  MUST NOT be chosen.
- **FR-007**: When that grid is absent, the alerts chart MUST be
  opened with the existing Show as a table helpers (right-click or
  visual menu, then `הצג כטבלה` / `Show as a table`). The read MUST
  wait for the export grid, map rows onto the golden schema, and
  return to the report with the existing `חזרה לדוח` helper. The
  return MUST run when the menu opened, including when the row read
  fails. The menu logic MUST NOT be copied. `מטה יהודה` and
  `גליל עליון` are not hardcoded.
- **FR-008**: The alerts host MUST be the chart in the tab that was
  just clicked. The read MUST NOT call the first-visible-grid host
  and MUST NOT open Show as a table on the compliance table, the
  daily trend, or any other unrelated visual. When the alerts chart
  still does not expose the header, the read MUST raise and name
  the tab.
- **FR-009**: Compliance, the daily trend, the donut, the summary,
  and the other bottom tabs MUST keep their current readers.
- **FR-010**: Comments added in the page MUST be English.
- **FR-011**: The golden file, both sanity tests, `yaml_screen.py`,
  and `core/` MUST stay unchanged.

### Key Entities

- **Export page**: The report page whose header caption is the Screen 5
  golden title `הזנות יקל״ר מלאות לייצוא`. It is the page in the
  failing screenshot. It is not the page whose task slicer contains
  every golden option.
- **Targets page**: The Screen 5 view reached from that export page,
  identified by the control `לצפייה ביעדים`, on which
  `בחירת משימות מתוך יעדים` lists the golden task labels.
- **Task slicer**: The multi-select `בחירת_משימות_מתוך_יעדים`. Its
  options are the golden list. Selection order is the YAML order.
- **Alerts chart**: The `התרעות` visual after `מתחילת המלחמה` is
  selected. It paints as a bar chart until Show as a table. Rows are
  authorities. `מטה יהודה` is the first golden row and its
  `מתחילת_המלחמה` measure is `5434`.
- **Alerts grid**: The same visual after Show as a table, or a grid
  that already shows `מתחילת המלחמה`. It is the only grid this read
  uses.
- **One-row stand-in**: A grid that shares only `רשות` and whose single
  body row is `גליל עליון`. Compliance, the daily trend, and the
  institutions-analysis tab are this shape. They are not the alerts chart.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v` passes. The run lands on the targets page and selects `אספקת מים ומזון למשק חי`.
- **SC-002**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v` passes. Alerts `table_data` includes `מטה יהודה` under `מתחילת המלחמה`. The report view is restored after the table read. Compliance and the daily trend stay green.
- **SC-003**: The diff for the product code is `pages/authorities_status/page.py` only. The golden file and the tests are not edited.

## Assumptions

- The targets control painted on the export page is the button
  `לצפייה ביעדים`. The plan uses that caption because it is what the
  failing screenshot shows. The page does not invent a second title.
- Screen 5's later table read still uses `read_screen_5_metrics`. The
  guard does not skip `table_data` or `show_as_table_summary`.
- Under `התרעות` and `מתחילת המלחמה` the visual is a bar chart. Show
  as a table is what paints `מתחילת המלחמה` as a column. The existing
  helpers open that view and return to the report. They are not
  rewritten.
- `מתחילת המלחמה` remains a golden column key and a time-range filter.
  The reader does not hardcode it; it folds the schema header the way
  `_filter_role_name` and `_header_folds` already fold headers.
- Spec 068 stays the previous slice. This pass does not reopen the
  donut total or the Screen 3 leave.

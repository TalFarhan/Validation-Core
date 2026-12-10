# Feature Specification: Authorities Status Screen 3 YAML Sanity

**Feature Branch**: `054-authorities-screen2-sanity` (spec directory `060-authorities-screen3-sanity`; git checkout stays put)

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Implement end-to-end sanity coverage for `dashboard.screen_3_reference_yaklar` on the authorities status page, following the Screen 2 patterns (`test_authorities_screen2_matches_golden` and `pages/authorities_status/page.py`). Open Screen 3 from the block `title`. Apply declared `filters` and `date`. Read the visible main table into `table_data` with rows identified by `רשות`. Open Show as a table through the local `extract_visual_as_table` / `_open_show_as_table` helper, extract `show_as_table_summary`, and return via `חזרה לדוח`. Compare each visible section. Fail when the anchors `table_data` and `show_as_table_summary` are missing. Extend row matching to recognize `רשות` beside `name`, `date`, `English_Date`, and `מחוז`. Do not hardcode dates, filter values, column names, or expected numbers. Do not modify Screen 1 or Screen 2 tests or golden blocks. If the reader drops, shifts, or truncates visible columns or multi-line Hebrew text, fix the reader. Update the golden YAML only when a field is genuinely omitted by the live UI or export."

## Clarifications

### Session 2026-12-08

- Q: Which feature directory and git checkout? → A: New directory
  `specs/060-authorities-screen3-sanity`. `.specify/feature.json` is repointed
  here. Checkout stays `054-authorities-screen2-sanity`. Spec 059 validates
  golden-block diffs and forbids an authorities Screen 3 test. This slice is
  that test. Specs 054, 056, 057, 058, and 059 are not edited.
- Q: Which Show-as-a-table reader? → A: `extract_visual_as_table` on
  `pages/authorities_status/page.py`. Its menu pattern matches `הצג טבלה`
  and `הצג כטבלה`. `VisualTable.read_rows` stays unused on this path.
  `core/components/visual_table.py` is not edited.
- Q: Where does `רשות` row identity live? → A: In the new Screen 3 test's
  row-identity helper, after `name`, `date`, `English_Date`, and `מחוז`.
  `test_screen1_sanity.py` and `test_screen2_sanity.py` stay unchanged.
- Q: What does the current golden block contain? → A: `title`, `date`,
  `table_data` (rows keyed by `רשות`), and `show_as_table_summary`. No
  `filters` key today. A `filters` mapping, when later present, is applied
  in YAML key order after `date`.
- Q: When may the golden file change? → A: After the reader returns every
  visible column and the full multi-line cell text, a field the live export
  still omits may be removed from `dashboard.screen_3_reference_yaklar` only.
  `screen_1_national_status` and `screen_2_service_targets` stay byte-stable.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Screen 3 is opened and read (Priority: P1)

A validation author opens הערכת מצב רשויות, navigates to Screen 3 with the
golden title, applies the date and any filters declared in
`dashboard.screen_3_reference_yaklar`, and reads the screen into the same
keys the YAML uses.

**Why this priority**: There is no authorities Screen 3 reader. The golden
block cannot be checked until `read_screen_3_metrics` exists.

**Independent Test**: `read_screen_3_metrics()` returns `date`, `filters`,
`table_data`, and `show_as_table_summary` after the golden date (and
filters, when present) have been applied. `title` is absent from the
returned dict.

**Acceptance Scenarios**:

1. **Given** the golden block has `title`, **When** the test starts,
   **Then** that string is passed to `open_screen_3` and is used only to
   click the page-navigation control.
2. **Given** the block has `date`, **When** navigation finishes, **Then**
   that date is selected before any filter and before the read.
3. **Given** the block has `filters`, **When** the date has been applied,
   **Then** each filter is applied in YAML key order. A string is one
   selection. A list is one selection per item. A later selection leaves
   the earlier label selected.
4. **Given** Screen 3 is idle, **When** `read_screen_3_metrics` runs,
   **Then** `table_data` is the visible main table and each row can be
   found by `רשות`.
5. **Given** the summary visual is on the page, **When** the read runs,
   **Then** `extract_visual_as_table` opens Show as a table, the summary
   mapping is taken from that grid, and `חזרה לדוח` leaves the export.

---

### User Story 2 - The golden walk checks every visible section (Priority: P1)

The same author loads `dashboard.screen_3_reference_yaklar` and compares
each key the page actually shows. `title` is skipped. Missing anchors fail
the test.

**Why this priority**: A reader that is never compared to the golden block
does not guard the screen.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`.

**Acceptance Scenarios**:

1. **Given** the golden block, **When** the walk runs, **Then** `title` is
   not compared to a field in the read dict.
2. **Given** a visible section key other than `title`, **When** the walk
   reaches it, **Then** the UI value matches the golden value. Integers
   match grouped digits. Floats match the displayed number. Strings match
   after bidi marks and outer whitespace are removed.
3. **Given** `table_data` or `show_as_table_summary` is in the golden block
   and was not checked, **When** the walk finishes, **Then** the test fails
   and names that YAML path.
4. **Given** an extra UI row or an extra UI column, **When** the walk
   finishes, **Then** those extras do not fail the test.

---

### User Story 3 - Rows match on `רשות` (Priority: P1)

`table_data` rows in the golden file identify an authority with `רשות`.
The Screen 3 row helper recognizes that key beside the keys Screen 2
already recognizes.

**Why this priority**: Without `רשות`, the walk looks up rows by `title`
and reports every authority row as missing.

**Independent Test**: A golden row whose first object contains `רשות` is
indexed by that field. A row whose first object contains `מחוז` and not
`רשות` is still indexed by `מחוז`.

**Acceptance Scenarios**:

1. **Given** the first `table_data` object contains `רשות`, **When** rows
   are matched, **Then** the identity key is `רשות`.
2. **Given** the first object contains `name`, `date`, `English_Date`, or
   `מחוז` and does not contain an earlier key in that list, **When** rows
   are matched, **Then** the identity key is that earlier field.
3. **Given** this slice, **When** the Screen 1 and Screen 2 test modules
   are reviewed, **Then** their row-identity helpers are unchanged.

---

### User Story 4 - Visible text survives the read (Priority: P2)

If the table reader drops a visible column, shifts cells, or keeps only the
first line of a wrapped Hebrew cell such as `התייחסות_יקלר`, the author
fixes that reader and then re-reads. The golden block changes only when the
corrected export still lacks a field.

**Why this priority**: A truncated narrative cell would be stored as a
short golden string and would hide the defect.

**Independent Test**: The cell text compared for a multi-line column is the
full visible text of that cell. A column painted in the export remains a
key on the row.

**Acceptance Scenarios**:

1. **Given** a cell paints more than one line, **When** Screen 3 reads it,
   **Then** every visible line is part of the cell value.
2. **Given** the export header contains spaces, **When** the row is keyed,
   **Then** whitespace inside the header is folded to `_` so the key matches
   the golden field without a column whitelist.
3. **Given** the corrected read still has no column for a golden field,
   **When** the golden block is updated, **Then** only that field under
   `dashboard.screen_3_reference_yaklar` is removed, in place, UTF-8, one
   key per line.
4. **Given** the live UI shows an empty table, `NaN`, `Error`, or a broken
   layout where the block expects rows, **When** the failure is diagnosed,
   **Then** the slice stops. Those states are not written into the golden file.

### Edge Cases

- The golden block has no `filters` key. The test applies none. The reader
  may return `filters` as an empty mapping. The walk does not require a
  filters section that the YAML omits.
- Show as a table is already open from an earlier visual. The reader leaves
  it through `חזרה לדוח` before the next visual is read, and leaves it again
  after the summary export.
- The main table is virtualized. The read scrolls until the golden identity
  values that are visible in the export have been collected. Extra UI rows
  stay ignored.
- A header and a cell disagree by quote spelling (`"` versus gershayim).
  The navigation title uses the existing quote-spelling variants. Cell
  comparison uses the same plain-text rule as Screen 2.
- Portal login, a missing report, or a spinner that never settles is an
  environment failure. The golden file and the assertion helpers stay.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The slice MUST add `read_screen_3_metrics` on
  `AuthoritiesStatusPage`. The method MUST return a dict whose keys include
  `date`, `filters`, `table_data`, and `show_as_table_summary`.
- **FR-002**: The test MUST open Screen 3 by passing the block `title` into
  the page. The walk MUST skip `title`. The page MUST NOT treat `title` as
  a metric.
- **FR-003**: The test MUST apply `date` when that key is present, then each
  entry of `filters` in YAML key order, then wait until Screen 3 is idle
  before the read. A list value MUST be one selection per item.
- **FR-004**: `table_data` MUST be the visible main table. Rows MUST be
  matchable by `רשות` when that key is present on the golden row.
- **FR-005**: `show_as_table_summary` MUST be produced by
  `extract_visual_as_table` (which calls `_open_show_as_table`). The menu
  label `הצג טבלה` MUST be accepted. The read MUST return through
  `חזרה לדוח`. `VisualTable.read_rows` MUST NOT be called for this block.
- **FR-006**: The test module MUST be
  `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`, with
  `test_authorities_screen3_matches_golden` marked `sanity`. It MUST load
  `dashboard.screen_3_reference_yaklar` through the same YAML loader pattern
  as Screen 2.
- **FR-007**: The walk MUST fail when `table_data` or
  `show_as_table_summary` is present in the golden block and was not checked.
- **FR-008**: The Screen 3 row-identity helper MUST check `name`, then
  `date`, then `English_Date`, then `מחוז`, then `רשות`, then fall back to
  `title`.
- **FR-009**: Dates, filter values, column names, municipality names, and
  expected numbers MUST NOT be added as literals in the page or the test in
  order to pass. The golden title is an argument. Identity keys that already
  exist on Screen 2, plus `רשות`, may be recognized as keys.
- **FR-010**: A visible column or multi-line cell that the reader drops,
  shifts, or truncates MUST be fixed on the Screen 3 read path. Screen 2's
  current first-line grid read MUST keep its current result.
- **FR-011**: The golden file MAY change only inside
  `dashboard.screen_3_reference_yaklar`, and only to drop a field the
  corrected export does not return. `screen_1_national_status` and
  `screen_2_service_targets` MUST stay unchanged. The file MUST stay UTF-8.
  Edits MUST be in place.
- **FR-012**: Empty data, `NaN`, `Error`, or a broken layout where the block
  expects rows MUST stop the slice. Those states MUST NOT be copied into the
  golden file, and assertion helpers MUST NOT be weakened to pass them.
- **FR-013**: `test_screen1_sanity.py`, `test_screen2_sanity.py`, `core/`,
  root `conftest.py`, and specs 054, 056, 057, 058, and 059 MUST NOT be
  edited.

### Key Entities

- **Golden block**: `dashboard.screen_3_reference_yaklar` in
  `data/reshuyot/db_sanity.yaml`.
- **Navigation title**: The `title` string. It opens Screen 3. It is not a
  compared field.
- **Main table**: `table_data`, a list of mappings. The identity key for the
  current rows is `רשות`.
- **Summary export**: `show_as_table_summary`, one mapping taken from the
  Show-as-a-table grid.
- **Live read**: The dict from `read_screen_3_metrics()` after the declared
  date and filters.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: `core/portal` and `core/components` MUST NOT be edited.
  `VisualTable.read_rows` stays as it is. Screen 3 composes the existing
  local `extract_visual_as_table`.
- **AC-002**: The test body MUST call page methods for open, filter, idle,
  visibility, and read. It MUST NOT grow locators.
- **AC-003**: Root `conftest.py` MUST NOT be edited and MUST NOT import a
  report page. The existing `authorities_status_dashboard` fixture stays.
- **AC-004**: No new SQL client. This sanity block stays UI versus golden YAML.
- **AC-005**: No `sleep`, `wait_for_timeout`, or `networkidle`.
- **AC-006**: Screen 1 and Screen 2 public methods keep their contracts.
  `DASHBOARD_SEARCH_TERM` stays `הערכת מצב רשויות`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `test_authorities_screen3_matches_golden` loads
  `dashboard.screen_3_reference_yaklar` and compares every checked section
  to `read_screen_3_metrics`.
- **SC-002**: `title` is used to open the page and is absent from the
  comparison.
- **SC-003**: A `table_data` row is found by `רשות`. Show as a table is
  opened by `extract_visual_as_table` and closed with `חזרה לדוח`.
- **SC-004**: The reported command is
  `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`,
  with pass or fail. Screen 2 is run with
  `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v`
  when a shared helper's default output changed.
- **SC-005**: Screen 1 and Screen 2 tests and their golden blocks are
  unchanged. A product-bug read is reported and is not copied into the
  golden file.

## Assumptions

- Git checkout stays on `054-authorities-screen2-sanity`. Planning does not
  switch branches.
- The portal session is the existing `authorities_status_dashboard` fixture.
- Screen 3 date and district slicers reuse the role names Screen 1 and
  Screen 2 already use (`בחירת תאריך`, `בחירת מחוז`, `בחירת נפה`).
- `התייחסות_יקלר` is an example of a multi-line narrative column. It is not
  a whitelist entry to hardcode.
- The checked-in golden values are the expected display. This plan does not
  invent replacement numbers.

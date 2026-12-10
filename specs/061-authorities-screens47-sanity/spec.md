# Feature Specification: Authorities Status Screens 4–7 YAML Sanity

**Feature Branch**: `054-authorities-screen2-sanity` (spec directory `061-authorities-screens47-sanity`; git checkout stays put)

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Implement end-to-end, YAML-driven sanity coverage for Screens 4, 5, 6, and 7 (`dashboard.screen_4_protection_and_activation` through `dashboard.screen_7_educational_institutions`), generalizing the existing Screen 1–3 architecture so the implementation is completely generic while still supporting independent per-screen test runs (`test_screen4_sanity.py`..`test_screen7_sanity.py`)."

## Clarifications

### Session 2026-12-08

- Q: Which feature directory and git checkout? → A: New directory
  `specs/061-authorities-screens47-sanity`. `.specify/feature.json` is
  repointed here. Checkout stays `054-authorities-screen2-sanity`. Spec 060
  is the authorities Screen 3 test and is not edited. Specs 054 and 056–059
  are not edited.
- Q: Where do the four tests live? → A: Beside Screens 1–3, under
  `tests/sanity/authorities_status_dashboard/`. The short example
  `pytest tests/test_screen4_sanity.py` is the same file name in that
  existing suite directory. Marker `sanity`. Verbosity `-v` (already in
  `pytest.ini` `addopts`, and repeated on the command the way Screen 3 is run).
- Q: Where does the shared assertion live? → A: One helper module in the
  authorities sanity package. Each screen file only loads its block and
  calls that helper. The helper is not added under `tests/helpers/`.
  `test_screen1_sanity.py`, `test_screen2_sanity.py`, and
  `test_screen3_sanity.py` stay unchanged, including their private walks.
- Q: Which Show-as-a-table reader? → A: `extract_visual_as_table` /
  `_open_show_as_table` on `pages/authorities_status/page.py`. The menu
  pattern matches `הצג טבלה` and `הצג כטבלה`. `VisualTable.read_rows` stays
  unused on this path. `core/components/visual_table.py` is not edited.
- Q: What is compared, and what is only a locator? → A: `title` (block or
  nested), `tab_name`, `active_tab`, `screen_number`, `view_mode`, and a
  visual `type` open or dispatch. They are not data fields. A filter value
  `null` is not applied and not compared. The string `X` means the control
  or cell exists and is non-empty. A golden `null` inside a data section is
  not asserted and is not replaced from the UI.
- Q: Screen 5 `show_as_table_summary.סך_הכל` is `ui=''` while every other
  summary cell matches, including a real `0` in another column. What is
  fixed? → A: The matrix summary column header is folded from its full
  painted text (every line, format characters removed, whitespace to `_`)
  and columns outside the first viewport are merged by column index. The
  header text is not a Python constant. Golden `0` stays. An empty UI
  value fails and is not written back.
- Q: Screen 6 reports that the card for the first `roles` entry was not
  visible. What is a match? → A: The card header's own normalized label
  equals that entry's `role`. A longer header that only contains the role
  is a different card. `summary` and `municipalities`, including
  `התייצב`, are read inside the matched card. The role string stays in
  the YAML.
- Q: Screen 7 raises that `סך הכל` was not visible on
  `educational_institutions`, after the screen itself opened. What is
  located? → A: The block is a `donut`. `סך_הכל` is a measure inside it,
  painted in the total callout, and the visual title is the container
  heading. The resolver uses that title and parent context, then reads
  `סך_הכל`, `אחוז_פתיחה`, and `פירוט` from inside the visual, then
  continues to the tables and bottom tabs. The first Hebrew leaf is not
  the visual title.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Screen 4 protection and activation (Priority: P1)

A validation author opens הערכת מצב רשויות, navigates with
`dashboard.screen_4_protection_and_activation.title`, skips every null
filter, and checks the summary, the donut KPIs, and the optimal-protection
donuts, gauges, and cards.

**Why this priority**: Screen 4 has no date and no selected filter. It is
the smallest proof that navigation, null filters, summaries, donuts,
gauges, and cards come from the YAML shape.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** the block has `title`, **When** the test starts, **Then** that
   string opens the screen and is not compared as a field.
2. **Given** every filter value is `null` and the block has no `date`,
   **When** filters are applied, **Then** no slicer selection runs.
3. **Given** `summary`, `kpis`, and `optimal_protection` are in the block,
   **When** the read finishes, **Then** each leaf the YAML defines is
   compared, and `type` is not compared.
4. **Given** `screen_number` is present, **When** the walk runs, **Then**
   that key is not treated as a UI value.

---

### User Story 2 - Screen 5 tasks and targets (Priority: P1)

The same author opens Screen 5 from its `title`, applies the multi-select
task list, leaves the null filters untouched, and reads the detail table
and the show-as-a-table summary through the local show-as-a-table helper.

**Why this priority**: Screen 5 is the screen whose `view_mode` is
`הצג טבלה`, and whose filter value is a list.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** `view_mode` is `הצג טבלה`, **When** `table_data` and
   `show_as_table_summary` are read, **Then** the local helper opens that
   menu and returns through `חזרה לדוח`. `VisualTable.read_rows` is not called.
2. **Given** `בחירת_משימות_מתוך_יעדים` is a list and the other filters are
   `null`, **When** filters are applied, **Then** each list item is
   selected and each `null` is skipped.
3. **Given** a detail row has `רשות`, **When** rows are matched, **Then**
   that key identifies the row. `סך_הכל` stays on the summary mapping and
   is filled from the matrix summary column after the full header is
   folded and off-screen columns are merged.

---

### User Story 3 - Screen 6 role attendance (Priority: P1)

The author opens Screen 6, applies the date and the one non-null district
filter, and checks each role card.

**Why this priority**: Role cards are a list of objects keyed by `role`,
with a summary and municipality rows. One role repeats an authority and
distinguishes the rows with `תפקיד_נוסף`.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** `date` and a non-null filter, **When** the screen opens,
   **Then** the date is applied first and the null filters are skipped.
2. **Given** `roles`, **When** the read runs, **Then** each card matches
   the YAML `role` by exact equality of that card's own header, a longer
   header that only contains the role stays a different card, and
   `summary` contains the count fields the YAML lists.
3. **Given** a municipality row, **When** `התייצב` is a boolean, **Then**
   a check indicator is true and a cross indicator is false.
4. **Given** two rows share `רשות` and differ by `תפקיד_נוסף`, **When**
   rows are matched, **Then** both fields identify the row.

---

### User Story 4 - Screen 7 educational institutions (Priority: P1)

The author opens Screen 7, applies the date and the one non-null policy
filter, and checks the summary, the institutions donut, the compliance
table, the daily-trend tab, and each bottom tab.

**Why this priority**: Screen 7 adds tab switching, a tab-level time-range
value, a breakdown donut, a two-key row, and a `total` mapping.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** `bottom_tabs_section`, **When** the read runs, **Then** each
   tab named in that section is selected, and a tab that has
   `time_range_filter` is read after that value is selected.
2. **Given** a bottom tab is a chart rather than a grid, **When** its
   `table_data` is read, **Then** the local show-as-a-table helper is
   used. `VisualTable.read_rows` is not called.
3. **Given** a row has both `סיבות_לפערי_פתיחה` and `רשות`, **When** rows
   are matched, **Then** both keys identify the row, and `total` is
   compared as its own mapping.
4. **Given** `daily_trend_summary.active_tab`, **When** that section is
   read, **Then** that tab is selected before its `table_data` is read.
   `secondary_tab` is confirmed as a tab, and no rows are invented for it.
5. **Given** `educational_institutions` is a `donut` whose key is not a
   Hebrew visual title, **When** the read runs, **Then** the visual is
   located by its container heading, and `סך_הכל`, `אחוז_פתיחה`, and
   `פירוט` are read inside that visual. The measure leaf is not used as
   the visual title. The tables and bottom tabs are still read.

---

### Edge Cases

- A golden string `X` passes when the UI value is non-empty and is not
  `NaN` or `Error`. It does not have to equal `X`.
- A golden `null` on a filter is skipped. A golden `null` inside table or
  card data is not compared and is not written back from the UI.
- An empty read, `NaN`, or `Error` where the golden value is a real number
  or a real sentence fails the test. That failure does not edit the YAML.
- Extra UI rows or extra selected chips do not fail when every golden row
  and every golden chip is present. A missing golden row fails.
- A wrapped Hebrew cell keeps every visible line. A header keeps every
  painted line, drops format characters, and folds whitespace to `_` so
  the golden key matches the painted header. Columns outside the first
  viewport join the same summary record by column index. A dropped,
  shifted, or truncated column is a reader defect. The golden block
  changes only when the corrected export still does not contain that
  field.
- The summary key that contains a trailing space stays that exact key.
- Quote variants of a title or label match through the existing spelling
  helper. Titles are not copied into Python as constants.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `AuthoritiesStatusPage` MUST open any of these four screens
  from `block["title"]` through one navigation method. Thin methods
  `open_screen_4` through `open_screen_7` MUST call that method. `title`
  MUST NOT be asserted as data. Screens 1–3 navigation methods MUST keep
  their current behavior.
- **FR-002**: One filter method MUST read `date` and `filters` from the
  block. `date`, when present, is applied first. A filter whose value is
  `null` is skipped. A string is one selection. A list is one selection
  per item, and a later selection MUST leave the earlier label selected.
  The accessible name of a filter key is that key with `_` replaced by a
  space. The `date` key MUST reuse the existing date combobox path.
- **FR-003**: One reader MUST walk the keys present on the block and
  return a dict for the data sections. Thin methods
  `read_screen_4_metrics` through `read_screen_7_metrics` MUST call that
  reader with the loaded block. The reader MUST NOT embed screen titles,
  dates, filter values, KPI names, tab names, column headers, or expected
  numbers.
- **FR-004**: Dispatch MUST follow the YAML shape: summary and nested
  cards; donuts (`status`, `count`, `percentage`, a totals leaf, a
  percent leaf, and any breakdown mapping); gauges (`min`, `value`,
  `max`); cards (`value`); tables; `show_as_table_summary`; `roles`; and
  `bottom_tabs_section`. `type` is a hint for that dispatch and is not a
  compared value. A donut whose YAML key is a Hebrew visual title keeps
  that title. A donut whose key is not a Hebrew visual title MUST be
  located by the visual container's heading. Measure leaves inside that
  mapping, including the totals leaf and the breakdown, MUST be read from
  inside the visual. The first Hebrew leaf MUST NOT be used as the visual
  title.
- **FR-005**: A table row MUST be identified by every identity key present
  on that golden row, in this order when more than one is present:
  `רשות`, `פער`, `אזור_הנחייה`, `role`, `name`, `date`, `English_Date`,
  `מחוז`, `סיבות_לפערי_פתיחה`. `תפקיד_נוסף` joins that identity when the
  row has it. A `total` mapping, and a summary field `סך_הכל`, are totals,
  not detail rows. A list of strings matches by membership.
- **FR-006**: `view_mode` of `הצג טבלה`, the key `show_as_table_summary`,
  and any `table_data` whose visual is not already a grid MUST be read
  with `extract_visual_as_table` / `_open_show_as_table`. The read MUST
  return through `חזרה לדוח`. `VisualTable.read_rows` MUST NOT be used.
  A `show_as_table_summary` header MUST be folded from the header's full
  painted text after format characters are removed, and columns outside
  the first viewport MUST be merged by column index into one summary
  record. The header text MUST NOT be a constant in the page or the tests.
  A golden numeric field that still has no folded header fails as an
  empty read and MUST NOT be written into the YAML.
- **FR-007**: `roles` MUST match a card when the card header's own
  normalized label equals that item's `role`. A longer header that only
  contains the role MUST stay a different card. `summary` and
  `municipalities` MUST be read from inside the matched card. `התייצב`
  MUST be the boolean from the check or cross indicator. The role string
  MUST come from the YAML.
- **FR-008**: `bottom_tabs_section` MUST select each tab the block defines.
  A tab-level `time_range_filter` MUST be applied before that tab's
  `table_data` and `total` are read. `available_tabs` MUST be visible
  tabs. `active_tab` selects a tab. `secondary_tab` and
  `secondary_time_range` confirm that the named control exists.
- **FR-009**: The string `X` MUST pass when the UI node exists and its
  text is non-empty and is not `NaN` or `Error`. A real golden value that
  comes back empty, `NaN`, or `Error` MUST fail. The test MUST NOT write
  the UI read back into the golden file.
- **FR-010**: Four test modules MUST exist:
  `test_screen4_sanity.py`, `test_screen5_sanity.py`,
  `test_screen6_sanity.py`, and `test_screen7_sanity.py`. Each loads only
  its `dashboard.screen_*` block, uses the `authorities_status_dashboard`
  fixture and the `sanity` marker, and calls the single shared assertion
  helper. Each file MUST be runnable on its own.
- **FR-011**: `docs/COVERAGE_CATALOG.md` MUST gain one section per screen,
  in the same three-column table as Screens 1–3. Existing Screen 1–3 rows
  stay.
- **FR-012**: Screen 1, Screen 2, Screen 3, and Screen 4 tests and their
  golden blocks MUST NOT be modified. Screen 4's current reader results
  MUST stay. A golden edit, when the corrected export omits a field,
  MUST stay inside the one screen block under test among Screens 5–7.
  `core/` MUST NOT be edited. The git checkout MUST stay
  `054-authorities-screen2-sanity`.
- **FR-013**: A missing data section that the block contains MUST fail
  with a path that starts at `dashboard.screen_4_protection_and_activation`,
  `dashboard.screen_5_tasks_and_targets`,
  `dashboard.screen_6_yaklar_attendance`, or
  `dashboard.screen_7_educational_institutions`. Failure text MUST include
  the YAML path and the UI and golden values.

### Key Entities

- **Screen block**: One of the four `dashboard.screen_*` mappings. `title`
  navigates. `date` and `filters` are inputs. The remaining mappings and
  lists are the sections to read.
- **Filter mapping**: Keys are slicer ids. `null` means skip. A string is
  one label. A list is many labels.
- **Donut / gauge / card**: A mapping whose `type` selects the reader.
  Compared leaves are the other keys in that mapping.
- **Table**: A list of row mappings, or a `show_as_table_summary` mapping.
  Row identity is the tuple of identity keys on the row.
- **Role card**: `role`, `summary` counts, and `municipalities` with
  `רשות`, boolean `התייצב`, and optional `תפקיד_נוסף`.
- **Tab section**: `tab_name` or `active_tab` selects the tab. Optional
  `time_range_filter` selects a range. `table_data` and `total` are the
  compared data.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) stays report-agnostic and is not
  edited. Login, catalog search, iframe wait, and last-refresh stay on
  `ReportShell`.
- **AC-002**: `AuthoritiesStatusPage` already subclasses `ReportShell`.
  New methods MUST NOT re-implement login, catalog search, iframe wait,
  or last-refresh.
- **AC-003**: The opened screen is ready when the spinner is gone and the
  title just used for navigation is visible. That locator stays on the
  domain page.
- **AC-004**: `open_screen_1` is not a method today. `open_screen_2`,
  `open_screen_3`, `read_screen_1_metrics`, `read_screen_2_metrics`, and
  `read_screen_3_metrics` keep their contracts. The new generic methods
  are additive.
- **AC-005**: Layer 2 is composed, not edited. `Slicer` receives a
  definition whose display name came from the YAML key. `KPI` receives a
  title that came from the YAML key. `core/` MUST NOT load
  `data/reshuyot/db_sanity.yaml` and MUST NOT gain these Hebrew labels.
- **AC-006**: The page object stays `pages/authorities_status/page.py`.
  This slice adds no SQL client.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Each of the four pytest commands passes on its own after the
  last reader fix, or fails with a `dashboard.screen_*` path that names
  the mismatched leaf.
- **SC-002**: Running one screen file does not require the other screen
  files. Screens 1–4 are not part of the gate for the three reader fixes
  unless a shared helper they already call changes its default result.
- **SC-003**: No Python file in this slice contains a screen title, a
  golden date, a filter value, a KPI name, a tab name, a column header,
  or an expected number from the four blocks.
- **SC-004**: A golden field that holds a real value is still that value
  after the run. An empty, `NaN`, or `Error` read does not replace it.
- **SC-005**: Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet
  page are not edited.

## Assumptions

- The four golden blocks already in `data/reshuyot/db_sanity.yaml` are the
  source of truth. This slice does not invent replacement numbers.
- The authorities sanity fixture and `bind_dashboard` already open
  הערכת מצב רשויות. No new fixture is required.
- `הצג טבלה` on Screen 5 and on Screen 7 bottom tabs is the same menu the
  Screen 3 helper already clicks. Widening `VisualTable` is out of scope.
- A value mismatch against a real golden number is a test failure. The
  YAML is updated only when the corrected UI or export does not contain
  the field at all.
- Portal credentials and the live report are available when the four
  commands are run. This planning command does not run them.

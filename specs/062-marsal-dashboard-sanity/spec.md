# Feature Specification: Marsal Dashboard YAML Sanity

**Feature Branch**: `054-authorities-screen2-sanity` (spec directory `062-marsal-dashboard-sanity`; git checkout stays put)

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Add YAML-driven sanity coverage for the Marsal (`מרס\"ל`) dashboard, following the architecture and conventions of the existing YAML sanity suites. Source of truth is `data/marsel/db_sanity.yaml` under `dashboard`. Keep the existing smoke test. Fix the `bottom_action` nesting so PyYAML can load the file, then do not edit that file again."

## Clarifications

### Session 2026-12-08

- Q: Which feature directory and git checkout? → A: New directory
  `specs/062-marsal-dashboard-sanity`. `.specify/feature.json` is
  repointed here. Checkout stays `054-authorities-screen2-sanity`.
  Spec 061 is the authorities Screens 4–7 slice and is not edited.
- Q: Where does the test live? → A: `tests/sanity/marsal_dashboard/`.
  Fixture `bind_dashboard(MarsalPage)`. Marker `sanity`. Gate command
  `pytest tests/sanity/marsal_dashboard/ -m sanity -v`.
- Q: Where does the comparison live? → A: A helper next to the test,
  same role as `yaml_screen.py`. Not under `tests/helpers/`. No SQL
  client.
- Q: What is a locator, and what is data? → A: `title`, `label` when it
  names a control or visual, `id`, `chart_type`, `type`, `direction`,
  `theme`, and `table_columns` locate or dispatch. They are not compared
  as data. `brand.name` and `brand.subtitle` are visible text and are
  compared. Measure fields (`value`, `total`, `percentage`) are compared.
  A row is found by every other field on that row.
- Q: What may change in `data/marsel/db_sanity.yaml`? → A: Only moving
  `bottom_action` out of the `charts_panel` sequence, with `id`,
  `label`, `type`, and every other value unchanged. After that, the
  file is not edited. Empty UI, `NaN`, `Error`, or a different real
  number fails the test.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Golden file loads (Priority: P1)

A validation author loads `data/marsel/db_sanity.yaml`. `bottom_action`
is a sibling of `charts_panel` under `dashboard`, and PyYAML returns the
`dashboard` mapping.

**Why this priority**: The file does not load today. No reader can run
until this one structural move is done.

**Independent Test**: `yaml.safe_load` on `data/marsel/db_sanity.yaml`
returns a mapping whose `dashboard.bottom_action.id` is
`resource_consumption_over_time`, and `dashboard.charts_panel` is a
sequence that does not contain that key.

**Acceptance Scenarios**:

1. **Given** `bottom_action` is nested inside the `charts_panel`
   sequence, **When** the file is loaded, **Then** PyYAML raises
   `ParserError` at that key.
2. **Given** `bottom_action` is moved to the same level as
   `charts_panel`, **When** the file is loaded, **Then** `dashboard`
   contains both keys, and `id`, `label`, and `type` are unchanged.
3. **Given** the file loads, **When** any later UI read is empty,
   `NaN`, `Error`, or a different number, **Then** the test fails and
   the file is not rewritten.

---

### User Story 2 - Dashboard matches the golden block (Priority: P1)

A validation author opens מרס"ל through the existing page, applies the
sidebar date and filters from the YAML, and checks the sidebar, the KPI
row, the requests panel, the charts, and the bottom button against
`dashboard`.

**Why this priority**: This is the sanity coverage the suite exists to
provide. The smoke freshness test stays as it is.

**Independent Test**: `pytest tests/sanity/marsal_dashboard/ -m sanity -v`

**Acceptance Scenarios**:

1. **Given** the Marsal fixture has opened the report, **When** the
   sanity test runs, **Then** it calls the existing `navigate`, applies
   `right_sidebar.date_range` (`start_date`, then `end_date`) and each
   `filters` item in YAML order, waits until no spinner is visible, reads
   one dict in the shape of `dashboard`, and compares it to the golden
   block.
2. **Given** a filter value is `null`, **When** filters are applied,
   **Then** that item is skipped and is not compared. A string is one
   selection. A later selection does not clear an earlier one. The reset
   control is not clicked.
3. **Given** a node is a `metric_card` with `value`, **When** it is
   read, **Then** Layer 2 `KPI` is called with `title`, and `value` is
   compared. `theme` is not compared.
4. **Given** a node has `items`, `breakdown`, or `metrics`, **When** it
   is compared, **Then** each golden row is found by every field other
   than `value`, `total`, or `percentage`, and only those measure fields
   are compared. Extra rows on screen pass. A missing golden row fails.
5. **Given** a visual has `data` and `table_columns`, **When** it is
   read, **Then** `VisualTable.read_rows` is used on the visual located
   by `title`. The show-as-a-table menu is not reimplemented.
6. **Given** a visual has `data` and no `table_columns`, **When** it is
   read, **Then** `Chart.read` is tried by `title`. If that reading does
   not contain the block's rows, `VisualTable.read_rows` is used. No
   treemap or line reader is added under `core/`.
7. **Given** a visual has `chart_type` and no `value`, `items`, or
   `data`, **When** it is checked, **Then** `title` is visible and the
   visual is non-empty. No data points are invented.
8. **Given** `has_info_icon` is true, **When** the card located by
   `title` is checked, **Then** a visible info control exists inside it.
9. **Given** `brand.name` and `brand.subtitle`, **When** the sidebar is
   checked, **Then** both strings are visible.
10. **Given** `reset_filters_button`, `navigation_buttons`, or
    `bottom_action`, **When** the control is checked, **Then** a visible
    control whose accessible name matches `label` exists, and it is not
    clicked.
11. **Given** the golden value is the string `X`, **When** it is
    compared, **Then** the UI value is non-empty and is neither `NaN`
    nor `Error`. The literal character `X` is not required.
12. **Given** a measure differs, **When** the assertion fails, **Then**
    the message is `<yaml path>: ui=... golden=...`. **Given** the
    anchor used to locate a node is missing, **When** the assertion
    fails, **Then** the message is `העוגן לא נמצא ולכן הבלוק לא נבדק`.

---

### User Story 3 - Coverage catalog lists Marsal (Priority: P2)

A reader of the coverage catalog finds Marsal in the same column layout
as the other YAML sanity tables, and every existing row is still there.

**Why this priority**: The catalog is the map of golden key to page
method to test. The suite is incomplete if the map omits Marsal.

**Independent Test**: `docs/COVERAGE_CATALOG.md` has a Marsal sanity
table whose columns are `מפתח ב-YAML`, `שיטה בדף`, and `טסט`, and the
credit, hasbara, hosen, and authorities tables are unchanged.

**Acceptance Scenarios**:

1. **Given** the existing sanity tables, **When** the catalog is
   updated, **Then** a Marsal section is added and no existing row is
   removed or rewritten.

### Edge Cases

- `selected_value` of `הכל` is a real selection. The suite has no
  reserved skip word for it.
- A later filter must not clear `מחוז דן` or any earlier selection, and
  must not click `אפס מסננים`.
- Integer and float measures still match when the UI paints thousand
  separators, spaces, or a `%` sign. `percentage` is numeric.
- ASCII `"` and Hebrew gershayim `״` are the same character when
  locating and when comparing.
- `null` is not compared and is not written back.
- Booleans, including `has_info_icon`, are compared as booleans.
- An empty visual with a visible title fails the presence check. The
  reader does not invent sub-districts or municipalities for the map.
- The show-as-a-table menu is extended only when its label is not
  already `הצג כטבלה` or `Show as a table`.
- The freshness smoke test is not part of this gate and is not edited.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The suite MUST load `dashboard` from
  `data/marsel/db_sanity.yaml` after moving `bottom_action` out of the
  `charts_panel` sequence. No other byte of that file changes.
- **FR-002**: Tests MUST live in `tests/sanity/marsal_dashboard/` with a
  `bind_dashboard(MarsalPage)` fixture, one thin test, and a local
  comparison helper. Locators MUST stay on `pages/marsal/page.py`.
- **FR-003**: The test MUST call the existing open method, apply the
  date range and filters, wait for spinners, call one reader that
  returns a dict in the shape of `dashboard`, and assert that dict
  against the golden block. Steps MUST be wrapped in `validation_step`.
  The docstring MUST have Objective, Preconditions, Test Steps, and
  Expected Result.
- **FR-004**: The page MUST apply `date_range` by its `label`,
  `start_date` then `end_date`, then each `filters` item in order.
  `label` is the control name. `selected_value` is the value. `null` is
  skipped. A string is one selection. Later selections MUST NOT clear
  earlier ones. The reset button MUST NOT be clicked.
- **FR-005**: After navigation and after every date or filter selection,
  the page MUST wait until no spinner is visible. The suite MUST NOT use
  `sleep`, `wait_for_timeout`, or `networkidle`.
- **FR-006**: The reader MUST dispatch from the node shape: `KPI` for a
  `metric_card` with `value`; identity-row matching for `items`,
  `breakdown`, and `metrics`; `VisualTable.read_rows` for `data` with
  `table_columns`; `Chart.read` then `VisualTable.read_rows` for `data`
  without `table_columns`; presence only for `chart_type` without
  `value`, `items`, or `data`.
- **FR-007**: `has_info_icon: true` MUST verify a visible info control
  inside the card located by `title`, without a hardcoded glyph.
  `brand.name` and `brand.subtitle` MUST be visible text.
  `reset_filters_button`, `navigation_buttons`, and `bottom_action`
  MUST be visible controls matched by `label` and MUST NOT be clicked.
- **FR-008**: Comparison MUST accept integers and floats with thousand
  separators, spaces, or `%`; treat `X` as any non-empty value other
  than `NaN` or `Error`; skip `null`; compare booleans as booleans; and
  treat `"` and `״` as equal. Mismatches MUST report
  `<yaml path>: ui=... golden=...`. A missing anchor MUST report
  `העוגן לא נמצא ולכן הבלוק לא נבדק`.
- **FR-009**: Page and test source MUST NOT embed the golden numbers,
  the `X` placeholder, `null` leaves, or Hebrew strings copied from the
  file. Those strings are arguments loaded from the YAML.
- **FR-010**: `core/portal` MUST NOT be edited. `core/components` MUST
  NOT be edited except extending `VisualTable`'s menu-label tuple when
  this screen's menu label is not already one of the two strings it
  accepts. No treemap or line reader is added. No other dashboard, its
  golden file, or its tests are edited. The git checkout is not switched.
- **FR-011**: `docs/COVERAGE_CATALOG.md` MUST gain a Marsal sanity table
  with the existing sanity columns. Existing rows stay.
- **FR-012**: `tests/ui/marsal_dashboard/` MUST stay unchanged, including
  `verify_freshness()`.
- **FR-013**: Directory spellings MUST stay `data/marsel`,
  `pages/marsal`, and `tests/sanity/marsal_dashboard`.

### Key Entities

- **Dashboard block**: The `dashboard` mapping. Children are
  `right_sidebar`, `top_kpis`, `requests_status_panel`, `charts_panel`,
  and `bottom_action`. `title` and `direction` are metadata.
- **Filter item**: `id`, `label`, `selected_value` under
  `right_sidebar.filters`. `label` locates the control.
  `selected_value` is applied and read back.
- **Date range**: `label`, `start_date`, `end_date` under
  `right_sidebar.date_range`. Applied before any read.
- **Measure row**: A mapping whose identity is every key other than
  `value`, `total`, or `percentage`.
- **Visual**: A mapping with `chart_type` and optionally `data`,
  `table_columns`, `items`, or `value`.
- **Presence control**: `reset_filters_button`, each
  `navigation_buttons` item, and `bottom_action`. Checked by `label`,
  not clicked.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic. It MUST NOT
  contain vehicles, district, fleet KPI/chart titles, or other report-specific labels.
  Generic last-refresh chrome (`הדשבורד עודכן לאחרונה ב:`) MAY live in Layer 0
  and MUST be located by regex or text inside the report iframe, never by
  dashboard-specific CSS or visual ids.
- **AC-002**: Domain page objects MUST inherit or compose `ReportShell` rather
  than re-implement login, catalog search, iframe wait, visual-load timeout,
  or last-refresh verification.
- **AC-003**: Report-ready state MUST be supplied by the domain page (locator,
  predicate, or override), never hardcoded in `ReportShell`.
- **AC-004**: Public test-facing page-object APIs MUST keep their contracts
  unless tests are updated in the same change. `MarsalPage.navigate` and
  `verify_freshness` stay. New methods are additive.
- **AC-005**: Layer 2 (`core/components/`) MUST remain report-agnostic when
  present. Domain pages compose `Slicer`, `KPI`, `Chart`, and `VisualTable`
  and pass strings from the YAML. `core/` MUST NOT load `data/marsel/`.
- **AC-006**: The report page stays `pages/marsal/page.py`. This slice adds
  no `db/clients/` module.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `yaml.safe_load` of `data/marsel/db_sanity.yaml` succeeds, and
  `bottom_action` is a sibling of `charts_panel`.
- **SC-002**: `pytest tests/sanity/marsal_dashboard/ -m sanity -v` passes.
- **SC-003**: The smoke module `tests/ui/marsal_dashboard/test_dashboard_smoke.py`
  is byte-for-byte unchanged.
- **SC-004**: A value mismatch names the YAML path and both sides. A missing
  anchor uses the Hebrew sentence and does not rewrite the golden file.
- **SC-005**: Fleet smoke (`tests/ui/fleet_dashboard/`) is a gate only if
  `core/components/visual_table.py` is edited. With no Layer 0 or Layer 2
  edit, that suite is not part of this slice's gate.

## Assumptions

- The Marsal report is already opened by `bind_dashboard(MarsalPage)`, which
  calls `ReportShell.navigate`. The sanity test calls that same `navigate`
  and does not add a second catalog search term.
- Sidebar filters are dropdown slicers whose accessible name is the YAML
  `label`. The date range is two inputs inside the control named by
  `date_range.label`, filled start then end. Neither control's Hebrew name
  is hardcoded.
- `Chart.read` can return category rows for a bar visual. A treemap or a
  line visual may not. The fallback is `VisualTable.read_rows`, not a new
  reader in `core/`.
- The info control is a visible button or image inside the card with an
  accessible name, not a specific glyph.
- Golden `selected_value` strings, including the all-items label, are
  applied as written. The current file has no `null` filter values and no
  `X` leaves. The comparer still implements both rules.
- No destination screen is defined for the reset control, the navigation
  buttons, or `bottom_action`, so none of them is clicked.

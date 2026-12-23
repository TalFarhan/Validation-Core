# Feature Specification: YAML Sanity Suite

**Feature Branch**: `test/rescue-dashborad` (spec directory `072-yaml-sanity-suite`; planning does not switch the checkout)

**Created**: 2026-12-14

**Status**: Draft

**Input**: User description: an automated, generic sanity suite that checks dashboard data, structure, and logic against a YAML reference file. The first file is `data/rescue/db_sanity.yaml`. The suite must stay extensible to more screens, tabs, charts, and tables, and implementation waits for approval of this plan.

## Clarifications

### Session 2026-12-14

- Q: Which feature directory? → A: `specs/072-yaml-sanity-suite`.
  `.specify/feature.json` moves here. `specs/065-portal-shell-sanity`
  stays the portal-shell crawl and is not edited. Planning does not
  switch the git checkout off `test/rescue-dashborad`.
- Q: Which file is `sanity.yaml`? → A: The existing Layer 3 file
  `data/rescue/db_sanity.yaml`. The suite does not rename it.
- Q: Which dashboards does this slice wire up? → A: Rescue Capabilities
  only. Authorities, Marsal, Hasbara, credit, fleet, and hosen keep
  their current sanity modules.
- Q: What do `null` and `"X"` mean? → A: `null` and a missing leaf are
  unverified and are skipped. `"X"` checks that a value is present.
  The literal character X is not required on screen. `0` and `""` are
  real expected values.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The YAML file is valid before the browser opens (Priority: P1)

A validation author runs the schema check against
`data/rescue/db_sanity.yaml`. The file parses. Each screen, filter,
tab, card, chart, table, and view has a legal shape. Placeholder
leaves are classified. A bad shape fails with the YAML path and the
rule. The browser does not start.

**Why this priority**: Data comparison against a broken file produces
misleading UI failures. Structure checks have to stand alone.

**Independent Test**: `pytest tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** the rescue golden file,
   **When** the schema check runs,
   **Then** `dashboard` is a mapping of screens, each screen has a
   non-empty `title`, and filter values are strings, numbers, or
   `null`.
2. **Given** a leaf that is `null` or `"X"`,
   **When** the schema check runs,
   **Then** the leaf is accepted and recorded as unverified or
   presence-only. It is not reported as a bug.
3. **Given** a tab with `has_table: false`,
   **When** the schema check runs,
   **Then** that tab has no `table` block.
4. **Given** a filter or tab that the browser test will operate,
   **When** its `label` is missing,
   **Then** the schema check fails with that YAML path.

---

### User Story 2 - One screen matches the golden file (Priority: P1)

A validation author opens Rescue Capabilities, applies the non-null
filters from the screen block, and compares summary cards, each tab,
charts, the table, its drilldown and total views, and the event
breakdown to the golden file. Regions, years, and field values come
from the YAML. A failure names the YAML path, the expected value, the
actual value, and the screen, tab, and filter context.

**Why this priority**: This is the check the golden file exists to
support. The rescue page today only proves the report opened.

**Independent Test**: `pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** a filter value that is a string or number,
   **When** the screen check runs,
   **Then** that slicer is set to the golden value and the selected
   value matches it.
2. **Given** a filter value that is `null`,
   **When** the screen check runs,
   **Then** that slicer is left untouched.
3. **Given** a comparable leaf,
   **When** the UI value differs,
   **Then** the failure text contains the YAML path, `expected`,
   `actual`, and the screen, tab, and applied filters.
4. **Given** the מחלץ table row and its drilldown and total views,
   **When** they are checked,
   **Then** shared fields are compared from the source row, the
   drilldown path is the joined source fields, and a view field that
   repeats a different expectation (such as `unit_size: "X"`) uses
   that override.

---

### User Story 3 - A subset runs without the rest of the file (Priority: P2)

A validation author runs one screen, one tab, one component, or one
tag. The other blocks are not opened. The schema check can still run
on the whole file.

**Why this priority**: Full-dashboard runs are slow. A single broken
tab should be re-runnable on its own.

**Independent Test**: `pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k mihaletz_02 -v`

**Acceptance Scenarios**:

1. **Given** the screen tests are parametrized by screen, tab, and
   component ids taken from the YAML,
   **When** pytest is filtered with `-k`,
   **Then** only the matching blocks run.
2. **Given** a block with `tags`,
   **When** the run is started with `--sanity-tag` equal to one of
   those tags,
   **Then** only tagged blocks run. A run without the option runs
   every block.

---

### Edge Cases

- `score:` with no value is YAML `null`. The schema accepts it. The
  comparison skips it. The suite does not invent a score.
- `"X"` with a blank UI value, or a UI value of `nan` or `error`,
  fails the presence check. Any other non-empty text passes, including
  a value other than the character X.
- `0` is an expected zero. It is not treated as missing.
- `""` is an expected empty string. It is not treated as `null`.
- A tab with `has_table: false` fails if the reader returns table rows.
- A chart whose compared leaves are all `null` is skipped.
- Extra UI table rows that are not in the golden list are ignored.
  A golden row that is absent fails.
- Legend text and representation-table text are compared as separate
  leaves. `אימון חטיבה/גדוד` and `אימון רענון חטיבה/גדוד` are not
  folded into each other.
- `representation_table` percentage `1` is the number 1.
  `graph` percentage `100.0` is the number 100. They are not converted
  into each other.
- Hebrew gershayim, geresh, bidi marks, and repeated whitespace do not
  by themselves fail a string that otherwise matches.
- The golden file is empty or `dashboard` is not a mapping: the schema
  check fails before a browser test starts.
- A visible slicer caption is missing from YAML: the schema check
  fails. The engine does not contain a fallback caption.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Schema validation and UI comparison are separate
  entry points. The schema entry point does not open a browser.
- **FR-002**: The loader reads `data/rescue/db_sanity.yaml` as UTF-8
  and returns the `dashboard` mapping. The rescue page does not parse
  the file. The test loads it and passes each block in.
- **FR-003**: `null` and a missing leaf skip comparison. `"X"` is a
  presence check. `0` and `""` are compared. No other placeholder
  token is accepted by the schema.
- **FR-004**: Assertions iterate the YAML. They do not embed a
  district, sub-district, authority, unit, year, or expected measure.
- **FR-005**: A secondary view declares its source row and any
  overrides. The drilldown path is built from the source fields listed
  in the view. The comparison of those fields lives in one walker.
- **FR-006**: Every data failure reports the YAML path, the expected
  value, the actual value, and the screen, tab, and applied-filter
  context.
- **FR-007**: The rescue browser test can run the whole file or one
  screen, tab, component, or tag.
- **FR-008**: `RescueCapabilitiesPage` keeps the current ready locator
  and search term. New behavior is apply-filters, read-screen, and
  idle-wait. Login, catalog search, and iframe wait stay on
  `ReportShell`.
- **FR-009**: Filter and tab clicks use the `label` stored in the
  YAML. The generic engine does not contain rescue captions.
- **FR-010**: Each user-visible phase is a `validation_step`. Browser
  tests and the schema test use the `sanity` marker and the
  Objective / Preconditions / Test Steps / Expected Result docstring.
- **FR-011**: Existing sanity packages, `core/portal`,
  `core/components`, root `conftest.py`, and
  `specs/065-portal-shell-sanity/` stay unchanged.
- **FR-012**: New Python comments are English.

### Key Entities

- **Sanity document**: The `dashboard` mapping in
  `data/rescue/db_sanity.yaml`.
- **Screen**: One top-level block. Fields: `title`, optional
  `view_code`, `filters`, `summary_cards`, `tabs`, `event_breakdown`.
- **Filter**: An id, a visible `label`, and a `value`. `null` means
  the slicer is not changed.
- **Tab**: A key, a visible `label`, `has_table`, measures, an
  optional chart, and an optional table.
- **Table source**: The golden rows. View blocks project those rows.
- **Placeholder**: `null` (skip) or `"X"` (presence only).

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: `core/portal` and `core/components` are not edited.
  Rescue titles, filter captions, and expected numbers stay in
  `data/rescue/db_sanity.yaml` and `pages/rescue_capabilities/`.
- **AC-002**: `RescueCapabilitiesPage` inherits `ReportShell`. It does
  not re-implement login, catalog search, iframe wait, visual-load
  timeout, or last-refresh verification.
- **AC-003**: The ready locator stays the report title inside the
  iframe. This slice does not change `navigate`.
- **AC-004**: The generic loader, schema, normalizer, and comparer live
  under `tests/helpers/sanity_yaml/`. They do not import a report page
  and do not contain rescue strings.
- **AC-005**: The golden file is Layer 3 data. `core/` does not load
  it. Root `conftest.py` does not import `RescueCapabilitiesPage`.
- **AC-006**: The page stays in `pages/rescue_capabilities/`. No SQL
  client is added.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -m sanity -v`
  passes without opening a browser.
- **SC-002**: `pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -v`
  passes when the report shows the non-null golden leaves. A mismatch
  names the YAML path, expected, actual, and context.
- **SC-003**: `-k` limits the browser run to one screen, tab, or
  component id from the file. `--sanity-tag` limits it to blocks that
  carry that tag.
- **SC-004**: `tests/ui/rescue_capabilities_dashboard/` still passes
  its freshness smoke. Fleet smoke is unchanged because `core/` and
  `pages/fleet_dashboard/` are not edited.
- **SC-005**: A `null` score does not fail the run. An `"X"` leaf fails
  only when the UI value is empty, `nan`, or `error`.

## Assumptions

- The operator can open Rescue Capabilities with the same session the
  other sanity suites use (`LOGIN_URL`, `AUTH_FILE`, `MANUAL_LOGIN`,
  `HEADLESS`).
- The first consumer is the rescue file that is already in the repo.
  Later dashboards call the same helper and supply their own page
  reader. This slice does not move them.
- Summary cards and `event_breakdown` belong to the screen after
  filters are applied. Tab blocks are read after that tab's `label`
  is clicked.
- Visible slicer and tab captions are copied from the live report into
  YAML `label` fields during implementation. They are not invented in
  the engine.
- UI-versus-YAML is the contract for this slice. No warehouse query is
  added.
- `docs/COVERAGE_CATALOG.md` stays the fleet measure map. This slice
  adds no measure, slicer, or query there.

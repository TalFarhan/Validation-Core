# Feature Specification: Mass Events Dashboard YAML Sanity

**Feature Branch**: `main` (spec directory `082-mass-events-yaml-sanity`; git checkout stays put)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Parse `data/mass_events/dashboard_mass_events.yaml`, then derive and execute functional, data-integrity, and UI tests for תמ\"צ אירועים המוניים. Derive every entity from the YAML hierarchy. Snapshot mode: exact match to the YAML where a leaf is present. Never fabricate hidden rows or expected values. Classify findings as App/UI Bug, Source Data Anomaly, or Display/UX Limitation. Keep the existing freshness smoke test."

## Clarifications

### Session 2026-12-23

- Q: Which feature directory and git checkout? → A: New directory
  `specs/082-mass-events-yaml-sanity`. `.specify/feature.json` is
  repointed here. Checkout stays `main`. Spec 081 is the Marsal row-pair
  slice and is not edited.
- Q: What is the source of truth? → A:
  `data/mass_events/dashboard_mass_events.yaml` under `dashboard`. The
  file already loads. Implementation does not rewrite golden leaves.
  There is no SQL client for this report.
- Q: Snapshot or Dynamic? → A: Snapshot for every present leaf. Derived
  rules (category sums, filter membership, chronology, nulls) run on the
  UI reading. Checks that need rows or slicer values the YAML does not
  list are `Blocked`, not invented.
- Q: Where do the tests live? → A:
  `tests/sanity/mass_events_dashboard/`. Fixture
  `bind_dashboard(MassEventsPage)`. Marker `sanity`. Gate
  `pytest tests/sanity/mass_events_dashboard/ -m sanity -v`.
- Q: What already exists? → A: `MassEventsPage` subclasses `ReportShell`,
  searches `תמ"צ אירועים המוניים`, and bypasses ArcGIS secondary auth.
  The page file currently fails to import because `self.url` is not
  indented. The smoke suite stays `verify_freshness()`.
- Q: How are the two screens opened? → A: Each screen is opened by its
  YAML `title`. Filters and `date` are applied from that screen block.
  `map_legend` and `notice` are dashboard-level.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Golden file loads and the page can open (Priority: P1)

A validation author loads `data/mass_events/dashboard_mass_events.yaml`.
PyYAML returns `dashboard` with both screens, the notice, and the map
legend. `MassEventsPage` imports and can open the report through the
existing portal shell and ArcGIS bypass.

**Why this priority**: The page module does not import today. No reader
can run until the page loads and the golden file is accepted.

**Independent Test**: `yaml.safe_load` returns `dashboard`. Importing
`pages.mass_events.page` succeeds. The smoke fixture can still construct
`MassEventsPage`.

**Acceptance Scenarios**:

1. **Given** the golden file, **When** it is loaded, **Then** `dashboard`
   contains `title`, `notice`, `screen_1_nature_center_activities`,
   `screen_2_mass_events`, and `map_legend`.
2. **Given** `pages/mass_events/page.py`, **When** Python imports it,
   **Then** `MassEventsPage` is defined and `self.url` is set inside
   `__init__`.
3. **Given** a later UI mismatch, **When** the test fails, **Then** the
   golden file is not rewritten.

---

### User Story 2 - Screen 1 matches the nature-center snapshot (Priority: P1)

A validation author opens the report, opens `פעילויות מוקד טבע`, applies
that screen's date and filters, and compares the painted screen to
`dashboard.screen_1_nature_center_activities`.

**Why this priority**: Screen 1 is the landing snapshot: 90 planned
activities, one non-empty status category, and seven visible rows.

**Independent Test**: `pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** the Mass Events fixture has opened the report, **When**
   Screen 1 runs, **Then** it opens the screen by YAML `title`, applies
   `date` then `filters` in YAML key order, waits until idle, reads one
   dict in the YAML shape, and compares it.
2. **Given** `guidance_area` is a list, **When** filters are applied,
   **Then** each list item is one selection, in order. A later selection
   does not clear an earlier one.
3. **Given** `summary.total_planned_activities` and each
   `activities_status.*.count`, **When** they are compared, **Then** the
   painted numbers match the YAML. The four category counts sum to the
   total.
4. **Given** `full_activity.visible_rows_count` is `7` and `count` is
   `90`, **When** the table is read, **Then** the seven golden rows match
   on identity fields. The other 83 rows are not invented. A visible-row
   count other than 7 fails.
5. **Given** a golden string that ends with `...`, **When** it is
   compared, **Then** the painted cell starts with the same prefix. The
   hidden suffix is not guessed.
6. **Given** `partial_activity`, `limited_activity`, and
   `essential_activity` have `count: 0` and `activities: []`, **When**
   they are compared, **Then** the painted counts are 0 and those tables
   have no golden rows to require.

---

### User Story 3 - Screen 2 matches the mass-events snapshot (Priority: P1)

A validation author opens `אירועים המוניים`, applies that screen's date
and filters, and compares the painted screen to
`dashboard.screen_2_mass_events`.

**Why this priority**: Screen 2 is an independent surface with its own
KPIs, status groups, and one event row.

**Independent Test**: `pytest tests/sanity/mass_events_dashboard/test_screen2_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** Screen 2, **When** the sanity test runs, **Then** it opens
   the screen by YAML `title`, applies `date` then `filters`, waits,
   reads, and compares.
2. **Given** `summary.planned_events`, `upcoming_events`, and
   `cancelled_events`, **When** they are compared, **Then** they match
   the YAML. Each status group's three counts match. The four groups'
   planned counts sum to `summary.planned_events`.
3. **Given** the one golden event, **When** the full-activity table is
   read, **Then** every non-null field matches. `excepted`, `notes`, and
   `open_area_or_structure` are `null` and are not compared.
4. **Given** `start_time` `23/12/26, 21:30` and `end_time`
   `23/12/26, 21:00`, **When** the row is compared, **Then** both painted
   values match the YAML. A separate chronology check records
   `start > end` as a finding. The YAML is not edited to "fix" the times.
5. **Given** empty status groups, **When** they are compared, **Then**
   planned, upcoming, and cancelled are 0 and `events` is empty.

---

### User Story 4 - Notice, titles, and map legend are visible (Priority: P2)

A validation author confirms the dashboard notice, both screen titles,
and the map legend entries from `dashboard.notice`, the screen titles,
and `dashboard.map_legend`.

**Why this priority**: These are structure checks. They do not replace
the KPI and table snapshots.

**Independent Test**: The Screen 1 and Screen 2 sanity tests, plus a
legend/notice read on the open report.

**Acceptance Scenarios**:

1. **Given** `dashboard.notice`, **When** the report is open, **Then**
   that notice text is visible.
2. **Given** `map_legend.mass_events`, **When** the legend is read,
   **Then** `מתקיים` is present with marker `נקודה ירוקה`.
3. **Given** `map_legend.nature_center_reports.marker`, **When** the
   legend is read, **Then** `נקודה שחורה` is present.
4. **Given** `map_legend.current_defense_policy`, **When** the legend is
   read, **Then** every listed policy label is present.
5. **Given** a map marker that cannot be queried as a layer, **When**
   the legend text is visible, **Then** the marker check is `Blocked`
   rather than a fabricated pass.

---

### User Story 5 - Smoke stays a freshness check (Priority: P1)

A validation author can still run the Mass Events freshness smoke, and
this slice does not change that test body.

**Why this priority**: The smoke suite is the Layer 0 contract for this
report.

**Independent Test**: `tests/ui/mass_events_dashboard/test_dashboard_smoke.py`
still calls `dashboard.verify_freshness()` only.

**Acceptance Scenarios**:

1. **Given** the smoke module, **When** this slice is done, **Then** its
   body is still `dashboard.verify_freshness()` and its fixture is still
   `dashboard`.
2. **Given** `core/`, **When** this slice is done, **Then** no Mass
   Events label has been added there.

### Edge Cases

- `null` leaves are skipped. They are not treated as the string `"null"`.
- A truncated golden string (`...`) matches a painted prefix. The full
  source value is a coverage gap unless a tooltip or detail view is
  readable.
- Screen 1 lists 7 of 90 activities. Hidden rows are a coverage gap.
- `participants_min` / `participants_max` are range bounds. Every golden
  row's `participants` must sit inside that range.
- Filter values such as `כלל המחוזות` are selections, not skip tokens.
- The YAML dashboard title uses `ץ` (`U+05E5`). The existing catalog
  search term uses `צ` (`U+05E6`). Catalog open keeps the existing
  search term. The painted heading is compared to the YAML title.
- Rapid tab switching, reversed numeric ranges, and slicer values that
  are not in the YAML are designed as checks and marked `Blocked` until
  a live run can observe them. They are not executed against invented
  inputs in Snapshot mode.
- An empty UI read, `NaN`, `undefined`, or a different real number fails.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `MassEventsPage` MUST import. `__init__` MUST set `self.url`.
  `DASHBOARD_SEARCH_TERM` stays `תמ"צ אירועים המוניים`. `_bypass_secondary_auth`
  stays the shared ArcGIS helper. `navigate` and `verify_freshness` keep
  their contracts.
- **FR-002**: The page MUST open a screen by the YAML `title` passed in.
  Hebrew titles MUST NOT be copied into the test body.
- **FR-003**: The page MUST apply `date` first when present, then each
  `filters` value in YAML key order. A list MUST be applied one item at a
  time. After every selection, and once more before the read, it MUST
  wait until idle. Idle means a visible spinner is gone and the screen
  title is visible. No `sleep`, `wait_for_timeout`, or `networkidle`.
- **FR-004**: The page MUST read one dict per screen in the YAML shape
  for the keys that are compared. The page MUST NOT load the YAML file.
- **FR-005**: The comparer MUST live next to the sanity tests. It MUST
  NOT be added under `tests/helpers/`. Integers match grouped digits.
  Strings match after bidi marks are stripped and quotes are folded.
  A golden `...` suffix matches a painted prefix. `null` is skipped.
- **FR-006**: Screen 1 MUST compare `date`, `filters`, `summary`,
  `activities_status` labels, descriptions, counts, `visible_rows_count`,
  and every listed activity field.
- **FR-007**: Screen 2 MUST compare `date`, `filters`, `summary`,
  `events_status` labels, descriptions, the three counts, and every
  non-null event field.
- **FR-008**: Derived rules MUST run on the UI reading: category counts
  sum to the screen total; listed rows belong to the applied
  `guidance_area`; listed `participants` sit inside the YAML range;
  listed `defense_policy` matches the category; Screen 2 `start_time`
  and `end_time` are checked for chronology and the result is classified.
- **FR-009**: `dashboard.notice` and `dashboard.map_legend` MUST be
  checked for visible text. Unqueryable map markers are `Blocked`.
- **FR-010**: Findings from a live run MUST be classified as App/UI Bug,
  Source Data Anomaly, or Display/UX Limitation. The suite MUST NOT
  invent hidden rows, tooltip text, or alternate filter results.
- **FR-011**: `docs/COVERAGE_CATALOG.md` MUST gain one Mass Events
  section. Existing rows stay.
- **FR-012**: `core/`, other dashboards, `tests/ui/mass_events_dashboard/`,
  and `specs/081-marsal-row-pair-read/` MUST stay unchanged.

### Key Entities

- **Dashboard**: title, notice, two screens, map legend.
- **Screen**: title, date, filters, summary KPIs, status categories.
- **Activity row**: institution, activity, date, participants, alerts,
  geography, location, defense policy.
- **Event row**: name, status, participants, start, end, duration,
  alerts, overnight flag, nullable fields, geography, location, policy.
- **Map legend**: mass-event marker, nature-center marker, defense-policy
  labels.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic.
- **AC-002**: `MassEventsPage` MUST keep inheriting `ReportShell`.
- **AC-003**: Report-ready state stays on the domain page.
- **AC-004**: Public test-facing page-object APIs keep their contracts.
- **AC-005**: Layer 2 stays report-agnostic. The page may compose
  `Slicer`, `KPI`, and `VisualTable` with strings taken from the YAML
  block or discovered accessible names stored on the domain page.
- **AC-006**: The report page stays in `pages/mass_events/`. No SQL
  client is added.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `yaml.safe_load` of the golden file returns both screens.
- **SC-002**: `from pages.mass_events.page import MassEventsPage` succeeds.
- **SC-003**: `pytest tests/sanity/mass_events_dashboard/ -m sanity -v`
  opens the report, applies each screen's YAML date and filters, and
  compares the reading to that screen.
- **SC-004**: A mismatch prints `<yaml path>: ui=... golden=...`. A
  missing visible anchor prints the Hebrew missing-anchor sentence
  already used by the other YAML sanity suites.
- **SC-005**: Hidden Screen 1 rows, unqueryable map layers, and truncated
  suffixes are listed as coverage gaps. They are not reported as passes.
- **SC-006**: The freshness smoke test is unchanged.

## Assumptions

- Portal credentials and the ArcGIS secondary-auth helper already used
  by the Mass Events smoke suite remain available.
- Snapshot date in the YAML is `23.12.2026 ומעלה`. A later live date
  that no longer matches the snapshot is a golden mismatch, not a reason
  to rewrite the file during this slice.
- Filter accessible names are not in the YAML. The domain page resolves
  each YAML key to the live control. That map stays on
  `pages/mass_events/page.py`.
- Warehouse comparison is out of scope. The golden YAML is the contract.
- `/speckit-plan` produces the design. Live execution happens after
  `/speckit-tasks` and `/speckit-implement`.

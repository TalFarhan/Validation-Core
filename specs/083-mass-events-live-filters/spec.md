# Feature Specification: Mass Events Live Filter Sanity

**Feature Branch**: `test/mass-events` (spec directory `083-mass-events-live-filters`; git checkout stays put)

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Fix the date-selection failure in the sanity test filters, and remove hardcoded numeric comparisons from the YAML and tests that depend on live data (these are YAML/UI-only tests with no DB)."

## Clarifications

### Session 2026-12-27

- Q: Which feature directory? → A: New directory
  `specs/083-mass-events-live-filters`. Spec 082 is the snapshot suite
  and already has a plan. This request replaces snapshot numbers with
  live consistency checks. `.specify/feature.json` is repointed here.
  Spec 082 is not edited. Planning does not switch the git checkout.
- Q: What is the source of truth? → A: The live painted UI, constrained
  by static YAML configuration. There is no SQL client. Live counts are
  not stored as expected values.
- Q: Which date does the default run use? → A: The dashboard's current
  start date (`today` and onward). A specific calendar day is selected
  only when a check explicitly needs that day.
- Q: Which YAML leaves stay? → A: Titles, labels, descriptions, column
  names, filter parameters, and validation rules. Live counts, visible
  row counts, and snapshot activity/event rows leave the compared
  contract.
- Q: Which known gaps stay open? → A: Dashboard title `תמ"ץ`/`תמ"צ`,
  `activities[1]` `אלי"ן`/`איל"ן`, missing space in
  `"פעילות מלאה /שגרה"`, reversed start/end times, map legend colors,
  and the smoke test.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Date control matches the calendar (Priority: P1)

A validation author opens each Mass Events screen. The date control
opens a calendar whose day cells use the full Hebrew label, for example
`יום רביעי, 23 בדצמבר 2026`. The default run keeps the dashboard's
current start date. When a check names a specific day, the page maps
that day onto the calendar cell, moves the month if needed, and
confirms the calendar closed and the displayed value updated.

**Why this priority**: The current apply path searches for the exact
string `23.12.2026 ומעלה`. That string is not a calendar cell. Date
selection fails before filters or assertions run.

**Independent Test**: `pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py -m sanity -v`
opens Screen 1, leaves or confirms the current start date, and reads
the displayed date back.

**Acceptance Scenarios**:

1. **Given** the dashboard opened with today's default start date,
   **When** the default sanity path runs, **Then** the page does not
   force `23.12.2026 ומעלה`, the displayed date stays the current
   start date, and that painted value is recorded.
2. **Given** a check that names a specific day, **When** the page
   selects that day, **Then** it clicks the calendar cell whose label
   matches that day, including month navigation when the cell is not
   in the open month, then the calendar closes and the displayed value
   updates to that start date.
3. **Given** date selection finished, **When** filters continue,
   **Then** the screen is idle before the next control is used.

---

### User Story 2 - Eilat filter is applied and changes the live counts (Priority: P1)

A validation author opens each screen, records the count across all
instruction areas, applies `אילת`, waits for the data to refresh, and
confirms the region filter is painted and the filtered count is valid.

**Why this priority**: The YAML already lists `guidance_area: אילת`.
The suite must prove that selection landed and that the screen
refreshed before any count assertion.

**Independent Test**: Each screen sanity test records unfiltered and
filtered counts and asserts the Eilat control value.

**Acceptance Scenarios**:

1. **Given** Screen 1 or Screen 2 is open on the current start date,
   **When** the unfiltered reading is taken, **Then** the count is a
   non-negative number across all instruction areas.
2. **Given** that unfiltered count, **When** `אילת` is applied,
   **Then** the painted `guidance_area` contains `אילת`, the screen
   waits until idle, and the filtered count is read only after that
   wait.
3. **Given** both counts, **When** they are compared, **Then**
   `filtered >= 0` and `filtered <= unfiltered`. When the unfiltered
   screen has data and at least one visible unfiltered row is outside
   Eilat, `filtered > 0` and `filtered < unfiltered`. When every
   unfiltered row already belongs to Eilat, equality is accepted.

---

### User Story 3 - YAML keeps static configuration only (Priority: P1)

A validation author loads `data/mass_events/dashboard_mass_events.yaml`.
The file still names titles, labels, descriptions, filters, and
validation bounds. It no longer stores live counts such as `90`, `7`,
or `1` as expected values.

**Why this priority**: Live daily data already moved past the
2026-12-23 snapshot (`90` / `7` / one Eilat event). Exact numeric
matches fail even when the screen is internally consistent.

**Independent Test**: `yaml.safe_load` returns both screens. Required
keys used by the page and helper are still present. Compared numeric
leaves are absent or `null`.

**Acceptance Scenarios**:

1. **Given** the YAML, **When** it is loaded, **Then** `dashboard`
   still contains `title`, `notice`, both screens, and `map_legend`.
2. **Given** Screen 1, **When** summary and status are read, **Then**
   `summary.total_planned_activities`, `full_activity.count`, and
   `full_activity.visible_rows_count` are not compared to hardcoded
   live numbers. The keys the reader uses stay present so a missing
   key does not raise `KeyError`.
3. **Given** Screen 2, **When** summary and status are read, **Then**
   planned, upcoming, and cancelled counts are not compared to
   hardcoded live numbers such as exactly one Eilat event.
4. **Given** titles, labels, descriptions, filter parameters, and
   participant bounds, **When** they are compared, **Then** those
   static leaves still match the painted controls and cards.

---

### User Story 4 - Live readings stay internally consistent (Priority: P1)

A validation author reads each filtered screen and checks that the
painted numbers agree with each other, that visible rows belong to
Eilat and the selected date, and that an earlier start date does not
return fewer items than a later start date.

**Why this priority**: After live numbers leave the YAML, the suite
still needs a pass/fail rule that does not invent a warehouse value.

**Independent Test**: The Screen 1 and Screen 2 sanity tests after the
Eilat filter.

**Acceptance Scenarios**:

1. **Given** Screen 1 after Eilat, **When** cards are read, **Then**
   every summary and category count is a non-negative number, and the
   four category counts sum to `summary.total_planned_activities`.
   `full_activity.count` agrees with that total when the other
   categories are zero, or with its own card otherwise.
2. **Given** Screen 1 activities exist after Eilat, **When** the table
   is read, **Then** `visible_rows_count > 0`, the visible count does
   not exceed the filtered total, and every visible row has
   `guidance_area` `אילת` and an activity date on or after the selected
   start date.
3. **Given** Screen 2 after Eilat, **When** cards are read, **Then**
   planned, upcoming, and cancelled counts are non-negative, each
   status-group triple sums to the matching summary field, and the
   suite does not require exactly one Eilat event.
4. **Given** Screen 2 events are painted, **When** rows are read,
   **Then** every visible event has `guidance_area` `אילת`.
5. **Given** the calendar can select a specific earlier day, **When**
   the same screen is read at that earlier start date and again at the
   later current start date, **Then** the earlier-range count is
   greater than or equal to the later-range count.

---

### User Story 5 - Out-of-scope gaps and smoke stay untouched (Priority: P2)

A validation author can still see the known UI/YAML gaps, and this
slice does not repair them or change the freshness smoke test.

**Why this priority**: Those gaps are already classified. Mixing them
into this filter and live-count repair would hide whether date and
Eilat selection actually work.

**Independent Test**: Diff the smoke module and confirm the listed
strings were not rewritten.

**Acceptance Scenarios**:

1. **Given** the smoke module, **When** this slice is done, **Then**
   its body is still `dashboard.verify_freshness()`.
2. **Given** the known gaps, **When** this slice is done, **Then** the
   title letter, `אלי"ן`/`איל"ן` spelling, Screen 2 label space,
   reversed times, legend colors, and smoke test remain as they are.

### Edge Cases

- A missing YAML key that the reader or test still indexes fails with
  `KeyError`. Required keys stay. Live numbers become `null` or leave
  the compared set.
- `null` is skipped by exact compare. Derived rules read the UI
  numbers, not the YAML numbers.
- If the unfiltered count is `0`, the filtered count must also be `0`.
  The `filtered > 0` rule does not apply.
- If every unfiltered row is already Eilat, `filtered == unfiltered`
  is a valid filter result.
- A calendar day in another month requires month navigation before the
  day cell is clicked.
- The default path does not open the calendar merely to re-select
  today when the control already shows today's start date.
- An empty UI number, `NaN`, or `undefined` fails.
- Hidden table rows beyond the visible window stay a coverage gap.
  They are not invented.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Date selection MUST use the calendar widget. The page
  MUST map a target day to the calendar's actual cell label, navigate
  months when needed, and verify that the calendar closed and the
  displayed value updated.
- **FR-002**: The default sanity path MUST keep the dashboard's current
  start date. It MUST NOT force `23.12.2026 ומעלה` against live daily
  data. A specific day MUST still be selectable when a check names it.
- **FR-003**: After date selection, both screen tests MUST apply
  `אילת`, confirm the painted region filter, and wait until the screen
  is idle before reading counts or rows.
- **FR-004**: The YAML MUST keep required structural keys and static
  configuration. It MUST NOT keep hardcoded live counts or visible-row
  counts as expected values.
- **FR-005**: Tests MUST capture the unfiltered count, apply Eilat, and
  assert `filtered >= 0` and `filtered <= unfiltered`, with the
  stricter `> 0` / `< unfiltered` rule when the unfiltered screen has
  non-Eilat data.
- **FR-006**: Screen 1 MUST assert internal card consistency and that
  visible rows are positive when activities exist, do not exceed the
  filtered total, and match Eilat plus the selected date.
- **FR-007**: Screen 2 MUST assert internal card consistency and MUST
  NOT require a hardcoded Eilat event count.
- **FR-008**: When a specific earlier start date can be selected, the
  earlier-range count MUST be `>=` the later-range count.
- **FR-009**: The helper MUST tolerate removed or `null` live leaves
  without `KeyError`. Static labels, filters, and bounds stay compared.
- **FR-010**: This slice MUST NOT add a DB connection, mock the live
  test, or modify dashboard UI code.
- **FR-011**: `core/`, other dashboards, the smoke test, and the listed
  out-of-scope gaps MUST stay unchanged.
- **FR-012**: After implementation, both screen sanity tests MUST be
  re-run. The run notes MUST report the displayed date, unfiltered and
  filtered counts, visible row count, passed checks, and remaining
  known gaps.

### Key Entities

- **Date control**: current start date, optional explicit calendar day,
  displayed value after close.
- **Guidance-area filter**: unfiltered all-areas count, Eilat selection,
  filtered count.
- **Screen 1 cards**: total planned activities, four category counts,
  visible row count.
- **Screen 2 cards**: planned, upcoming, and cancelled counts, per
  status group.
- **Visible row**: guidance area, activity or event date, identity
  fields already painted.
- **Static YAML**: titles, labels, descriptions, filters, bounds,
  notice, legend labels.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic.
- **AC-002**: `MassEventsPage` MUST keep inheriting `ReportShell`.
- **AC-003**: Report-ready state stays on the domain page.
- **AC-004**: Public test-facing page-object APIs keep their contracts
  unless the Mass Events sanity tests are updated in the same change.
- **AC-005**: Layer 2 stays report-agnostic. Calendar locators for this
  ArcGIS control stay on `pages/mass_events/page.py`.
- **AC-006**: The report page stays in `pages/mass_events/`. No SQL
  client is added.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Default Screen 1 and Screen 2 runs keep the current start
  date and do not search the calendar for `23.12.2026 ומעלה`.
- **SC-002**: An explicit day selection closes the calendar and updates
  the displayed start date.
- **SC-003**: Both screen tests show `אילת` on the region control after
  apply, and they read counts only after idle.
- **SC-004**: YAML load and screen reads succeed without `KeyError`
  after live numbers are removed.
- **SC-005**: Filter-effect, card-consistency, and visible-row rules
  pass or fail from the live reading. They do not compare to `90`,
  `7`, or `1`.
- **SC-006**: The smoke test and the listed out-of-scope gaps are
  unchanged.
- **SC-007**: The implement run reports the displayed date, unfiltered
  and filtered counts, visible rows, passed checks, and remaining gaps.

## Assumptions

- Portal credentials and the ArcGIS secondary-auth helper already used
  by the Mass Events suite remain available.
- The date control is an ArcGIS calendar, not a dropdown of
  `DD.MM.YYYY ומעלה` strings.
- The dashboard default start date is today and onward.
- Eilat is the region under test because both screen filter blocks
  already select it.
- Warehouse comparison stays out of scope.
- `/speckit-plan` produces the design. Live execution happens after
  `/speckit-tasks` and `/speckit-implement`.

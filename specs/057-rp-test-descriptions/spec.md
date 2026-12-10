# Feature Specification: ReportPortal Test Descriptions and Step Logs

**Feature Branch**: `054-authorities-screen2-sanity` (spec directory `057-rp-test-descriptions`; git checkout stays put)

**Created**: 2026-12-06

**Status**: Draft

**Audience**: Validation / QA engineers who read a test item in ReportPortal.

This slice extends the opt-in ReportPortal integration from
`specs/008-reportportal-integration/` and leaves launch naming from
`specs/055-reportportal-launch-enrichment/` unchanged. It is normative under
Constitution v1.3.0 Principle VI (Observability of Validation Runs). It MUST
NOT change assertions, selectors, or validation outcomes.

**Input**: User description: "Ensure that every test case displays a clear,
detailed explanation in ReportPortal's Description field and granular,
human-readable execution steps in ALL LOGS (matching the existing
`validation-steps.csv` / step-logging mechanism). Expand test docstrings under
`tests/`, starting with `tests/e2e/test_chart_drilldown.py` and `tests/sanity/`,
into Objective, Preconditions / Active Filters, Test Steps, and Expected Result.
Wrap each logical phase in a descriptive step call. Do not alter test
assertions, selectors, or core validation logic."

## Clarifications

### Session 2026-12-06

- Q: Which feature directory and git checkout? → A: New directory
  `specs/057-rp-test-descriptions`. `.specify/feature.json` is repointed here.
  Checkout stays `054-authorities-screen2-sanity`. `specs/056-screen2-yaml-coverage/`
  is not edited; that plan already belongs to a different slice.
- Q: What is a "test case"? → A: Every function under `tests/` whose name starts
  with `test_`, including methods on test classes and parametrized functions
  (one docstring per function). Helpers that are not tests are left alone.
  Inventory on 2026-12-06: 201 functions in 46 files. 129 have a one-line
  docstring, 72 have none, none are structured.
- Q: Where does ReportPortal read the Description? → A: `pytest-reportportal`
  5.6.11 copies the trimmed test docstring (`obj.__doc__`) into the item
  description. No new description API and no `pytest.ini` change.
- Q: What does ALL LOGS show today? → A: At fixture teardown, one timing INFO
  line and one `validation-steps.csv` attachment. Phase rows inside that CSV
  are not separate log lines. Page objects already call `log_ui` /
  `log_filter` / `log_kpi_read` / `log_assertion` / `log_db_query`, which only
  append CSV rows.
- Q: Nested ReportPortal steps or log lines? → A: Log lines. The official
  `reportportal_client.steps.step` creates nested items, and feature 008
  forbids test bodies from calling the RP client. A phase is one CSV row plus,
  when `--reportportal` is on, one INFO line with the same sentence.
- Q: What stays closed? → A: Assertion expressions, selectors, golden YAML,
  SQL, page objects, `core/`, launch naming, and the existing CSV column set.
  Wrapping existing statements in a step context manager is allowed.
  Reordering calls, adding waits, or editing expected values is not.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Description explains the test (Priority: P1)

A validation engineer opens a failed item in ReportPortal. The Description
field states the business rule, the required dashboard state, the high-level
steps, and the exact pass condition, so the failure can be judged without
opening the repository.

**Why this priority**: Description is the field the user named first, and the
agent already publishes the docstring. Structured text is the smallest slice
that makes every item readable.

**Independent Test**: Collect the suite and read each `test_*` docstring. Every
one contains the four section labels. With `--reportportal`, the item
Description in the UI matches that docstring.

**Acceptance Scenarios**:

1. **Given** a test function under `tests/`, **When** its docstring is read,
   **Then** it contains `Objective:`, `Preconditions / Active Filters:`,
   `Test Steps:`, and `Expected Result:`.
2. **Given** ReportPortal is enabled, **When** the item is opened, **Then**
   the Description is that trimmed docstring, including every section.
3. **Given** a parametrized test, **When** any parameter runs, **Then** the
   same function docstring is the Description for each item.
4. **Given** a helper in a test module that is not named `test_*`, **When**
   this slice is applied, **Then** that helper's docstring is unchanged.

---

### User Story 2 - ALL LOGS lists each phase (Priority: P1)

The same engineer opens ALL LOGS. Each logical phase of the test appears as
its own human-readable line, in order, and the same sentence is a row in
`validation-steps.csv`. A failure points at the phase that was in progress.

**Why this priority**: The CSV attachment already exists, but a single file
does not give a scannable log. The user asked for granular steps in ALL LOGS
that match the existing step mechanism.

**Independent Test**: Run one drilldown test and one sanity test with
`--reportportal`. ALL LOGS shows one INFO line per phase. The attached
`validation-steps.csv` uses that same sentence in `מה נבדק / סונן`. A run
without the flag still writes those rows into the Hebrew CSV and does not
open a network connection to ReportPortal.

**Acceptance Scenarios**:

1. **Given** a test with several phases (open, filter, read, compare),
   **When** the test runs, **Then** each phase is one step sentence, logged
   once, in execution order.
2. **Given** `--reportportal` is on, **When** the item's ALL LOGS is opened,
   **Then** each step sentence is its own INFO line, and the existing timing
   summary plus `validation-steps.csv` attachment are still present.
3. **Given** `--reportportal` is off, **When** the test runs, **Then** the
   step sentences are still rows in the run CSV, and the test result matches
   a run from before this slice.
4. **Given** an assertion fails inside a step, **When** the item is inspected,
   **Then** that step row is `נכשל`, the assertion message is unchanged, and
   the test is still failed.
5. **Given** the test calls `pytest.skip` inside a step, **When** the test is
   skipped, **Then** the step row is not marked `נכשל`.

---

### User Story 3 - Single-purpose tests stay honest (Priority: P2)

Unit tests and smoke tests that do one thing still get a Description and a
single step. They do not gain invented phases.

**Why this priority**: Most of the 72 missing docstrings are unit tests. They
must be readable in ReportPortal without a fake multi-step script.

**Independent Test**: A unit test whose body is one assertion has the four
docstring sections and exactly one step whose sentence is the expected result.
Its assertion line is byte-for-byte unchanged.

**Acceptance Scenarios**:

1. **Given** a test with one logical action, **When** it runs, **Then** it
   records exactly one step sentence.
2. **Given** any edited test, **When** the diff is reviewed, **Then** expected
   values, locators, and assertion expressions are unchanged.

---

### Edge Cases

- ReportPortal is disabled. Steps still append CSV rows. No RP client call is
  made. HTML, JUnit XML, screenshots, and traces are unchanged.
- The RP logging call raises. The exception is swallowed. The test result is
  the same as if logging had succeeded.
- `get_current_report()` is missing (a direct call outside the pytest
  fixture). The step context manager yields and does not raise.
- A step wraps `pytest.skip`. Skip is not a product failure. The step stays
  an in-progress row (`-`), and the skip propagates.
- A step wraps `assert` or `pytest.fail`. The step row becomes `נכשל`, then
  the original exception propagates with the same message.
- Nested steps. An inner step is an additional row and an additional INFO
  line. The outer step is not removed.
- Parametrized cases. The step sentence may include the parameter value. The
  assertion stays the same.
- Fixture phases (for example `unit_chart_ready` clearing filters and querying
  the warehouse). Those phases are stepped inside the fixture in the test
  module. The test body steps only the work it does after the fixture
  returns. Page objects are not edited to add steps.
- Existing `log_ui` / `log_assertion` / `log_db_query` rows continue to appear
  in the CSV beside the new phase rows. They are not removed and not
  re-emitted as a second ALL LOGS dump at teardown.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every `test_*` function under `tests/` MUST have a docstring
  containing the labels `Objective:`, `Preconditions / Active Filters:`,
  `Test Steps:`, and `Expected Result:`, in that order.
- **FR-002**: `Objective` MUST state the business rule or dashboard behavior
  being validated. Where a one-line docstring already exists, that sentence
  MUST remain the objective, expanded only as needed for clarity.
- **FR-003**: `Preconditions / Active Filters` MUST state the required
  dashboard, view, or slicer state. `Test Steps` MUST be the high-level
  sequence the test actually performs. `Expected Result` MUST state the
  assertion criteria (UI vs DB, UI vs golden YAML, or the unit condition),
  including skip conditions that already exist.
- **FR-004**: Section labels MUST be English. Hebrew MAY appear only as a
  quoted UI, YAML, or warehouse token that the test already uses.
- **FR-005**: The ReportPortal Description MUST be the agent's existing
  trimmed docstring. This slice MUST NOT add a parallel description field.
- **FR-006**: Each logical phase of a test MUST be wrapped in one step call
  whose sentence names that phase (for example navigate, apply filters,
  trigger drilldown, extract UI labels, query the warehouse or golden file
  and compare).
- **FR-007**: A test with a single logical action MUST record exactly one
  step. Tests MUST NOT invent phases that the code does not perform.
- **FR-008**: Each step MUST append one row to the current `TestRunReport`
  so the sentence is the CSV action (`מה נבדק / סונן`). The existing
  `log_ui`, `log_filter`, `log_kpi_read`, `log_assertion`, and `log_db_query`
  methods MUST keep their current row shapes.
- **FR-009**: When `--reportportal` is enabled, the same sentence MUST be
  emitted once as an INFO log on the current test item at step entry, so it
  appears in ALL LOGS. Test modules MUST NOT import or call
  `reportportal_client`.
- **FR-010**: The end-of-test timing INFO line and the `validation-steps.csv`
  attachment MUST still be sent. Step lines MUST NOT be duplicated by
  re-logging every CSV row at teardown.
- **FR-011**: The step wrapper MUST re-raise every exception. `assert` and
  `pytest.fail` MUST mark that step row `נכשל`. `pytest.skip` MUST NOT mark
  it `נכשל`.
- **FR-012**: Any failure inside the ReportPortal log bridge MUST be
  swallowed. A reporting error MUST NOT change pass, fail, or skip.
- **FR-013**: Edits under `tests/` MUST NOT change assertion expressions,
  expected values, selectors, wait policy, or control flow other than
  entering and exiting the step wrapper.
- **FR-014**: `core/`, page objects, `db/`, golden YAML, `pytest.ini` values,
  and launch-name enrichment MUST NOT change.
- **FR-015**: An offline check MUST be able to fail the branch when any
  `test_*` docstring lacks one of the four labels, without a browser and
  without ReportPortal.

### Key Entities

- **Test description**: The trimmed docstring of a `test_*` function. Four
  labeled sections. Published by the existing agent as the item Description.
- **Validation step**: One human sentence for one phase. Stored as a
  `TestRunReport` row and, when reporting is on, as one INFO log line.
- **Step row**: A `ReportRow` whose action is the step sentence, whose status
  is `-` while the phase is in progress and `נכשל` when the phase raises a
  product failure. Query and output stay empty unless a later existing
  `log_*` call fills its own row.
- **Run evidence**: The Hebrew run CSV, the per-test `validation-steps.csv`
  attachment, the timing summary, HTML, JUnit XML, screenshots, and traces.
  All remain. Steps add rows and log lines only.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

This slice does not change Layer 0 or Layer 2. The constraints below keep it
that way.

- **AC-001**: `core/portal` and `core/components` MUST NOT be edited.
- **AC-002**: Domain page objects MUST NOT be edited. Step wrappers live in
  test modules and in `reports/test_run_report.py` plus the existing root
  `conftest.py` bridge.
- **AC-003**: The root `conftest.py` MUST NOT import a report page or a SQL
  client. The step bridge MUST stay report-agnostic.
- **AC-004**: Public page-object APIs MUST keep their contracts. No test may
  switch from a page-object call to an ad-hoc locator in order to log a step.
- **AC-005**: Report SQL and golden files MUST stay where they are and MUST
  NOT be edited for this slice.
- **AC-006**: Feature 008's rule stands: test bodies do not call the
  ReportPortal client. The only RP call for a step is the existing
  `rp_logger` path inside `conftest.py`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All 201 `test_*` functions under `tests/` have the four
  docstring labels. An offline audit reports zero misses.
- **SC-002**: With `--reportportal`, a chart-drilldown item and an
  authorities or hosen sanity item show those four sections in Description.
- **SC-003**: ALL LOGS for those items shows one INFO line per step, in
  order, plus the existing timing line and `validation-steps.csv` attachment.
- **SC-004**: The attached CSV contains the same step sentences in
  `מה נבדק / סונן`, and a failed assertion sets that step's status to
  `נכשל` without changing the assertion text.
- **SC-005**: `pytest tests/ui/fleet_dashboard/` with no `--reportportal`
  passes at 100%. Outcomes match the pre-change assertions.
- **SC-006**: A run with the flag off still writes HTML and the Hebrew run
  CSV, and does not require a reachable ReportPortal endpoint.

## Assumptions

- Readers are validation engineers using the ReportPortal UI plus the Hebrew
  CSV under `result/runs/`.
- `pytest-reportportal>=5.4` is already installed (observed 5.6.11). No new
  dependency.
- "Starting with" drilldown and `tests/sanity/` is the implementation order,
  not a scope limit. The acceptance bar is every `test_*` under `tests/`.
- Step sentences are English, matching the section labels and the examples
  in the request. Quoted Hebrew tokens stay as they appear in the test today.
- Wrapping a block in a context manager that does not catch-and-suppress is
  not a change to validation logic.
- Git checkout stays on `054-authorities-screen2-sanity`. No branch switch
  during planning or the later implementation unless the user asks.
- Launch attributes and launch names from feature 055 are out of scope.

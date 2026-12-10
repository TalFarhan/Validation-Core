# Phase 0 Research: ReportPortal Test Descriptions and Step Logs

All NEEDS CLARIFICATION items from Technical Context are resolved. No new
dependency and no `pytest.ini` key.

## Decision: Description is the existing docstring

**Decision**: Write the four sections into the `test_*` docstring and leave
the agent to publish it.

**Rationale**: `pytest-reportportal` 5.6.11
(`pytest_reportportal/service.py`, `_get_item_description`) returns
`trim_docstring(test_item.obj.__doc__)`. `trim_docstring` keeps every
non-blank line and dedents the body. A multi-line docstring therefore becomes
the item Description with no plugin configuration. `pytest.ini` has no
`rp_*` key for per-test descriptions, and adding one would fight the agent.

**Alternatives considered**:

- A `pytest_runtest_setup` hook that calls the RP client `start_test_item`
  again with a custom description. Rejected: the item already exists, and
  feature 008 forbids a second client path.
- Pytest mark text (`@pytest.mark.rp_description`). Rejected: the agent does
  not read that mark, so Description would stay the one-line docstring.
- Allure-style `description_html`. Rejected: this repository's ReportPortal
  path is `pytest-reportportal`, and Constitution VI treats the CSV and
  ReportPortal as the audit trail. Allure is not the surface the user named.

## Decision: ALL LOGS lines, not nested steps

**Decision**: One INFO log line per phase, emitted through `rp_logger` while
the test item is active. The same sentence is the CSV action column.

**Rationale**: Today's bridge (`conftest.py` `_push_logs_to_reportportal`,
called from the `test_run_report` fixture teardown) sends one timing INFO
message and attaches `validation-steps.csv`. Rows written by `log_ui`,
`log_filter`, `log_kpi_read`, `log_assertion`, and `log_db_query` are inside
that file, not separate ALL LOGS entries. The user asked for granular lines
in ALL LOGS that match this mechanism.

`reportportal_client.steps.step` (`reportportal_client/steps/__init__.py`)
calls `step_reporter.start_nested_step`. Those are child items. They do not
satisfy "ALL LOGS" by themselves, and importing that client from a test
breaks feature 008 contract C4.3 ("No test body may call the RP client
directly"). `rp_report_fixtures` defaults to false, so fixture setup is not
already a nested step either.

The logging handler installed by `pytest-reportportal` attaches records from
`rp_logger` to the current item. Emitting during the test call (and during
fixtures, while the item is open) places the line on that item. The teardown
attachment stays as the downloadable CSV.

**Alternatives considered**:

- Re-log every CSV row at teardown. Rejected: phases would appear only after
  the test, duplicates would pile up next to the attachment, and a hang
  before teardown would show no phases.
- Call `service.post_log` from the test. Rejected: that reaches into the
  agent and couples tests to ReportPortal.
- Replace `log_ui` so every existing UI breadcrumb becomes an INFO line.
  Rejected for this slice: the user asked for logical phases of the test,
  not a live mirror of every page-object breadcrumb. Existing `log_*` rows
  stay in the CSV only. A later slice can mirror them if the log view is
  still too coarse.

## Decision: Context manager on `TestRunReport`

**Decision**: Add `validation_step(name: str)` in `reports/test_run_report.py`.
It uses `get_current_report()`, appends a row via a new `log_step`, notifies
listeners, yields, and on a product failure marks that row `נכשל` before
re-raising. `conftest.py` registers one listener at import that calls
`rp_logger.info(name)` when `_reportportal_enabled` is true.

**Rationale**: `TestRunReport` is already the step collector (feature 008 and
the Hebrew CSV). Putting the RP import there would break the module's own
comment that ReportPortal is a live sink and does not belong in the CSV
writer. A listener list keeps `reports/` free of `pytest-reportportal`.
When the flag is off the listener returns immediately, so disabled runs only
grow the CSV.

**Alternatives considered**:

- A decorator on each test. Rejected: phases are inside the body, and a
  decorator cannot name them.
- Manual `report.log_step(...)` calls with no context manager. Rejected: a
  failure would not know which phase to mark, and the user asked for a
  wrapper around each phase.
- Editing page objects to log phases. Rejected: AC-002 and the user's
  constraint. Selectors and validation logic stay put. Fixtures that live
  in the test module (`unit_chart_ready`) may wrap the calls they already
  make.

## Decision: Exception policy

**Decision**: The wrapper uses `try/finally`-style handling that always
re-raises. Classification:

| Raised | Step status | Why |
|--------|-------------|-----|
| `AssertionError` | `נכשל` | Normal `assert`. |
| `pytest.fail.Exception` (`Failed`, a `BaseException`) | `נכשל` | Explicit failure. |
| `pytest.skip.Exception` (`Skipped`, a `BaseException`) | stays `-` | Skip is not a product failure. The user asked that a missing drilldown control still skips. |
| Any other `Exception` | `נכשל` | Unexpected error inside the phase. |
| `KeyboardInterrupt`, `SystemExit` | not marked; re-raised | Not a test result. |

`Skipped` and `Failed` inherit from `BaseException`, not `Exception`. A bare
`except Exception` would miss `pytest.fail` and would also, correctly, ignore
`pytest.skip`. The wrapper must name those two outcome types rather than
catching every `BaseException`.

The original exception object is re-raised, not replaced. Assertion messages
stay byte-for-byte.

**Alternatives considered**:

- Mark every exit, including skip, as `נכשל`. Rejected: drilldown tests skip
  on a missing הסתעפות control, and a red step would read as a data failure.
- Swallow the assertion and record it only in the CSV. Rejected: that changes
  pass/fail, which FR-013 forbids.

## Decision: Scope is all 201 test functions, in the user's order

**Decision**: Every function under `tests/` named `test_*` gets the four
sections. Implementation order is drilldown (7), sanity (50), other e2e (38)
and ui (30), then unit (76). Helpers that are not tests are not rewritten.

**Rationale**: The request says every test case, and "starting with" names
the order. An AST count on 2026-12-06 found 46 files, 201 functions, 0
structured docstrings, 129 one-liners, 72 missing (almost all under
`tests/unit/`). Stopping after sanity would leave Description empty on the
unit and UI items that still appear when the full tree is launched.

A single-action test gets one step whose sentence matches `Expected Result`.
It does not gain a fictional "navigate / filter / query" script.

**Alternatives considered**:

- Sanity and drilldown only. Rejected: it misses the stated "every test case"
  bar and leaves 144 functions one-line or blank.
- Generate docstrings from function names with no human text. Rejected:
  `Objective` has to name the business rule. The existing one-line sentence
  is the seed for `Objective`, then the author fills the other three sections
  from the code that is already there.

## Decision: Offline audit plus a small wrapper unit test

**Decision**: Add an AST audit under `tests/unit/` that fails when any
`test_*` lacks one of the four labels, and extend the report unit tests to
cover `validation_step` without a browser or ReportPortal.

**Rationale**: SC-001 is a docstring property. Running the portal to check
201 descriptions is the wrong gate. The live UI check is a spot check of two
items (quickstart), matching feature 055's dry-check plus one enabled run.

**Alternatives considered**:

- A pytest hook that fails collection. Rejected for the first implementation:
  a unit test is easier to run on its own and does not change collection for
  every dashboard run. The audit module is collected with the unit tree, so
  a full `pytest tests/unit` still enforces it.

## Best practices applied

- **pytest-reportportal logging**: INFO on the logger the agent already
  patches. No custom handler. Attachment MIME stays `text/csv` for the
  existing file only.
- **Fail-safe reporting**: The listener follows `_push_logs_to_reportportal`:
  gate on the flag, `try/except` around the log call, never affect the
  outcome.
- **Docstring shape**: Labels are stable tokens so the audit is a string
  check, not a prose review. Bodies stay short: a few lines per section,
  not a copy of the test.
- **Diff hygiene**: Wrappers indent existing blocks. They do not rewrite
  calls. Reviewers can confirm FR-013 by inspecting that the inner
  statements match the previous body.

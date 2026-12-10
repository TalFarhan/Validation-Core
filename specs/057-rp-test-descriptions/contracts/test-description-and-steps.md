# Contract: Test Description and Validation Step

The test suite gains a docstring shape and one context manager. ReportPortal
is reached only from the root `conftest.py`. Examples use English comments.

## 1. Docstring contract (every `test_*` under `tests/`)

The docstring MUST contain these labels, in order, each on its own line:

```text
Objective:
Preconditions / Active Filters:
Test Steps:
Expected Result:
```

`Test Steps:` is followed by a numbered list of the actions the function
already performs. A one-action test has a single numbered item.

The previous one-line summary, when present, MUST be retained as the
`Objective` sentence (wording may be tightened, the claim may not change).

Helper functions not named `test_*` MUST keep their current docstrings.

Illustrative shape for a drilldown test (the inner statements stay the
current calls; this block shows the docstring only):

```python
def test_expand_hierarchy_changes_unit_chart_labels(dashboard, unit_chart_ready):
    """Objective: After הסתעפות, the unit chart shows SubUnit labels.

    Preconditions / Active Filters: unit_chart_ready has cleared filters,
    selected district מחוז דן, and loaded warehouse parent and child counts.

    Test Steps:
    1. Skip when the warehouse has no SubUnits or the expand control is absent.
    2. Read labels, then expand the hierarchy for the district.
    3. Compare the new labels to the warehouse SubUnits.

    Expected Result: At least one SubUnit label from the warehouse is present
    after expand. A missing control or an empty child map skips the test.
    """
```

## 2. `validation_step` contract (`reports/test_run_report.py`)

```python
from contextlib import contextmanager

@contextmanager
def validation_step(name: str):
    """Record one phase on the current test report and re-raise any error."""
```

- **Input**: `name`, a non-empty sentence.
- **Report missing**: `get_current_report()` is `None`. Yield. Do not raise.
- **On enter**: append one `ReportRow` with `action=name`, `output=""`,
  `status="-"`, `query=""`. Then call each registered listener with `name`.
  A listener exception is swallowed so the body still runs.
- **On `pytest.skip.Exception`**: do not change the row. Re-raise.
- **On `AssertionError` or `pytest.fail.Exception` or any other
  `Exception`**: set that row's `status` to `נכשל`. Re-raise the same
  exception.
- **On `KeyboardInterrupt` or `SystemExit`**: do not change the row. Re-raise.
- **Must not** import `reportportal_client`, `pytest_reportportal`, `pages`,
  or `db`.
- **Must not** catch an exception without re-raising it.

`log_ui`, `log_filter`, `log_kpi_read`, `log_assertion`, `log_db_query`,
`to_csv_text`, and `TEST_CSV_COLUMNS` keep their current behavior. `log_step`
is the only new row writer.

### Call-site contract

Test modules and test-module fixtures import `validation_step` and wrap
existing blocks. They MUST NOT:

- edit the assertion expression or the expected value
- edit a locator or a page-object call's arguments
- add `sleep`, `wait_for_timeout`, or `networkidle`
- import `reportportal_client` or call `rp_logger`

```python
with validation_step("Extract UI labels"):
    before = dashboard.get_chart_segment_labels(DRILLDOWN_DB_CHART_KEY)
```

The statement inside the block is the statement that was already there.

## 3. Listener contract (root `conftest.py`)

Register one listener when the conftest module loads.

- The listener reads the same `config` object the screenshot bridge uses
  (store the latest `config` from the existing `pytest_configure`, which
  already runs for every session).
- When `_reportportal_enabled(config)` is false, or no config has been seen,
  return without logging.
- When it is true, call `rp_logger.info(name)` once.
- Wrap the log call in `try/except` and swallow, matching
  `_push_logs_to_reportportal`.
- Do not attach a file from the listener. The CSV attachment stays in the
  `test_run_report` teardown.

Teardown behavior that MUST remain:

- `report.finish(...)` still runs.
- `run_report_book.append_test(report)` still runs.
- `_push_logs_to_reportportal(request.config, timing, csv_text=csv_text)`
  still sends the timing summary and the CSV attachment.
- It MUST NOT iterate `report.rows` to emit extra INFO lines.

## 4. Audit contract (`tests/unit/`)

A new test discovers every `tests/**/test_*.py` file, parses it with `ast`,
and collects functions named `test_*` (module level and class body). For each
docstring it asserts the four labels occur in order.

The audit MUST NOT import page objects, open a browser, or contact
ReportPortal.

A unit test for `validation_step` MUST:

- record a row with the given sentence and status `-` when the block returns
- set status `נכשל` and re-raise `AssertionError` unchanged
- leave status `-` and re-raise `pytest.skip.Exception`
- yield cleanly when no report is current

## 5. Preservation contract

- `pytest.ini` `rp_*` values unchanged. No `--reportportal` in `addopts`.
- `core/`, `pages/`, `db/`, `data/`, and suite `conftest.py` files have an
  empty diff for this feature.
- Fleet smoke `pytest tests/ui/fleet_dashboard/ -q` is 100% green.
- HTML, Hebrew run CSV, JUnit XML, screenshots, and traces are still written
  with the flag off and with the flag on.
- Feature 055 launch name and attributes are unchanged.

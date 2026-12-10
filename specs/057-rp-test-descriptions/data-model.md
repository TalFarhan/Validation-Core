# Phase 1 Data Model: ReportPortal Test Descriptions and Step Logs

No new persisted store. The description lives on the test function. The step
lives on the existing in-memory `TestRunReport` and is flushed by the current
CSV writer.

## Test description

One docstring on each `test_*` function. `pytest-reportportal` trims it and
sends it as the item `description`. This slice does not add a field.

| Section label | Required content | Empty? |
|---------------|------------------|--------|
| `Objective:` | Business rule or dashboard behavior under test. The previous one-line docstring is the seed when one exists. | No |
| `Preconditions / Active Filters:` | Dashboard, screen, fixture, or slicer state required before the assertions. "None" is allowed for a pure unit test. | No |
| `Test Steps:` | Numbered high-level actions the function actually performs. One item when there is one action. | No |
| `Expected Result:` | Pass condition, including an existing skip condition. Names UI vs DB or UI vs golden YAML when that is what the assert compares. | No |

Order is fixed: Objective, Preconditions / Active Filters, Test Steps,
Expected Result. Labels are English. Hebrew appears only inside the body, as
a token the test already quotes.

Parametrized functions have one docstring shared by every parameter set.
The step sentence may interpolate the parameter; the docstring does not need
a copy per parameter.

Functions not named `test_*` have no description requirement.

## Validation step

| Field | Type | Rule |
|-------|------|------|
| `name` | `str` | One sentence. Same text in the CSV action column and, when reporting is on, the INFO log message. |
| `status` | `str` | `-` on entry. `נכשל` if the wrapped block raises a product failure. Unchanged on `pytest.skip`. |
| `query` | `str` | Empty. SQL stays on the existing `log_db_query` row. |
| `output` | `str` | Empty. Comparison text stays on the existing `log_assertion` row. |

A step does not replace a `log_ui`, `log_filter`, `log_kpi_read`,
`log_assertion`, or `log_db_query` row. Both can appear for the same test.
The teardown still attaches the full per-test CSV and still logs
`timing_summary()` once. It does not emit a second INFO line per row.

### Phase catalogue (call-site guidance, not a new enum)

Use the sentence that matches the code. Typical phases, only when that call
is actually in the wrapped block:

| Phase sentence (shape) | When the test already does this |
|------------------------|----------------------------------|
| `Open the dashboard` / `Use the ready chart fixture` | Navigation, or the first line after a session fixture. |
| `Apply filters` | Slicer or date selection from the golden file or filter catalog. |
| `Wait until the screen is idle` | An existing idle/settle call. Do not add a new wait. |
| `Trigger drilldown` | Expand, tooltip expand, or drill-up. |
| `Extract UI labels` | Chart, table, or KPI reads. |
| `Query the warehouse and compare` | Existing DB client call plus assert. |
| `Compare the UI to the golden block` | Existing YAML walk plus assert. |
| `Expect the documented result` | A unit test with a single action. |

Drilldown fixture `unit_chart_ready` owns "clear filters", "apply the district
filter", "read the parent and child warehouse counts". The test body does not
repeat those sentences.

## Listener

| Field | Rule |
|-------|------|
| Registered by | Root `conftest.py` at import. |
| Invoked by | `log_step`, once, with the step name. |
| Behavior | If `_reportportal_enabled(config)` is false, return. Else `rp_logger.info(name)`. |
| Failure | Swallowed. The CSV row still exists. |
| Config source | The pytest `config` already held for the screenshot bridge. The listener closes over a getter; `reports/` does not import `conftest`. |

`reports/test_run_report.py` keeps a list of callables. Tests do not register
listeners.

## Exception transition

```text
enter log_step(name) -> row status "-"
    yield body
    body returns            -> status stays "-"
    pytest.skip.Exception   -> status stays "-", re-raise
    AssertionError          -> status "נכשל", re-raise
    pytest.fail.Exception   -> status "נכשל", re-raise
    other Exception         -> status "נכשל", re-raise
    KeyboardInterrupt / SystemExit -> do not mark, re-raise
```

Marking updates the row appended for this step, matched by identity, not by
scanning for a similar sentence. Nested steps mark only their own row.

## What is not an entity

- Launch name and launch attributes (feature 055). Unchanged.
- Nested ReportPortal step items. Not created.
- A new CSV column. `TEST_CSV_COLUMNS` stays as it is. The sentence uses
  `מה נבדק / סונן`.
- Page-object methods, selectors, golden documents, SQL strings.

# Quickstart: ReportPortal Test Descriptions and Step Logs

## Files to touch

| File | Change |
|------|--------|
| `reports/test_run_report.py` | Add `log_step` and `validation_step`. No ReportPortal import. |
| `conftest.py` (repo root) | Register the step listener. Keep the teardown timing line and CSV attachment. |
| `tests/e2e/test_chart_drilldown.py` | First test module: four-section docstrings and step wrappers. |
| `tests/sanity/**/test_*.py` | Same, second. |
| `tests/e2e/test_*.py` (the other files) and `tests/ui/**/test_*.py` | Same, third. |
| `tests/unit/**/test_*.py` | Docstrings, one step where the test has one action, plus the audit and wrapper tests. |

Do **not** touch `core/`, `pages/`, `db/`, `data/`, `pytest.ini`, or
`docker-compose.reportportal.yml`.

## Offline checks (no browser, no ReportPortal)

From the repo root, after the wrapper and the audit test exist:

```powershell
pytest tests/unit/test_run_report_timing.py tests/unit/test_report_descriptions.py -q
```

Expect: the step unit tests pass, and the audit reports every `test_*`
docstring contains `Objective:`, `Preconditions / Active Filters:`,
`Test Steps:`, and `Expected Result:` in that order.

Until those tests exist, a one-off count is:

```powershell
python -c "import ast,pathlib; root=pathlib.Path('tests'); miss=[]
for p in root.rglob('test_*.py'):
    tree=ast.parse(p.read_text(encoding='utf-8'))
    for n in ast.walk(tree):
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith('test_'):
            doc=ast.get_docstring(n) or ''
            if not all(label in doc for label in ('Objective:','Preconditions / Active Filters:','Test Steps:','Expected Result:')):
                miss.append(f'{p}::{n.name}')
print(len(miss),'missing'); print('\n'.join(miss[:20]))"
```

Expect `0 missing` at the end of implementation. Today the count is 201.

## Disabled-parity verification

```powershell
pytest tests/ui/fleet_dashboard/ -q
```

Expect: 100% green (Constitution III). HTML and the Hebrew run CSV are still
written under `result/runs/<stamp>/`. The CSV gains step sentences in
`מה נבדק / סונן` and does not drop existing columns. No ReportPortal process
is required.

Confirm a drilldown or sanity module still skips and fails the way it did
before, by reading the assertion lines in the diff: they are indented inside
`with validation_step(...)`, not rewritten.

## Enabled spot check

Bring up the stack from `specs/008-reportportal-integration/` and set
`RP_API_KEY`. Then run one drilldown test and one sanity test:

```powershell
pytest tests/e2e/test_chart_drilldown.py::test_expand_hierarchy_changes_unit_chart_labels --reportportal
pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py --reportportal
```

In the ReportPortal UI, for each item:

- **Description** shows Objective, Preconditions / Active Filters, Test Steps,
  and Expected Result.
- **ALL LOGS** shows one INFO line per `validation_step`, in order, then the
  timing summary and the `validation-steps.csv` attachment.
- The CSV action column repeats those INFO sentences.
- A forced assertion failure (temporary, reverted) still fails the test with
  the original message, and that step's CSV status is `נכשל`.

Launch name and attributes stay on the feature 055 rules. This slice does not
change them.

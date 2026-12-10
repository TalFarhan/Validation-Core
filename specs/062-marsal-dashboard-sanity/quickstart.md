# Quickstart: Marsal Dashboard YAML Sanity

**Date**: 2026-12-08 | **Branch**: `054-authorities-screen2-sanity` (checkout stays)

## What this slice adds

A sanity test that opens מרס"ל, applies `dashboard.right_sidebar` from
`data/marsel/db_sanity.yaml`, and compares one UI reading to that block.
The freshness smoke test is not part of the slice.

## Files

Touch:

- `data/marsel/db_sanity.yaml` — move `bottom_action` out of the `charts_panel` sequence. One structural edit. Leaves stay.
- `pages/marsal/page.py` — `apply_dashboard_filters`, `wait_for_dashboard_idle`, `read_dashboard`.
- `tests/sanity/marsal_dashboard/conftest.py` — `bind_dashboard(MarsalPage)`.
- `tests/sanity/marsal_dashboard/yaml_screen.py` — load and compare.
- `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` — one test.
- `tests/sanity/marsal_dashboard/__init__.py`
- `docs/COVERAGE_CATALOG.md` — one new section, same three columns. Existing rows stay.

Leave:

- `tests/ui/marsal_dashboard/`
- `core/portal/`
- `core/components/` unless the show-as-a-table menu label is not already `הצג כטבלה` or `Show as a table`
- every other dashboard and `specs/061-authorities-screens47-sanity/`

## Preconditions

- Windows workstation; Chromium driven by `bind_dashboard`.
- Portal credentials already used by the other sanity suites.
- Python 3.11 with the repo's pytest, PyYAML, and Playwright dependencies.
- Do not switch git branches.

## Check the golden file

Before the structural edit, `yaml.safe_load` of `data/marsel/db_sanity.yaml`
raises `ParserError` at `bottom_action`. After the edit, it returns
`dashboard` with `charts_panel` as a sequence and `bottom_action` as a
sibling. `bottom_action.id` is still `resource_consumption_over_time`.

## Run

From the repo root:

```powershell
pytest tests/sanity/marsal_dashboard/ -m sanity -v
```

Pass means the date and the six filters were applied, spinners cleared, and
every measure, brand string, read-back filter value, info control, and
presence control matched the golden block.

A green run that skipped a golden key does not pass. The test raises
`dashboard.<path>: העוגן לא נמצא ולכן הבלוק לא נבדק`.

A different number, an empty read, `NaN`, or `Error` raises
`dashboard.<path>: ui=... golden=...` and does not change the YAML.

## If the menu label is missing

`VisualTable.read_rows` looks for `הצג כטבלה` and `Show as a table`. If this
report's menu uses another label, add that label to `_SHOW_TABLE` in
`core/components/visual_table.py` and run:

```powershell
pytest tests/ui/fleet_dashboard/ -q
```

That fleet run is required only for that edit. Do not add a treemap or line
reader.

## Smoke

Do not run the smoke file as a substitute for the gate. It only calls
`verify_freshness()` and must stay unchanged:

`tests/ui/marsal_dashboard/test_dashboard_smoke.py`

# Quickstart: Marsal Filter Dropdown

**Date**: 2026-12-16 | **Branch**: `test/rescue-dashborad` (checkout stays)

## What this slice changes

`MarsalPage.apply_dashboard_filters` finds each sidebar filter from the YAML `label` on a `span.textRun`, then operates the single `div.slicer-dropdown-menu` combobox in that slicer. `Slicer` receives the dropdown's `aria-label`. For district that attribute is `MahoznamePQR`. The golden file stays.

## Files

Touch:

- `pages/marsal/page.py` — caption lookup and the `role_name` passed from `apply_dashboard_filters` / `_slicer_for`.

Leave:

- `data/marsel/db_sanity.yaml` — district stays `label: מחוז`, `selected_value: מחוז דן`.
- `tests/sanity/marsal_dashboard/yaml_screen.py` — unless the page cannot satisfy the current comparison.
- `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` — unless the page cannot satisfy the current test.
- `tests/ui/marsal_dashboard/`
- `core/`
- `specs/062-marsal-dashboard-sanity/`
- `specs/071-marsal-brand-logo/`
- `specs/072-yaml-sanity-suite/`

## Preconditions

- Windows workstation; Chromium driven by `bind_dashboard`.
- Portal credentials already used by the Marsal sanity suite.
- Python 3.11 with the repo's pytest, PyYAML, and Playwright dependencies.
- Do not switch git branches.
- Do not add `MahoznamePQR` as a Python literal.

## Gate

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden -m sanity -v
```

Pass means the test gets past `dashboard.right_sidebar.filters[district]` and the golden comparison finishes. The district combobox that was used has `aria-label="MahoznamePQR"`.

A failure on a later YAML path stops the slice. Report that path. Leave the golden numbers as they are.

## Out of scope

Rescue Capabilities, fleet smoke, and the Marsal freshness smoke. `navigate` is unchanged.

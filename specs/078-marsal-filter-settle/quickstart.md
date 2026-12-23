# Quickstart: Marsal Dependent Filter Settle

Checkout stays `test/marsel`. The feature directory is `specs/078-marsal-filter-settle`.

## What this slice changes

- `pages/marsal/page.py` — wait for the next filter to be actionable, retry the dropdown lookup and slicer bind, and move the mouse off the visual after `Slicer.select`.

`core/`, `data/marsel/db_sanity.yaml`, the Marsal sanity test, and spec 073 stay as they are.

## Preconditions

- Windows workstation; Chromium driven by `bind_dashboard`.
- Portal credentials already used by the Marsal sanity suite.
- Do not switch git branches.
- Do not add `MahoznamePQR`, `מחוז`, or `נפה` as Python lookup literals.

## Gate

When the organizational portal session is available, from the repository root:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/ -m sanity -v
```

Repeat the same command. Both runs must get past `dashboard.right_sidebar.filters[sub_district]` and finish the golden comparison.

A catalog or report-ready timeout is a load failure. A missing-anchor failure on `sub_district` after district `מחוז דן` is a code failure. The golden file stays the oracle.

## Fleet smoke

Run `pytest tests/ui/fleet_dashboard/` only if the implementation edits `core/` or a shared navigation surface. This plan does not.

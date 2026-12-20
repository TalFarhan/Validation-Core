# Quickstart: Public Inquiries Grid Wait and Platform Visual

Checkout stays `test/rescue-dashborad`. The feature directory is `specs/076-public-inquiries-grid-platform`.

## What this slice changes

- `pages/public_inquiries/page.py` — grid paint wait uses `Locator.evaluate`. The platform chart host must match `פילוח פלטפורמות` and must not be a parent that also contains `האם המידע שהתקבל סייע`.
- New unit tests under `tests/unit/` for that wait and that host decision.

`core/`, `data/hasbara/db_sanity.yaml`, and spec 075 stay as they are.

## Offline

From the repository root:

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q
```

The visual-table and scope-host tests cover the shared helpers this page calls. They should pass with no `core/` diff.

## Portal session

When the organizational portal session is available:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/ -m sanity -v
```

Screen 2 investigation rows, Screen 3 distributions, and Screen 4 feedback rows are the three tests that failed in `result/runs/20261217_193751`.

A catalog or report-ready timeout is a load failure. An `AttributeError` from `_poll_grid_data`, or `platforms_breakdown` labels `במידה רבה` / `במידה בינונית` / `במידה מועטה`, is a code failure. The golden file stays the oracle.

## Fleet smoke

Run `pytest tests/ui/fleet_dashboard/` only if the implementation edits `core/` or a shared navigation surface. This plan does not.

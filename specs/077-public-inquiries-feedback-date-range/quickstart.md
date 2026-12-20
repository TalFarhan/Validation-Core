# Quickstart: Public Inquiries Feedback Date Range

Checkout stays `test/rescue-dashborad`. The feature directory is `specs/077-public-inquiries-feedback-date-range`.

## What this slice changes

- `pages/public_inquiries/page.py` — `apply_date_range` verifies the live YAML range. `read_feedback_rows` waits for Screen 4 data cells after that range is active.
- `tests/sanity/public_inquiries_dashboard/test_data_validation.py` — the Screen 4 rows test asserts `read_date_range()` before the grid compare.
- Optional unit tests under `tests/unit/` for the apply verification and the header-only error text.

`core/`, `data/hasbara/db_sanity.yaml`, and spec 076 stay as they are.

## Offline

From the repository root:

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q
```

If this slice adds date-range or feedback-ready unit tests, include those files in the same command.

## Targeted live check

When the organizational portal session is available:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -v -k feedback_rows
```

The Screen 4 rows test must show `01/10/2026 - 31/10/2026` and must compare October feedback rows.

## Full public inquiries suite

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/ -m sanity -v
```

Screen 4 filters and Screens 1–3 stay on the same `apply_date_range` helper.

A catalog or report-ready timeout is a load failure. A Screen 4 range that stays on `כלל התאריכים` or on the current day, or feedback `ui=[]` while the golden block has rows, is a code failure. The golden file stays the oracle.

## Fleet smoke

Run `pytest tests/ui/fleet_dashboard/` only if the implementation edits `core/` or a shared navigation surface. This plan does not.

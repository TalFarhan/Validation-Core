# Quickstart: Stabilize Authorities Status Dashboard Sanity Tests

Checkout stays `test/rescue-dashborad`. The feature directory is `specs/078-authorities-sanity-stabilize`.

## What this slice changes

- `pages/authorities_status/page.py` — Screen 1 district select and read, date-list scroll, date combobox verify, Screen 4 survey count.
- Optional unit tests under `tests/unit/` only when a helper can be driven without a portal.

`core/`, `data/reshuyot/db_sanity.yaml`, and spec 077 stay as they are. Planning does not edit product code.

## Offline

From the repository root, after implementation, run any new authorities unit tests if they were added. There is currently no authorities unit file. Existing shared visual-table unit tests stay the offline gate when those modules are untouched:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q
```

## Targeted live checks

When the organizational portal session is available:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
```

Screen 1 must show `מחוז חיפה`. Screen 2 must select `10/03/2026`. Screen 4 must read survey count `1`. Screen 7 must change `09/06/2026` to `10/06/2026`.

## Full authorities suite

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v
```

Screens 3, 5, and 6 must stay green. A live portal or report-ready timeout is an environment result. Do not answer a remaining golden mismatch by editing `data/reshuyot/db_sanity.yaml` or by changing `core/`.

Fleet smoke (`pytest tests/ui/fleet_dashboard/`) is required only if an implementation edit touches `core/`.

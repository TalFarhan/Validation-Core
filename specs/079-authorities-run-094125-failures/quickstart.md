# Quickstart: Fix Authorities Sanity Failures From Run 20261222_094125

Checkout stays `test/rescue-dashborad`. The feature directory is `specs/079-authorities-run-094125-failures`.

Planning does not edit product code. Implementation starts only after this plan is approved.

## What this slice changes

- `pages/authorities_status/page.py` — Screen 5 reads the already-open table, returns with `חזרה לדוח` in `finally`, and `open_screen_by_title` leaves table view first. Screen 1 survey count prefers painted `text` / `tspan`.
- `data/reshuyot/db_sanity.yaml` — unchanged until DWH verification for Screen 2 `protection_data` and Screen 7 `alerts.table_data`.

`core/` and spec 078 stay as they are.

## Offline

From the repository root, after implementation:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q
```

## Targeted live checks

When the organizational portal session is available:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v
```

Screen 5 must read the open table and leave `חזרה לדוח`. Screen 6 must find `התייצבות יקל"ר`. Screen 1 must read survey count `18`. Screens 3 and 4 must stay green.

## Data verification

After Screen 5 navigation is fixed:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
```

Record live Screen 2 `protection_data` and Screen 7 `מטה יהודה` / `מתחילת_המלחמה`. Query DWH read-only for the same filters. Update `data/reshuyot/db_sanity.yaml` only when DWH matches the live UI.

## Full authorities suite

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v
```

A live portal or report-ready timeout is an environment result. Do not answer a Screen 1 or Screen 5 reader failure by editing the golden file or by changing `core/`.

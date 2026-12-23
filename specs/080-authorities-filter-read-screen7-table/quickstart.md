# Quickstart: Screen 1 Filter Read After Date, Screen 7 Show as a Table

Checkout stays `test/rescue-dashborad`. The feature directory is `specs/080-authorities-filter-read-screen7-table`.

Planning does not edit product code. Implementation starts only after this plan is approved.

## What this slice changes

- `pages/authorities_status/page.py` — Screen 1 waits for live district and sub-district labels after the date apply, and reads those labels before the date. Screen 7 alerts reads a measure grid when it is already visible, recovers from a hierarchy-only menu, and keeps a menu miss from becoming a `חזרה לדוח` failure.
- `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` — keep date last. Wait for live filter labels after the date before reading metrics, if the page method alone cannot satisfy the contract.

`core/` and `data/reshuyot/db_sanity.yaml` stay as they are for this slice.

## Offline

From the repository root, after implementation:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q
```

## Targeted live checks

When the organizational portal session is available:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v
```

Screen 1 must read `מחוז חיפה` and `נפת גדור`. Screen 7 must read the alerts table without a hierarchy-menu miss and without a false `חזרה לדוח` failure. Screens 2 and 3 must stay green.

## Full suite

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v
```

A catalog or report-ready timeout stays a load failure. Do not edit the golden file to make a run pass.

## Evidence

- Failing run: `result/runs/20261223_095449`
- Screen 1 screenshot paints `מחוז חיפה` and `נפת גדור` while the reader returned `district=""`
- Screen 7 screenshot shows a hierarchy menu on the alerts chart
- Screen 7 passing run: `result/runs/20261223_094703`

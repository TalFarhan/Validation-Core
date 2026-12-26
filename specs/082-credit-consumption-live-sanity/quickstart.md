# Quickstart: Credit Consumption Live Sanity Readers

Checkout stays `fix/credit_consumption`. The feature directory is
`specs/082-credit-consumption-live-sanity`.

## What this slice changes

- `pages/credit_consumption/credit_consumption_page.py` — bind KPI and
  slicers to `_report_frame()`, copy live titles, scroll the export grid,
  fold `\xa0`.
- `tests/sanity/credit_consumption_dashboard/test_data_validation.py` —
  fail on empty reads when golden data exists; fold comparison keys.

`core/`, `data/credit/db_sanity_purim2026.yaml`, `verify_freshness`, and
other dashboards stay as they are.

## Preconditions

- Windows workstation; Chromium driven by `bind_dashboard`.
- Portal credentials already used by the credit sanity suite.
- Do not switch git branches.
- Do not edit the golden YAML to fit a failure.
- Do not invent Hebrew titles.

## Gate

When the organizational portal session is available, from the repository
root:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/credit_consumption_dashboard/test_data_validation.py -m sanity -v
```

Pass means 6 passed, 0 skipped, 0 failed, 0 errors. Confirm export rows
for `מגאר`, `אופקים`, `טירה`, `גן יבנה`, and `מעלה יוסף`.

If the first run hits a single `[LOAD_TIMEOUT] catalog`, retry the same
command once. If that timeout repeats, fix credit-page navigation or
waits.

Then:

```powershell
.\venv\Scripts\python.exe -m pytest tests/ui/credit_consumption_dashboard/
```

That folder must stay green.

## Fleet smoke

Run `pytest tests/ui/fleet_dashboard/` only if the implementation edits
`core/`. This plan does not.

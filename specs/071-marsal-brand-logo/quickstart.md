# Quickstart: Marsal Brand Logo and Visible Text

**Date**: 2026-12-13 | **Branch**: `test/dashboards-sanity` (checkout stays)

## What this slice changes

`MarsalPage._read_brand` checks the sidebar logo as a loaded image and finds `brand.name` and `brand.subtitle` as visible dashboard text. The golden file stays.

## Files

Touch:

- `pages/marsal/page.py` — `_read_brand`, and a private helper on that page if the logo or the text search would otherwise read the image.

Leave:

- `data/marsel/db_sanity.yaml` — `brand.name` stays `'מרס"ל'`, `brand.subtitle` stays `"מרכז סיוע לאזרח"`.
- `tests/sanity/marsal_dashboard/yaml_screen.py` — unless the page cannot satisfy the current fold-compare.
- `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` — unless the page cannot satisfy the current test.
- `tests/ui/marsal_dashboard/`
- `core/`
- `specs/062-marsal-dashboard-sanity/`
- `specs/070-screen7-gap-tab-scope/`

## Preconditions

- Windows workstation; Chromium driven by `bind_dashboard`.
- Portal credentials already used by the Marsal sanity suite.
- Python 3.11 with the repo's pytest, PyYAML, and Playwright dependencies.
- Do not switch git branches.
- Do not add `מרס"ל` or `מרכז סיוע לאזרח` as new Python literals.

## Gate

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py -m sanity -v
```

Pass means the dashboard comparison matches, the two brand leaves match under quote folding, and the brand read saw a visible `div.imageContainer img` with `naturalWidth > 0`.

A missing phrase fails with `העוגן לא נמצא ולכן הבלוק לא נבדק` on `dashboard.right_sidebar.brand.<key>`.

A logo that is hidden or still at `naturalWidth` 0 fails from the page and includes that width.

## Out of gate

- `tests/ui/marsal_dashboard/` freshness smoke.
- Fleet smoke. `navigate` and `core/` are unchanged.

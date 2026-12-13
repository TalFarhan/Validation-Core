# Quickstart: Screen 5 Targets Page and Screen 7 Alerts Table

## What this pass fixes

Two failures on the authorities report:

- `test_authorities_screen5_matches_golden` fails while the header caption is `הזנות יקל״ר מלאות לייצוא` and `בחירת משימות מתוך יעדים` has no visible row `אספקת מים ומזון למשק חי`. `לצפייה ביעדים` is the control that leaves that page.
- `test_authorities_screen7_matches_golden` fails at `התרעות.table_data: header was not visible`. Under tab `התרעות` and `מתחילת המלחמה` the visual is a bar chart. Show as a table on that chart is what exposes `מתחילת המלחמה` and the row `מטה יהודה` / `5434`.

Screen 5 reaches the targets page before that slicer is searched. Screen 7 reuses the existing Show as a table helpers on the alerts chart and returns to the report. `אספקת מים ומזון למשק חי`, `מטה יהודה`, and `5434` are not hardcoded.

## What stays

- `open_screen_5` opening by the golden title.
- `read_screen_5_metrics` returning `table_data` and `show_as_table_summary`.
- `read_screen_7_metrics` returning `read_block_metrics`.
- The Screen 7 date, `מדיניות_התגוננות`, `summary`, the donut, the compliance table, the daily trend, and the other bottom tabs.
- `_read_section` for compliance and the daily trend.
- `_open_show_as_table`, `_read_menu_rows`, and `_back_to_report` as the only menu and return. They are called, not copied.
- `_select_titled_checkbox` as the click, after the targets page is active.
- A grid that already shows `מתחילת המלחמה` is read without opening the menu.

## Prerequisites

- Portal auth configured (the sanity tests open the live Power BI report).
- Python env with `pytest`, `PyYAML`, and Playwright (already in `requirements.txt`).
- Windows workstation; Chromium driven by the authorities fixture.
- Stay on git branch `main`. Do not switch branches.

## Files you will touch

- `pages/authorities_status/page.py`
  - Before `בחירת משימות מתוך יעדים` is searched, the header caption must not be the export title. Click `לצפייה ביעדים` when it is, wait, and re-apply the date range if it was cleared.
  - In the alerts time-range branch, when no grid shows `מתחילת המלחמה`, call `_read_menu_rows` on the alerts chart. That opens `הצג כטבלה` and returns with `חזרה לדוח`. Do not pass `_menu_host()`.
- Comments inside the page stay English.

## Do NOT touch

- `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`
- `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- `data/reshuyot/db_sanity.yaml`
- `core/`
- `specs/068-screen7-total-screen3-exit/`

## Verify

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
```

Screen 5 is green only when the run is on the targets page and selects `אספקת מים ומזון למשק חי`, and the detail table and summary still match.

Screen 7 is green only when alerts `table_data` includes `מטה יהודה` under `מתחילת_המלחמה`, the report view is back after that read, and the compliance table and the daily trend still match.

After Screen 7 is green, run the surrounding sanity tests that share the menu helpers:

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v
```

If Screen 5 is red, open `result/runs/<stamp>/authorities_status/screen5/.../screenshot.png` and read the header caption before changing the slicer. If Screen 7 is red, use the assertion path. `header was not visible` means the alerts chart was not switched, or the export grid did not show `מתחילת המלחמה`. The screenshot after the full compare is the last tab.

## Done when

- Both gate pytest commands pass, and the surrounding Screen 3 and Screen 6 sanity tests still pass.
- The product diff is `pages/authorities_status/page.py` plus this feature's specs.
- New comments in the page are English.

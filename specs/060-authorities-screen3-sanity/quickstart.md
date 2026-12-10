# Quickstart: Authorities Status Screen 3 YAML Sanity

## What this slice does

Adds a Screen 3 reader and a golden-YAML check for הערכת מצב רשויות Screen 3:

- The report still opens through `AuthoritiesStatusPage` (`DASHBOARD_SEARCH_TERM = הערכת מצב רשויות`).
- `open_screen_3(title)` uses `dashboard.screen_3_reference_yaklar.title` as a navigation target only. The test does not assert `title`.
- `date` is applied first when that key is present.
- `filters` are applied in YAML order when that key is present. A string is one selection. A list is one selection per item. A later selection does not clear the first.
- After every selection, and once more before the read, the page waits until a visible spinner is gone and the Screen 3 ready locator is visible. No sleep and no network-idle wait.
- `read_screen_3_metrics()` returns `date`, `filters`, `table_data`, and `show_as_table_summary`.
- `table_data` is the visible grid identified by `רשות`. Cell text keeps every visible line. Header whitespace folds to `_`.
- `show_as_table_summary` comes from `extract_visual_as_table(..., prefer_native=False)`, which opens `הצג טבלה` or `הצג כטבלה` and returns through `חזרה לדוח`.
- One sanity test walks the golden block. `title` is skipped. Missing `table_data` or `show_as_table_summary` fails the test.

Screen 1 sanity, Screen 2 sanity, and the smoke test stay as they are.

## Prerequisites

- Portal auth configured (the sanity test opens the live Power BI report).
- Python env with `pytest`, `PyYAML`, and Playwright (already in `requirements.txt`).
- Windows workstation; Chromium driven by `bind_dashboard`.
- Stay on git branch `054-authorities-screen2-sanity`. Do not switch branches.

## Files you will touch

- `pages/authorities_status/page.py` — `open_screen_3`, `select_screen_3_filter`, `wait_for_screen_3_idle`, `screen_3_section_visible`, `read_screen_3_metrics`. Reuse `_click_page_nav`, `_select_date`, `_FILTER_ROLES`, `Slicer`, and `extract_visual_as_table`. Comments inside functions stay English. Screen 1 and Screen 2 public methods keep their contracts. `_read_plain_grid` keeps the first-line result for existing callers.
- `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` — load `screen_3_reference_yaklar`, open Screen 3, apply date then filters, private tree walk. `_row_identity` adds `רשות` after `מחוז`.
- `docs/COVERAGE_CATALOG.md` — Screen 3 YAML block ↔ reader ↔ test, in section 12. Screen 1 and Screen 2 rows stay.

Copied from the live report during implementation (not invented here): the page-navigation control's accessible name for the golden title, and the visual host that is not the `רשות` grid. Numbers, authority names, dates, filter values, and column names stay in the YAML. They are not copied into the page or the test. The golden title is passed from YAML into `open_screen_3`.

## Do NOT touch

- `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`
- `dashboard.screen_1_national_status` and `dashboard.screen_2_service_targets` in `data/reshuyot/db_sanity.yaml`
- `core/portal/` and `core/components/`, including `VisualTable.read_rows`
- Root `conftest.py`
- `tests/ui/authorities_status_dashboard/` (smoke fixture name stays `dashboard`)
- `pages/hosen_status/`, Hosen tests, and `data/hosen/`
- Specs `054`, `056`, `057`, `058`, and `059`

## Golden edits

Leave the YAML unchanged unless the Screen 3 reader, after it keeps full cell text and every visible column, still has no value for a golden field. Then delete that field under `screen_3_reference_yaklar` only. Edit in place. Keep UTF-8, Hebrew, one key per line, and the existing list indent.

Stop, and do not edit the file, when the live UI returns an empty table, `NaN`, `Error`, or a broken layout where the block expects rows.

## Run

From the repo root:

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v
```

Run Screen 2 as well when a shared helper's default output changed (for example `_read_plain_grid` no longer returns the first line for Screen 2):

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v
```

A new Screen 3 test with its own `_row_identity`, and a line-joining path that defaults to Screen 2's current first line, does not by itself require the Screen 2 run.

Report the command, pass or fail, and any YAML path under `dashboard.screen_3_reference_yaklar` that was updated.

## Done when

- `read_screen_3_metrics()` returns `date`, `filters`, `table_data`, and `show_as_table_summary`.
- The test skips `title` and fails if `table_data` or `show_as_table_summary` was not checked.
- A `table_data` row matches on `רשות`.
- Show as a table was opened by `extract_visual_as_table` and closed with `חזרה לדוח`.
- The pytest command above has been run once after the last reader or golden fix.

# Quickstart: Screen 7 Institutions Total and Screen 3 Table Exit

## What this pass fixes

Two failures in `result/runs/20261210_130755`:

- `test_authorities_screen7_matches_golden` fails at `educational_institutions.סך_הכל` with `ui='0' golden=12`. The screenshot shows `12` above `סה"כ` and `0` above `מקוון`, `קפסולות`, `סגורים`, and `סיום לימודים`. The center is `100.0%`.
- `test_authorities_screen3_matches_golden` fails at `_back_to_report` with `'חזרה לדוח' was not visible to leave Show as a table (export_grid=True)`. The screenshot is the normal report: `ציון סופי` `100` and the map.

`סך_הכל` is read from the `סה"כ` column on the institutions card. A neighboring status `0` is not that column. The Screen 3 leave treats "no leave control and no non-authority export grid" as already back on the report. The authority table is not the export grid. `12` and `100` are not hardcoded.

## What stays

- `read_screen_7_metrics` returning `read_block_metrics`.
- The date, `מדיניות_התגוננות`, `summary`, the compliance table, the daily trend, and the bottom tabs.
- `_percent_near_label` for `אחוז_פתיחה`.
- `_metric_near` per `פירוט` leaf.
- `_metric_near`, `_zipped_metrics`, `_adjacent_number`, `_measure_text`, and `_donut_callout_number` themselves.
- `read_screen_3_metrics` returning `date`, `filters`, `table_data`, and `show_as_table_summary`.
- The open-failure sentence when Show as a table never appears.
- The pointer click that leaves a view whose `'חזרה לדוח'` is actually visible.

## Prerequisites

- Portal auth configured (the sanity tests open the live Power BI report).
- Python env with `pytest`, `PyYAML`, and Playwright (already in `requirements.txt`).
- Windows workstation; Chromium driven by the authorities fixture.
- Stay on git branch `main`. Do not switch branches.

## Files you will touch

- `pages/authorities_status/page.py`
  - `סך_הכל` reads the measure in the `סה"כ` column. It does not call `_metric_near`.
  - `_back_to_report` waits across every frame, then returns when the report is already restored. The error flag uses the non-authority export grid.
- Comments inside the page stay English.

## Do NOT touch

- `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`
- `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- `data/reshuyot/db_sanity.yaml`
- `core/portal/` and `core/components/`
- Root `conftest.py`
- Specs `066-screen3-table-back` and `067-screen7-donut-total`

## Verify

From the repo root, in this order:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v
.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v
```

Screen 7 passes when `educational_institutions.סך_הכל` is `12` and the rest of the block still matches, including `אחוז_פתיחה` and `פירוט`.

Screen 3 passes when `show_as_table_summary` is read and the reader returns. A screenshot that is already the normal report is not a failed exit.

The full command is the regression gate. Screens 1, 2, 4, 5, and 6 passed on `20261210_130755` and must stay green. Screen 5 shares `_back_to_report`.

A red Screen 7 run: read the assertion and `screenshot.png` under `result/runs/<stamp>/authorities_status/screen7/`. `ui='0'` means a status zero was captured again. Do not write that `0` into the YAML when the `סה"כ` column shows `12`.

A red Screen 3 run: read the assertion and `screenshot.png` under `result/runs/<stamp>/authorities_status/screen3/`. If the picture is the normal report, the leave helper treated the authority table as the export again.

## Edge shapes (same readers, not a second live run)

- `סה"כ` of `0` is returned as `0`.
- `סה"כ` of `1,234` or `1 234` is returned as that whole text, not `1`.
- A missing `סה"כ` measure stays empty. It is not filled with a status `0` or with `100.0%`.
- A leave control that appears in a nested frame during the 4s wait is clicked.
- A non-authority export grid that stays open with no leave control still raises.
- A zero total on Screen 7 and an already-restored Screen 3 are both successful reads.

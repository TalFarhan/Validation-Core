# Quickstart: Screen 7 Donut Total Count

## What this pass fixes

`test_authorities_screen7_matches_golden` fails at `educational_institutions.סך_הכל` with `ui='100' golden=12`. The screenshot shows `100.0%` in the donut and `12` above `סה"כ`.

`סך הכל` is not painted, so the reader takes the first short Hebrew token in the card. That token is `חינוך` in the title, and the next text is `100.0%`. The number scan keeps `100` and drops `.0%`.

This pass reads `סך_הכל` from the measure paired with `סה"כ`. The center percent stays on `אחוז_פתיחה`. The five status counts stay on `פירוט`. `12` is not hardcoded.

## What stays

- `read_screen_7_metrics` returning `read_block_metrics`.
- The date, `מדיניות_התגוננות`, `summary`, the compliance table, the daily trend, and the bottom tabs.
- `_percent_near_label` for `אחוז_פתיחה`.
- `_metric_near` per `פירוט` leaf.
- `_metric_near`, `_zipped_metrics`, `_adjacent_number`, and `_measure_text` themselves.
- Screen 4's Hebrew-titled donuts (`status`, `count`, `percentage`).

## Prerequisites

- Portal auth configured (the sanity test opens the live Power BI report).
- Python env with `pytest`, `PyYAML`, and Playwright (already in `requirements.txt`).
- Windows workstation; Chromium driven by the authorities fixture.
- Stay on git branch `main`. Do not switch branches.

## Files you will touch

- `pages/authorities_status/page.py` — `_read_donut_measures` and `_donut_callout_number`. Comments inside the page stay English.

The total still comes from the visual text. The Screen 7 test still compares it to the YAML.

## Do NOT touch

- `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`
- `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- `data/reshuyot/db_sanity.yaml`
- `core/portal/` and `core/components/`
- Root `conftest.py`
- Specs `066-screen3-table-back` and `064-screen7-filter-read`

## Verify

From the repo root:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
```

Pass means `educational_institutions.סך_הכל` is `12` with the golden date and `מדיניות_התגוננות` still applied, and `אחוז_פתיחה` plus `פירוט` still match.

A red run: read the assertion and `screenshot.png` under `result/runs/<stamp>/authorities_status/screen7/`. `ui='100'` means the percent was captured again. Do not write that `100` into the YAML.

## Edge shapes (same reader, not a second live run)

- Center percent other than `100.0%` (`75.5%`, `0%`) is not `סך_הכל`.
- `סה"כ` of `0` is returned as `0`.
- `סה"כ` of `1,234` or `1 234` is returned as that whole line, not `1`.

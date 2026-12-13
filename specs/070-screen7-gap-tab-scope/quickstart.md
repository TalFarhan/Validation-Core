# Quickstart: Screen 7 Split Grid and Gap Tab

## What this pass fixes

Two Screen 7 misses in `_read_tab_section`.

`התרעות.table_data: header was not visible` with `visuals=` empty.
Under `התרעות` and `מתחילת המלחמה` the visual is a bar chart until the
existing Show as a table action opens `< חזרה לדוח` and a data table
under the chart. The column is `מתחילת המלחמה`. The first row is
`מטה יהודה` / `5,434`, which matches golden `5434`. That table is in
the active report view. It is not a visual under the tab title.
`_visuals_under_tab` is not the locator while the view is open. The
rows are read first. `_back_to_report` runs in `finally` after that
read. The shared menu helpers are not rewritten.

`gap_reasons_breakdown`: after `פילוח סיבות לפערי פתיחה` is clicked,
and before `נתוני פתיחת מוס"ח` is clicked, `פער` and `פער_מופיע` come
from the gap grid. `סיום לימודים` is `1` because that cell is `1`.
The institutions grid (`סה"כ` `12` or zero columns) and the cards
`כל הרשויות` and `שינוי מגמה חיובי` are not that grid. A mismatch
logs the selected column headers and the `סיום לימודים` row.
`_read_labeled_bars` does not fill this measure with `0`.

## What stays

- `read_screen_7_metrics` returning `read_block_metrics`.
- Tab order: `alerts`, then `gap_reasons_breakdown`, then `institutions_analysis`.
- `institutions_analysis`: `סיום לימודים` / `גליל עליון` / `סהכ` `12`.
- `_read_section` for compliance and the daily trend.
- `_open_show_as_table`, `_read_menu_rows`, `_back_to_report`, `_menu_host`, and `_open_tab_chart`, shared with screens 1–6.
- `שבוע אחרון` confirmed and not clicked.

## Prerequisites

- Portal auth configured (the sanity test opens the live Power BI report).
- Python env with `pytest`, `PyYAML`, and Playwright (already in `requirements.txt`).
- Windows workstation; Chromium driven by the authorities fixture.
- Stay on git branch `main`. Do not switch branches.

## Files you will touch

- `pages/authorities_status/page.py`
  - The `use_header_visual` branch of `_read_tab_section`.
  - A grid under the alerts tab that exposes the distinctive header is read in place.
  - Otherwise `_open_show_as_table(self._open_tab_chart(), tab_name)`, then the split grid in the active report view, then `_back_to_report` in `finally`.
  - The gap iteration of the `else` branch: both gap headers on one grid; reject the institutions grid and the summary cards; log a mismatch.
  - Comments stay English.
- `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` only if the page edit cannot make the current assertions pass.

Leave the golden file, `yaml_screen.py`, `core/`, `_read_section`,
`_read_table_rows`, and the menu helpers as they are.

## Gate

From the repo root, Screen 7 first:

```text
.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
```

Pass means `alerts`, `gap_reasons_breakdown`, and `institutions_analysis`
all match. The report view is back after the alerts read, before the
gap tab is clicked.

Then the other authorities screens:

```text
.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v
```

Those stay green because the shared Show as a table helpers, and the
compliance / daily-trend grid path, were not rewritten.

## If Screen 7 is red

Read the assertion path.

- `התרעות.table_data: header was not visible` means the open view did not expose `מתחילת המלחמה`. The message lists column headers from that view. Use that list. Do not look up `_visuals_under_tab` after returning to the report.
- `הצג כטבלה` was not in the context menu means `_open_show_as_table` already reported the menu items. The helper stays unchanged.
- `פער_מופיע` of `0` on `סיום לימודים` means a rejected grid or the labeled-bar fallback was still read. The message lists the selected column headers and the `סיום לימודים` row.
- The screenshot under `result/runs/<stamp>/authorities_status/screen7/` is the last tab, `נתוני פתיחת מוס"ח`, because the loop ends there. It is not the alerts table and it is not the gap grid.

`tasks.md` in this directory still describes the earlier scope.
Regenerate it with `/speckit-tasks` before implementation.

# Phase 0 Research: Screen 7 Institutions Total and Screen 3 Table Exit

`result/runs/20261210_130755` fails two authorities sanity tests.
Screen 7 asserts
`dashboard.screen_7_educational_institutions.educational_institutions.סך_הכל: ui='0' golden=12`.
Screen 3 asserts
`show_as_table_summary: 'חזרה לדוח' was not visible to leave Show as a table (export_grid=True)`.
Screens 1, 2, 4, 5, and 6 passed. No item is left as NEEDS CLARIFICATION.

## Decision: New spec directory `068-screen7-total-screen3-exit`

- **Decision**: Plan this request in `specs/068-screen7-total-screen3-exit`. Repoint `.specify/feature.json`. Leave the git checkout on `main`. Do not edit spec 066 or spec 067.
- **Rationale**: Setup resolved the pinned feature to `specs/067-screen7-donut-total`. That spec is the earlier miss `ui='100' golden=12`. Its plan is already filled, and `_read_donut_measures` already assigns `סך_הכל` from `_metric_near(blob, 'סה"כ', "digit")` without the callout. The live failure is now `ui='0'`. The same command also covers the Screen 3 exit. Overwriting 067 would erase the percent-miss plan. Overwriting 066 would erase the open-check plan. Both behaviors live in `pages/authorities_status/page.py` and failed in one run, so they are one slice.
- **Alternatives considered**: Fill 067's existing plan (its spec still says the value is `100` and that Screen 3 is out of scope). Fill 066's existing plan (its spec does not mention the institutions total, and its exit sentence is the older wording without `export_grid=`).

## Decision: `סך_הכל` is a status zero from line pairing, not the percent

- **Decision**: Treat `ui='0'` as a count taken from the status row (`מקוון`, `קפסולות`, `סגורים`, or `סיום לימודים`), not as the integer prefix of `100.0%`.
- **Rationale**: Spec 067 is in the page. `_read_donut_measures` (about line 7158) stores `_metric_near` on `סה"כ` and does not call `_donut_callout_number` for that leaf. The callout lookahead already rejects `100.0%`. The screenshot in `result/runs/20261210_130755/authorities_status/screen7/` shows `100.0%` in the donut, `12` above `סה"כ`, `12` above `נפתחו פיזית באופן מלא`, and `0` above each of the four status captions. `_metric_near` (about line 6876) returns `_zipped_metrics` first. That map pairs a run of number lines with the same count of following caption lines and keeps the first pairing. `"0"` is a non-empty string, so a slot that zipped `סה"כ` to the first status zero is returned and `_adjacent_number` never runs. `_adjacent_number` itself returns the next measure line when the previous line is not a pure number, which on this row is also a status `0`. Either path can yield `0` without reading the column whose caption is `סה"כ`.
- **Alternatives considered**: The center percent is `100` again (the assertion text is `0`, and the percent rule from spec 067 is already in `_donut_callout_number`). The summary table's `סה"כ` cell is `0` (that table's `סה"כ` cell is `12`; the zeros are the status columns).

## Decision: The total is the measure in the `סה"כ` column

- **Decision**: For `סך_הכל` only, read the measure node that sits in the same column as the painted `סה"כ` caption inside the donut host. Do not call `_metric_near` for that leaf. Do not change `_zipped_metrics`, `_adjacent_number`, `_measure_text`, or `_donut_callout_number`.
- **Rationale**: The screenshot places `12` above `סה"כ` and the zeros above the other captions. A column is the horizontal span of that caption, with the measure above it. A number that is closer to `מקוון`, `קפסולות`, `סגורים`, `סיום לימודים`, or `נפתחו פיזית באופן מלא` belongs to that caption. A node whose text contains `%` is the center percent, which `_measure_text` already rejects. The card title `מוסדות חינוך` is the heading beside `100.0%`; spec 067 already showed that searching it selects the percent. The summary table lower on the page has another `סה"כ` header. The legend caption is the one outside a grid or table. `_fold_quotes` already treats `"` and `״` as the same mark.
- **Alternatives considered**: Teach `_zipped_metrics` to reorder the run (that helper pairs every donut slice and other screens; a global reorder would move `פירוט` and Screen 4). Skip zeros inside `_metric_near` (a real `סה"כ` of `0` is a valid total, and `פירוט` zeros must stay). Keep `_metric_near` and only ignore a paired `0` when some other number exists (that still depends on line order, which is what assigned the `0`).

## Decision: Zero and grouped totals stay on that column

- **Decision**: Return the column measure as its text. `0` stays `0`. `1,234` and `1 234` stay the whole node text. No measure stays `""`. Do not fall through to a status `0`, to `_donut_callout_number`, or to `100.0%`.
- **Rationale**: `_measure_text` accepts `0` and accepts a grouped integer after commas, spaces, NBSP, and narrow NBSP are removed. The reader should return that node text, not a `\d+` slice. `"0"` is the bug only when it is the neighbor's measure. The assertion in `yaml_screen.py` already strips grouping marks before the integer compare.
- **Alternatives considered**: Parse the total to an int on the page (the other donut leaves return display text). Treat `0` as missing (the status row is already `0`, and a later total can be `0`).

## Decision: `פירוט` and the percent leaf stay

- **Decision**: Leave `אחוז_פתיחה` on `_percent_near_label`. Leave each `פירוט` leaf on `_metric_near`. Do not edit those helpers.
- **Rationale**: The recorded assertion stops at `סך_הכל`, which is the first donut leaf. `אחוז_פתיחה` is the next leaf and is the center percent, which the screenshot still shows as `100.0%`. The five status captions still have their own numbers above them. Widening the shared zipper to fix one totals caption would change every consumer. The Screen 7 compare continues into `פירוט` after this leaf matches. If a later run then shows a shifted slice, that is a new miss. This pass does not pre-edit it.
- **Alternatives considered**: Apply the column read to every `פירוט` leaf now (the user scoped the change to the total, and those leaves are not the failing assertion).

## Decision: `export_grid=True` is the authority table, and the report is already restored

- **Decision**: Treat the Screen 3 failure as an already-closed export. The error's `export_grid=True` MUST NOT be read as `_export_grid_open()`.
- **Rationale**: The traceback is `_read_show_as_table_summary` → `_summary_from_open_export` (about line 5947) → `_back_to_report` (about line 4562). The raise uses `_visible_export_grid()` (about line 4828), which returns the first visible `grid`, `table`, or `treegrid` that has a cell in the report iframe or the host page. Screen 3's normal view always has that authority grid. The screenshot shows `ציון סופי` `100`, the authority row, and the map. It does not show `'חזרה לדוח'` or a second grid. `_export_grid_open()` (about line 5837) is `_non_authority_export_grid()`, which skips the authority box. `_click_back_to_report` (about line 4435) already walks `_export_search_roots()`: the report content frame, every other `page.frames` entry, and the host page. A leave control in `main_frame` or a visual iframe would have been clicked. The control is absent because the export view is gone, not because the search skipped a frame.
- **Alternatives considered**: The button lives only in a frame the click never sees (the click already enumerates `page.frames`; the screenshot has no such control). The open check never succeeded (the raise is the leave sentence after `_summary_from_open_export` passed its open check and read rows). Press Escape to force the report (Escape is already used when a menu is up and the export is not open; pressing it on a still-open export would close the view before a real exit).

## Decision: A bounded all-frame search, then branch on the non-authority grid

- **Decision**: After the existing click misses, wait up to the same 4s bound `_compact_back_visible` already uses, across `_export_search_roots()`. If a compact control appears, click it and require it to go away. If it does not appear and `_export_grid_open()` is true, raise, and let `export_grid=True` mean that non-authority grid. If it does not appear and `_export_grid_open()` is false, return. Do not raise. The summary already stored in `_summary_from_open_export` is still returned.
- **Rationale**: The success path is unchanged: a visible control is pointer-clicked, and a control that stays visible still raises the "stayed visible" sentence. The new branch matches the screenshot. Using `_visible_export_grid()` for the flag is what marked the normal report as `export_grid=True`. Screen 5 calls `_back_to_report` after its own export. Its grid is not the Screen 3 authority table, so a still-open Screen 5 export still raises when the control is missing. An empty summary still raises the existing "no summary row" error after the return. No `sleep`, no `wait_for_timeout`, no `networkidle`.
- **Alternatives considered**: Always return when the click misses (a still-open export would be left up for the next screen). Delete the raise (the still-open case would look like a pass). Keep searching only `_report_frame()` (spec 066 already found the control in nested frames; this pass keeps that walk).

## Decision: The golden files and the test bodies stay

- **Decision**: Do not edit `data/reshuyot/db_sanity.yaml`, the Screen 3 or Screen 7 tests, or `yaml_screen.py`.
- **Rationale**: Golden `סך_הכל` is `12` and golden `אחוז_פתיחה` is `100.0` under `dashboard.screen_7_educational_institutions`. Golden `show_as_table_summary.ציון_סופי` is `100` under `dashboard.screen_3_reference_yaklar`. The screenshots agree with those values. The date and `מדיניות_התגוננות: "חלקית"` are applied before the Screen 7 read.
- **Alternatives considered**: Write golden `סך_הכל: 0` (the legend shows `12`). Skip the Screen 3 summary (the compare is the point of the read).

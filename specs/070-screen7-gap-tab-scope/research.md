# Phase 0 Research: Screen 7 Split Grid and Gap Tab

`התרעות.table_data: header was not visible` with `visuals=` empty is the
alerts miss. `פער_מופיע` `0` on `סיום לימודים` is the gap miss. No item
is left as NEEDS CLARIFICATION.

## Decision: Stay in `070-screen7-gap-tab-scope`

- **Decision**: Revise this directory's plan. Leave `.specify/feature.json` pointed here. Leave the git checkout on `main`. Do not edit spec 069.
- **Rationale**: Both misses are `bottom_tabs_section` children read by `_read_tab_section` on Screen 7. Spec 069 already planned the Screen 5 targets page and the first alerts chart. A new directory would split one method across two active plans.
- **Alternatives considered**: Open spec 071 (same method, same golden block). Re-fill 069 (its success criterion also includes the Screen 5 targets page, which this pass does not touch).

## Decision: The menu stays; the alerts branch reads the open view itself

- **Decision**: Call `_open_show_as_table(self._open_tab_chart(), tab_name)` from the `use_header_visual` branch. Read the split grid in that branch's `try`. Call the existing `_back_to_report` from `finally`. Leave `_open_show_as_table`, `_click_show_table_in_any_frame`, `_read_menu_rows`, `_back_to_report`, `_menu_host`, `_open_tab_chart`, and `_read_open_export_rows` unchanged. Do not call `_read_menu_rows` from this branch.
- **Rationale**: `_open_show_as_table` (about line 4798) is the visual menu: right-click, `Shift+F10`, then the `...` button whose accessible name matches `אפשרויות` or `More options`, then a hover on the visual header. `_click_show_table_in_any_frame` clicks `הצג כטבלה` or `Show as a table`. Screens 1–6 reach this through `_read_menu_rows` (about line 9125) and `extract_visual_as_table`. Rewriting either helper to suit one chart would reopen those screens. `_read_menu_rows` reads `_read_open_export_rows` and then `_back_to_report` in `finally` before the caller can resolve the split grid. `_open_tab_chart` (about line 3519) returns the lowest visible `visualContainer` that is not already a grid and is at least 280 by 160. `_menu_host` (about line 9104) returns the first visible grid, which is the compliance or daily-trend stand-in.
- **Alternatives considered**: Keep calling `_read_menu_rows` (the view closes before the split grid is located, which is the current `visuals=` miss). A new `...`-only clicker on the alerts branch (a second menu). Editing `_read_open_export_rows` (Screen 3's summary path uses it). Passing `_menu_host()` (that host is not the alerts chart).

## Decision: The split grid is in the active report view, not under the tab title

- **Decision**: While `< חזרה לדוח` is visible, search the roots `_export_search_roots` already uses (content frame, every other frame, then the host page) for a visible `grid`, `table`, or `treegrid` whose headers expose the distinctive measure. Do not call `_visuals_under_tab` or `_describe_tab_visuals` for that view. A grid already under the tab, found before the menu opens, is still read with `_read_header_rows` and the menu stays closed.
- **Rationale**: `_visuals_under_tab` (about line 8454) ranks `visualContainer` nodes under the tab control's box inside `_report_frame()`. Show as a table replaces that layout with the chart plus a data table and the back control. The tab title is not an anchor in that view, so the list is empty and the raise prints `visuals=`. `_read_open_export_rows` (about line 6106) only walks `_report_frame()` and `self.page`. `_export_search_roots` (about line 4498) is the walk that already finds `< חזרה לדוח`, including a leading `<` stripped by `_back_label_text`. The split table is in that view. `_distinctive_headers` (about line 8690) drops `רשות` and the null leaf, so the wanted header is the fold of `מתחילת_המלחמה`. `_grid_matches_distinctive` is the match. `_read_header_rows` is the reader when the grid is a locator. The painted cell `5,434` matches golden `5434` because `yaml_screen._plain` and `_measure_text` strip commas. The page does not rewrite the number.
- **Alternatives considered**: Keep the under-tab search after returning to the report (the split table is gone, and the diagnostic is the empty `visuals=` string). Treat the report frame alone as the view (the back control search already had to look wider). Hardcode `מטה יהודה` or `5434` when the header is missing (that hides a wrong grid).

## Decision: Return to the report only after the read

- **Decision**: Structure the alerts open-view read as `try` / `finally`. Extraction finishes, or the header raise is built from headers collected inside the `try`, before `finally` calls `_back_to_report`.
- **Rationale**: The user required the return after extraction. `_read_menu_rows` already has `try` / `finally`, but the `finally` runs before `_read_tab_section` looks for the grid, and the later diagnostic calls `_describe_tab_visuals`, which is empty. Collecting headers inside the open view is the inventory that replaces `visuals=`. `_open_show_as_table` still raises with the menu items when `הצג כטבלה` itself is missing. That raise stays, and `finally` still leaves the view when the menu had opened.
- **Alternatives considered**: Return first and read the restored chart (the column is not on the bar chart). Log the inventory only after `_back_to_report` (the split headers are gone). Skip `finally` when the read fails (the next tab, `פילוח סיבות לפערי פתיחה`, would open on top of the export view).

## Decision: The time-range buttons stay a filter, not a menu

- **Decision**: Keep `_click_named` for `spec["time_range_filter"]`. Keep `_confirm_label` for `secondary_time_range`. Do not use either button as the Show as a table control.
- **Rationale**: The golden rows are the `מתחילת המלחמה` column. `שבוע אחרון` is a second caption on the same tab. Clicking it would change the range the golden file asserts.
- **Alternatives considered**: Drop the `מתחילת המלחמה` click and read the default range. Click both ranges.

## Decision: The gap `0` is another grid or the labeled-bar fallback

- **Decision**: In the `else` branch, during the `פילוח סיבות לפערי פתיחה` iteration and before the loop clicks `נתוני פתיחת מוס"ח`, accept a grid only when that same grid shows both `פער` and `פער_מופיע`. Reject a grid with zero column headers, a grid whose headers are the institutions set (`סה"כ` and the status columns, including a visible `12` without the gap pair), and a summary card (`כל הרשויות`, `שינוי מגמה חיובי`) that has no such column headers. Do not call `_read_labeled_bars` to fill `פער_מופיע` for this tab. Do not call `_read_menu_rows(self._menu_host())` for a host that fails the gap header pair.
- **Rationale**: YAML order is already alerts, then gap, then institutions, so the gap read is already before the institutions click. The institutions visual and the lower cards are still in the frame. `_active_tab_root` and `_covering_grid_below_tab` can miss the gap matrix. The empty-details path (about line 10790) then opens Show as a table on `_menu_host()`, the first visible grid, or `_read_labeled_bars` (about line 10582) appends `"0"` for a Hebrew label with no number. That manufactured `0` is the golden miss on `סיום לימודים`. The other eight gap rows stay `0` only when that is the cell in the accepted grid. Institutions analysis uses the same branch after its own click, with its own headers, so the institutions grid is accepted then and rejected while the gap tab is active.
- **Alternatives considered**: Freeze the `else` branch (the previous plan; the user now requires the gap read). Change `_grid_for_headers` for every caller (compliance and the daily trend match on one header). Hardcode `פער_מופיע` `1` for `סיום לימודים` (the digit has to be the cell). A title deny-list in `core/` (those titles are this report's).

## Decision: A gap mismatch names the grid that was selected

- **Decision**: When the selected grid does not show the gap pair, or the `סיום לימודים` row was read from a rejected grid, the failure includes that grid's column headers and the values on the `סיום לימודים` row. The identity string is only in that diagnostic. It is not written into the measure.
- **Rationale**: The current failure is a compared `0`, which does not say whether the reader saw the institutions `סה"כ` `12`, an empty header list, or a card. The next run needs those texts. The diagnostic does not click.
- **Alternatives considered**: Log only to stdout (the pytest assertion is the artifact the next run reads). Omit the row and keep only headers (the user asked for the `סיום לימודים` values).

## Decision: Golden values stay in the YAML

- **Decision**: Do not edit `data/reshuyot/db_sanity.yaml` or `yaml_screen.py`. Edit `test_screen7_sanity.py` only when the page change cannot make the current three-block comparison pass. New comments in the page are English.
- **Rationale**: The test already compares `alerts`, `gap_reasons_breakdown`, and `institutions_analysis`. The page does not load the YAML. `_align_record` maps export headers onto schema keys.
- **Alternatives considered**: Assert only the first alerts row in a new test. Put the golden authority in the page as a sanity check.

## Decision: Screen 7 first, then screens 1–6

- **Decision**: The implementation gate is `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`. All three bottom-tab blocks must pass. After that, run `test_screen1_sanity.py` through `test_screen6_sanity.py` with the same marker. Fleet smoke is not a gate.
- **Rationale**: Screen 7 is the only test that reads these three tabs. Screens 1–6 are the regression for the shared menu helpers and for `_read_section`. `navigate` on `ReportShell` is unchanged, so principle III's fleet suite is outside this slice.
- **Alternatives considered**: Run the whole authorities directory before Screen 7 is green. Require fleet smoke (Layer 0 and the fleet page are not edited).

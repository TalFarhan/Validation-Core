# Phase 0 Research: Screen 3 Back to Report After Show as a Table

`test_authorities_screen3_matches_golden` fails inside
`read_screen_3_metrics` while building `show_as_table_summary`. The
assertion text is
`show_as_table_summary: 'חזרה לדוח' was not visible after Show as a table`.
The failure screenshot is Screen 3 in normal report view. No item is
left as NEEDS CLARIFICATION.

## Decision: New spec directory `066-screen3-table-back`

- **Decision**: Plan this request in `specs/066-screen3-table-back`. Repoint `.specify/feature.json`. Leave the git checkout on `main`.
- **Rationale**: Setup resolved the pinned feature to `specs/065-portal-shell-sanity`. That spec is the portal shell sanity test. Its plan already exists. This command asks for the Screen 3 Show-as-a-table exit. Overwriting 065 would erase a different slice.
- **Alternatives considered**: Fill 065's existing plan (contradicts its portal spec). Extend 059 in place (that slice is the Screen 3 golden block and is already planned; this failure is a later open/exit bug).

## Decision: The shared sentence hides a missed open

- **Decision**: Treat the failure as an unconfirmed Show-as-a-table view reported with the exit sentence. Split the two errors. Call `_back_to_report` only after the view is confirmed.
- **Rationale**: Both raises use the same text. `_summary_from_open_export` (about line 5751) raises it when `_export_back_visible(self.timeout)` is false, before `_back_to_report("show_as_table_summary")` at about line 5759. `_back_to_report` (about line 4463) raises it when `_click_back_to_report` returns false. The screenshot shows the normal report, so the leave control is not painted at the assertion. That is an open failure when the summary helper raises, and an exit failure only when a confirmed view then loses the control. The current text cannot say which one happened.
- **Alternatives considered**: Keep one sentence and only lengthen the wait (the page is already in normal view; a longer wait still does not find the control). Change the golden summary to skip the field (hides the anchor the test exists to check).

## Decision: The open check and the gone-wait do not use the click's frames

- **Decision**: Confirm the open, click Back to report, and wait until it is gone on the same roots: the report iframe from `_report_frame()`, every other `page.frames` entry, and the host page.
- **Rationale**: `_export_back_visible` (about line 5686) waits on `_report_frame().get_by_text(...)`. `_report_frame` in `core/portal/page.py` (about line 160) is a `FrameLocator` for `main iframe` or the first `iframe`. That locator does not search nested frames. `_click_back_to_report` (about line 4371) already walks `page.frames` and the host page, then runs a DOM scan per frame. `_back_button_gone` (about line 4435) runs its script only in `_report_content_frame()` (`main iframe`). A control in a nested visual frame fails the open check. A control found in a nested frame can also look already gone because the parent document does not contain it. The host page is the third place the click already looks and the open check does not.
- **Alternatives considered**: Search only the report iframe and ignore nested frames (that is the check that misses the control the click can already see). Move the walk into `ReportShell` (Layer 0 would learn this report's export labels, and fleet smoke would become a gate).

## Decision: A compact control, or an export grid, confirms the view

- **Decision**: The view is open when a visible node matches `חזרה לדוח` or `Back to report` after bidi marks and a leading `<` are stripped, the plain text is at most 32 characters, and the box is at least 8×8 and within the pointer-click limits (width at most 360, height at most 48), or when a visible export grid or table is on screen and it is not the Screen 3 authority grid `_screen3_authority_grid` already returned. The back control is the preferred signal. The grid is the fallback.
- **Rationale**: `_click_back_via_pointer` (about line 4332) already rejects a box wider than 360 or taller than 48, and the DOM scan rejects text longer than 32. `_back_button_pattern` (about line 4328) is `חזרה\s*לדוח|Back to report`. Playwright's text search does not strip bidi marks; the DOM scan does. A menu row or a help paragraph that contains the words must not count as the leave control, or a closed menu would look like an open view. The authority grid is on the normal report, so it cannot by itself prove Show as a table opened. The user asked for `'חזרה לדוח'` or the table summary grid.
- **Alternatives considered**: Any `get_by_text` hit (a parent with a long accessible name matches and the pointer click then rejects it, which is the false "visible" that becomes "not visible" one step later). Require the grid and ignore the button (the button is the signal the failure names). Treat the authority table as the export grid (it is already visible in the screenshot's normal view).

## Decision: Short bounds, and Escape only before the view is open

- **Decision**: The Screen 3 summary open check uses the bounds `_probe_show_table` already uses: 8000 ms after `_click_show_table_menuitem`, 4000 ms after `_click_show_table_in_any_frame`. It does not pass `self.timeout`. Click fallbacks stay at 2000 / 2500 / 4000 ms. One Escape runs only while the view is not confirmed (the probe already Escapes between missed points). After the back control or the export grid is visible, do not press Escape.
- **Rationale**: `self.timeout` follows `TIMEOUT_STEPS_MS` (default steps include 20000). Waiting that long for a control the screenshot shows is absent does not open the view. Escape after a successful menu click can dismiss the export the next line needs to read. `_click_show_table_menuitem` already returns true only after `_export_back_visible(8000)`. Once that helper searches every frame, the probe and the summary helper agree.
- **Alternatives considered**: Add `wait_for_timeout` or `networkidle` (forbidden, and they do not prove the control exists). Escape whenever a menu role is visible, including after the export opens (the export chrome can sit near a menu role and the key would close the view).

## Decision: Exit wording, and the Screen 5 caller stays

- **Decision**: `_back_to_report(name)` still clicks a confirmed control. If none is found it raises `{name}: 'חזרה לדוח' was not visible to leave Show as a table` and includes whether an export grid remains. If the control stays, it keeps `{name}: 'חזרה לדוח' stayed visible after Show as a table`. `_read_menu_rows` and `_read_wide_menu_rows` keep calling it in `finally` after their own open check. Their row reads and Screen 5's `view_mode` check are not retuned.
- **Rationale**: Screen 5's block sets `view_mode: "הצג טבלה"` and reads `show_as_table_summary` through `_read_wide_menu_rows` (about line 8006), which calls `_back_to_report`. `extract_visual_as_table` (about line 4708) does too, after it has waited for a grid cell. Widening the search must still click when the control is there. Changing the absent-control sentence is safe because those callers only see it on failure. Screen 5 is the regression command. Screen 2 is extra only if the click-success path breaks.
- **Alternatives considered**: A Screen 3-only exit that leaves `_back_to_report` unchanged (the gone-wait would still look at one frame, so a nested control would still be "stuck" or "already gone"). Skip Screen 5 (the shared helper is on its path).

## Decision: The golden summary and the other Screen 3 readers stay

- **Decision**: Do not edit `data/reshuyot/db_sanity.yaml`, `test_screen3_sanity.py`, or `_summary_mapping`. `read_screen_3_metrics` still returns `date`, `filters`, `table_data`, then `show_as_table_summary`.
- **Rationale**: The golden summary is `ציון_סופי: 100` under `dashboard.screen_3_reference_yaklar`. `_summary_mapping` (about line 173) already picks the totals row with no `רשות` value. The failure happens before that compare. `table_data` is the authority grid and is read before the export. `screen_3_section_visible("show_as_table_summary")` only checks the screen-ready locator; the test uses it to decide whether the anchor was checked. Leaving it avoids hiding the anchor when the screen itself is up.
- **Alternatives considered**: Write a new summary into the YAML from a normal-view screenshot (the export was not open, so those cells are not the summary). Hardcode `100` (the golden file is the expected value). Change the test to skip `show_as_table_summary` (the anchor is required).

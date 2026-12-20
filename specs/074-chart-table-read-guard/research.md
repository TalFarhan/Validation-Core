# Research: Chart Show-as-a-Table Read Guard

## Decision: New spec directory, same checkout

**Decision**: Plan this request as `specs/074-chart-table-read-guard`. Leave `specs/073-marsal-filter-dropdown` as it is. Do not switch off `test/rescue-dashborad`.

**Rationale**: Feature.json was pinned to the Marsal district dropdown, which already has a plan. The input is `VisualTable.read_rows` and `final_resilience_score`. Those paths are `core/components/visual_table.py` and `pages/hosen_status/page.py`, not `pages/marsal/page.py`.

**Alternatives considered**: Rewriting spec 073 would drop the Marsal plan. Planning against 073 would describe the wrong page. A branch rename is outside this command.

## Decision: The empty title is the Hosen catch, not `read_rows`

**Decision**: Treat `graphs.final_resilience_score.title: ui=''` as `_read_chart` catching `AssertionError` and `_read_final_score_chart` returning `{"title": "", "legend": "", "data": []}`. `read_rows` already re-raises.

**Rationale**: `read_rows` sets `error` and raises it after `finally`. The Hosen loop retries `read_rows(host)` and then `continue`s. The Screen 3 test compares that empty title to `ציון חוסן סופי - שבועיים אחרונים בטווח המסונן` in `data/hosen/db_sanity.yaml`. The click cause never reaches the assertion.

**Alternatives considered**: Changing only the test message would still hide the failed step. Returning a sentinel string from `read_rows` would break callers that expect `list[dict[str, str]]`.

## Decision: Bounds check in Layer 2, plot choice on the page

**Decision**: `target_within_bounds` lives in `visual_table.py`. `read_rows` takes an optional `bounds` locator and defaults it to `container`. Hosen passes the chart host. `_plot_click_target` only considers `svg` and `canvas` elements inside that host.

**Rationale**: Constitution II forbids the final-score title in `core/`. Constitution VII puts the generic click contract in the visual reader. The document-wide plot search is Hosen-specific and can select a neighbor whose top is within 280px of the title (`dy` from `-30` to `280`, horizontal overlap of 40px). Containing the target box in the host box rejects that neighbor. Defaulting `bounds` to the container keeps `read_chart_segments(chart_section)` valid. Fleet's `chart_section` is already documented as one visual with no sibling charts.

**Alternatives considered**: Always requiring `bounds` would edit every caller. Checking only on the Hosen page would leave `force=True` in the shared reader, so the next report can still click through an overlap. Searching the whole document and then filtering by box still walks other charts' plots.

## Decision: Slack of 8px, positive area required

**Decision**: The target box must have width and height greater than 0, and each edge must lie inside the bounds box expanded by 8px.

**Rationale**: Power BI plot nodes sit on the visual's inner edge. A strict contain test fails on a 1px border. 8px covers that border and subpixel rounding. It does not cover the next chart, which starts below the host. A zero box is not a clickable plot.

**Alternatives considered**: Center-point-only allows a large overlapping `svg` whose center falls inside a small host while the rest covers the neighbor. A 280px vertical window is the current bug. No slack rejects legitimate edge-aligned plots.

## Decision: Drop `force=True` on this right-click

**Decision**: After the box check, call `click(button="right")` with Playwright's actionability checks. Do not pass `force=True`.

**Rationale**: `force=True` skips visibility, stability, and hit testing. That is how a right-click lands on an overlapping node. The user asked for a visible target inside the intended visual. If an overlay intercepts the center, the Playwright message is the cause on `right_click_target` or the click itself. Fleet smoke guards the shared path.

**Alternatives considered**: Keep `force=True` after the box check. The point can still hit a transparent overlay that belongs to another visual stacked on the same rectangle. Retrying a different point in the visual is a second policy and is not in this slice.

## Decision: Confirm the menu item, then confirm a grid, then read

**Decision**: Four steps, in order: `right_click_target`, `context_menu`, `show_as_table_click`, `read_grid`. Click `הצג כטבלה` or `Show as a table` only when that item is visible and enabled. Collect rows only after a `grid`, `table`, or `treegrid` is present and the current data-cell wait passes. Confirm the click by the item hiding or by Back to report / the grid becoming visible.

**Rationale**: Today's `_click_show_as_table` waits for visible and clicks, then later waits for the back button. A click that does not change the page spends the rest of the timeout inside grid polling and raises `has no accessible table` without saying the click was not confirmed. Enabled plus visible is the actionable check the request asks for before the click. Scroll down stays inside `read_grid`, because a virtualized body paints cells after that button.

**Alternatives considered**: Clicking any visible item without `to_be_enabled` repeats a disabled command. Treating the first empty poll as `read_grid` failure races the virtualized body. Adding `הצג טבלה` is a different label and is out of this request.

## Decision: Log and raise; empty rows only after a confirmed grid

**Decision**: `logging.getLogger(__name__)` logs the step, locator, box, and cause at ERROR. `read_rows` raises `AssertionError` from that cause using `format_read_failure`. It does not return `[]` for those failures. `[]` remains allowed when the grid check passed and collection found no data rows. Hosen does not catch that error for a visible chart. The empty title dict remains only when the title node is absent.

**Rationale**: The project already uses the standard logging library (`conftest.py`). There is no logger in `visual_table.py` today. Pytest shows the exception even when log output is filtered, so the same facts must be in the message. Escape in `_dismiss_menu` stays a cleanup. Its `Error` must not replace the step error. Public inquiries and any other page that catches `AssertionError` are left alone so this slice does not change their product result. They still receive the richer error if they stop catching.

**Alternatives considered**: Returning `""` from `read_rows` contradicts the list contract and is the bug being removed. Logging without re-raising still lets `_read_chart` store `title: ""`. A new exception type would miss `except AssertionError` sites that should keep working, and would not help Hosen once that catch is removed. A report-portal-only logger would skip runs that do not load the plugin.

## Decision: Tests

**Decision**: Unit-test the pure helpers with no browser. Gate the live behavior with Hosen Screen 3 and fleet smoke. Do not add a Playwright unit double for the menu.

**Rationale**: `tests/unit/test_visual_table_rows.py` already tests the mapper without a browser. Bounding boxes are plain dicts. The menu and grid need the portal; Screen 3 is the named visual and fleet smoke is the constitution gate for a Layer 2 click change. No `update-agent-context` script exists. The plan marker in `.cursor/rules/specify-rules.mdc` is the agent update.

**Alternatives considered**: A fake `Page` large enough to simulate menus would duplicate Playwright and would not prove the Hosen host query. Skipping fleet smoke violates Constitution III because `force=True` is removed on a path fleet uses.

# Research: Load Budget and Interaction Guard

## Decision: New spec directory, same checkout

**Decision**: Plan this request as `specs/075-load-timeout-dom-guard`. Leave `specs/074-chart-table-read-guard` as it is. Do not switch off `test/rescue-dashborad`.

**Rationale**: Feature.json was pinned to the chart show-as-table guard, which already has a plan, tasks, and an implementation. The new input adds a load-only timeout and the overlay, date-field, and empty-title failures that showed up after that implementation. Those are a separate slice.

**Alternatives considered**: Rewriting spec 074 would drop the record of the bounds check and the step names this slice still uses. Planning against 074 would describe work that is already implemented and would hide the load-budget constraint. A branch rename is outside this command.

## Decision: 120 second load budget, 30 second action budget

**Decision**: Add `settings.LOAD_TIMEOUT_MS`, default 120000, set from `LOAD_TIMEOUT_MS`. Keep `DEFAULT_TIMEOUT` at 30000. Set the session context navigation timeout to the load budget. Pass the load budget explicitly to catalog ready, omitted-timeout iframe waits, report-ready expects, SSO popup load, and the portal render wait. Leave click, fill, menu, date Enter, and grid timeouts on `DEFAULT_TIMEOUT`.

**Rationale**: `.env` sets `DEFAULT_TIMEOUT=30000`. `conftest.py` applies that with `set_default_timeout` and does not set a navigation timeout, so `page.goto` dies at 30 seconds. `_open_all_products_catalog` then waits for the search box with `min(self.timeout, 20000)` after the catalog URL, so the catalog ready step is shorter than the action budget. Recent runs stopped there while the host still answered. `pages/portal/portal_page.py` already waits 90000 ms for the first report paint, and several domain pages set `self.timeout = 120_000` for every action on that page. 120000 matches that observed paint budget without copying the "every action waits two minutes" pattern. `LoadTimeoutError` already tells a load miss from a data bug.

**Alternatives considered**: Raising `DEFAULT_TIMEOUT` would also lengthen a blocked overlay click and a detached date field, which is the blind timeout the request forbids. Raising only Hosen `self.timeout` would miss the catalog `page.goto`, because that timeout is the context default. Raising `DASHBOARD_LOAD_SLA_MS` would turn a slow link into a passing fleet performance check. Keeping the hardcoded 90000 next to a new setting would leave two load policies.

## Decision: Short probes stay short

**Decision**: Calls that already pass 400, 1000, 1500, or 3000 milliseconds stay on those values. `reload_and_measure_ready_ms` keeps its 400 ms polls. The fleet SLA comparison stays `elapsed_ms <= DASHBOARD_LOAD_SLA_MS`.

**Rationale**: `_dashboard_ready` uses a 3 second iframe probe and a 5 second ready probe to decide whether the report is already open. Lengthening those probes makes every navigation wait the full load budget before it tries catalog search. The SLA helper uses short polls so the measured duration is the paint time. Its give-up can extend to the load budget so a slow paint is recorded and then failed against the 30 second SLA, instead of aborting inside a poll that was never the budget.

**Alternatives considered**: One timeout for every `expect` in `ReportShell` would turn "is the dashboard already open?" into a two-minute wait. Removing the SLA assert would hide the slow link inside a green smoke run.

## Decision: Overlay workaround does not click a chart mark

**Decision**: Classify each sample with `click_point_action`. A clear point is an unforced right-click. A hit whose box is inside the target and whose label contains `tooltip-overlay` is the only cover that may be clicked, including `force=True` at that point after a dismiss-and-reprobe. A child mark (`kind == "child"`) and an outside hit are not clicked. The following menu must contain exact `הצג כטבלה` or `Show as a table` or the step is `context_menu`.

**Rationale**: Spec 074 removed `force=True`. Live Screen 3 then timed out on `svg.tileSVG` because `rect.tooltip-overlay` sits on the svg and intercepts the pointer. A later patch force-clicked the target center, and Screen 2 opened the series without the date filter because the hit was a chart line (`path` / interactivity line), not the visual body. Force-clicking the top band still lands on a mark when that band is a line, because `force=True` skips hit testing. The menu item can still say "show as a table" after the visual has already been filtered. The safe proof is both: the pointer target is the visual or its in-bounds overlay, and the menu item is the exact label. Samples stay inside the target box the page already placed below the title.

**Alternatives considered**: Never using `force=True` leaves the overlay click at the action timeout and reports `right_click_target`, but it does not open the chart the request still needs to read. Always force-clicking the host center is the Screen 2 regression. A longer click timeout does not move the pointer off the line. Scanning the document for another `svg` is the neighbor-chart bug spec 074 closed.

## Decision: One re-resolve, then the named error

**Decision**: The date fill resolves the textbox before click, fill, and Enter. On timeout or detach, it resolves once more and asserts the value on a fresh locator. The grid path requires an attached `grid`, `table`, or `treegrid` before `_collect_rows`, and resolves once more if that node detaches. The second failure raises. Neither path reads `LOAD_TIMEOUT_MS`.

**Rationale**: Screen 3 types the start date and then `Enter` waits on a node Power BI replaced while the calendar committed. The current retry can press keyboard Enter and then `expect` the original locator. A grid that disappears mid-read has the same shape. One fresh lookup fixes the replace. A second miss is the DOM bug and must name `read_grid` or the date label, not return `""` or `[]`.

**Alternatives considered**: Catching the error and continuing the test leaves the next filter on the wrong date. Waiting the load budget for Enter treats a replaced input as a slow network. A generic retry helper in `BasePage` would be a new shared API the constitution does not ask for. The date labels stay on the Hosen page, and the grid re-query stays inside `VisualTable`, which already owns the grid.

## Decision: Load failures and chart failures stay different types

**Decision**: Timeouts from `page.goto`, catalog ready, session popup load, and report ready raise `LoadTimeoutError` (`[LOAD_TIMEOUT]`). Target, overlay, menu, click, and grid failures stay `AssertionError` from `format_read_failure`, with steps `right_click_target`, `context_menu`, `show_as_table_click`, and `read_grid`. A visible Hosen chart does not return `title: ""`.

**Rationale**: The empty title is how a failed open becomes `graphs.final_resilience_score.title: ui=''` and drops the cause. A catalog `TimeoutError` in the same run is a different cause. The pytest summary has to show which one happened so the next edit does not lengthen a click to "fix" a slow catalog, or the reverse.

**Alternatives considered**: Letting raw Playwright `TimeoutError` escape from `navigate` makes load and click timeouts look the same in the report. Returning a sentinel title from the page would still satisfy a golden compare with the wrong value. Editing the golden file is forbidden.

## Decision: What this slice does not change

**Decision**: Do not edit spec 074, the Hosen golden YAML, the fleet SLA number, or the pages that already set a 120 second page timeout. Do not add warehouse SQL. Do not switch branches.

**Rationale**: Those pages chose a long page timeout for their own flows. Folding them onto the new setting would change every click on credit, status picture, and population in a slice that is about portal load and the Hosen chart interaction. The golden file is the oracle for Screen 2 and Screen 3, not an output.

**Alternatives considered**: Migrating every `self.timeout = 120_000` onto `LOAD_TIMEOUT_MS` looks consistent and would lengthen clicks that this request says must stay short.

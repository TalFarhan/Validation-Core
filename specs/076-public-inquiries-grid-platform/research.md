# Research: Public Inquiries Grid Wait and Platform Visual

## 1. Grid paint wait

**Decision**: Keep the wait on `PublicInquiriesPage._poll_grid_data`. Implement it as a deadline loop that calls `Locator.evaluate` with the current cell predicate. Each pass uses the locator again. A timeout, a Playwright error, or a detached node returns after 4000 ms without raising. Header-only stays header-only.

**Rationale**: Run `result/runs/20261217_193751` fails Screen 2 (`read_investigation_rows`) and Screen 4 (`read_feedback_rows`) at `node.wait_for_function` with `AttributeError: 'Locator' object has no attribute 'wait_for_function'`. Playwright on this project exposes `wait_for_function` on `Page` and `Frame`. `pages/public_inquiries/page.py` already records that `FrameLocator` has neither `evaluate` nor `wait_for_function`, and `_poll_body_script` waits by evaluating a script on `frame.locator("body")`. `_report_frame()` returns a `FrameLocator` when `content_frame` is missing. The grid host passed into `_poll_grid_data` is a `Locator` in both call sites (`_read_grid` and the Show-as-a-table export). `Locator.evaluate` re-resolves the locator, so a grid Power BI replaces is the node inspected on the next pass. An element handle passed to `Page.wait_for_function` would keep the detached node.

**Alternatives considered**:

- `Page.wait_for_function` / `Frame.wait_for_function` with an element handle. Rejected because the handle does not follow a replaced grid, which is the failure mode the request names.
- `virtual_grid._wait_for_paint`. It waits for two animation frames and then returns. It does not look for a data cell. It is private and runs inside `collect_virtualized_rows` for every report that scrolls a grid. Changing it would change fleet and Hosen scroll timing.
- `VisualTable._expect_data_cell`. It runs after Show as a table and raises when no cell appears. `_poll_grid_data` is the best-effort paint check that decides whether the on-canvas grid is ready. A raise would turn a header-only Screen 4 into a hard failure before the empty-table path.
- A new `core/` helper with one caller. Constitution VII limits new generic APIs. No second report shares this best-effort predicate.

## 2. Platform visual versus the message chart

**Decision**: Choose the chart host on `PublicInquiriesPage` with a pure `chart_host_matches` decision. The displayed title comes from the existing `displayed_title_text` helper. A host whose body contains another chart title is skipped, including when `inner_text` cannot be read. The accepted host is passed to the existing `VisualTable.read_rows`. `Chart.read` and `Chart._container` stay unchanged.

**Rationale**: The same run stored `platforms_breakdown` as `במידה רבה` 92 / 55%, `במידה בינונית` 14 / 8%, `במידה מועטה` 62 / 37%. `data/hasbara/db_sanity.yaml` assigns those three rows to `message_reception` and assigns `מוקד טלפוני` 129 / 76.79% to `platforms_breakdown`. The warning named `פילוח פלטפורמות` on the first `visualContainerHost` that `has-text` matches, covered by `rect.clearCatcher`. `filter(has_text=...)` matches ancestors. `_chart_visual_container` returns the smallest host and, when that host fails the other-chart check, falls through to `_smallest_chart_host` (which does not apply the check) or back to the original ancestor. `_hosts_another_chart` returns false when `inner_text` throws, so a parent is treated as a single chart. `displayed_title_text` already reads the heading, the visual-title node, or the accessible name of one container and is report-agnostic. `Chart._container` returns the first `visualContainerHost` ancestor of the title text, which is the parent shape this bug reads. `Chart.read` returns category order and mark values, not the `count` and `percentage` columns the golden comparison uses. `VisualTable.read_rows` is the reader the page already uses for those columns. The clear-catcher click stays inside `VisualTable`; the page stops handing it a parent that also contains the message chart.

**Alternatives considered**:

- Switching platform extraction to `Chart.read`. Rejected because the golden rows need count and percentage, and `_container` selects the outer host.
- Changing `VisualTable` so a `clearCatcher` hit is always rejected. Rejected because spec 075 allows an in-bounds clear-catcher click for every report. The public inquiries failure is the host, which is large enough to contain the neighbor.
- Filtering rating labels out of `platforms_breakdown` after the read. Rejected because that would hide a wrong visual and would special-case `במידה רבה` on one chart.
- Editing `data/hasbara/db_sanity.yaml` to the rating labels. Rejected because those labels already belong to `message_reception`, and the platform golden rows name `מוקד טלפוני`.

## 3. Regression scope

**Decision**: Do not edit `core/`, other page objects, or the golden file. Run the public inquiries unit tests plus the existing visual-table and scope-host unit tests. Run `pytest tests/sanity/public_inquiries_dashboard/ -m sanity` when a portal session is available. Require `tests/ui/fleet_dashboard/` only if an implementation change touches `core/` or a shared navigation surface.

**Rationale**: Constitution III requires fleet smoke after a Layer 0, Layer 2, or navigation-surface change. This design uses Layer 2 helpers without modifying them. Callers of `read_rows`, `collect_virtualized_rows`, `displayed_title_text`, and `Chart.read` keep their current behavior because those functions are not edited. The unit tests that lock `VisualTable` and `scope_host` are the regression check for that claim.

**Alternatives considered**:

- Running every dashboard sanity file in this slice. Rejected as the gate. Those files need a portal session and do not import the edited method. The shared-helper unit tests cover the modules this page calls.
- Skipping the visual-table unit tests because `core/` is untouched. Rejected because the request asks for a check of callers of the shared helpers, and those tests are the offline check.

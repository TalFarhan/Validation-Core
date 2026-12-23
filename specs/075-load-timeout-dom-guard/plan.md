# Implementation Plan: Load Budget and Interaction Guard

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `075-load-timeout-dom-guard`) | **Date**: 2026-12-17 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/075-load-timeout-dom-guard/spec.md`, plus the `/speckit-plan` request to extend only page, session, and report-load waits for a slow home connection, and to fix target bounds, overlays, replaced controls, and silent empty charts.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/074-chart-table-read-guard`. That slice already has a plan and an implementation. This command's input is the load-budget split and the interaction failures that remained after that slice. Planning created `specs/075-load-timeout-dom-guard/` and repointed `feature.json` here. Spec 074 is not edited. Planning does not switch the git checkout.

## Summary

Catalog and report navigation stop on the 30 second action budget. After a catalog URL navigation, the search box is only waited on for 20 seconds. Those are load waits. Click, menu, date Enter, and grid reads are not. Raising `DEFAULT_TIMEOUT` or `BasePage.timeout` would also give a blocked `rect.tooltip-overlay` or a detached date field two minutes to look like a slow link.

`settings.LOAD_TIMEOUT_MS` defaults to 120000. The session context sets that as the Playwright navigation timeout and leaves the action timeout at `DEFAULT_TIMEOUT` (30000 in `.env`). `ReportShell` uses the load budget for catalog ready, iframe load, report ready, and SSO popup load. Short "already open?" probes stay short. `DASHBOARD_LOAD_SLA_MS` stays 30000.

In parallel, `VisualTable` keeps choosing a target inside the caller bounds. A chart mark under the pointer is not clicked. An in-bounds `tooltip-overlay` may be worked around, and the menu must then show exact `הצג כטבלה` or `Show as a table` before that item is clicked. Hosen still picks the plot from the chart host, below the title. A date textbox or grid that is replaced is resolved again. A visible chart that fails is logged and raised with the step, the selector, and the cause. A navigation timeout is a `LoadTimeoutError`, not a chart step.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API already used by `ReportShell`, `VisualTable`, and `HosenPage`. No new package.

**Primary Dependencies**: `context.set_default_navigation_timeout` for `page.goto`. Existing `context.set_default_timeout` for actions. Playwright `expect` and `Locator.wait_for` with an explicit timeout on load steps. `LoadTimeoutError` in `core/errors.py`. `elementFromPoint` hit probe already in `VisualTable`. Standard-library `logging`.

**Storage**: N/A. `data/hosen/db_sanity.yaml` is not edited. No SQL.

**Testing**:

- Unit: `.\venv\Scripts\python.exe -m pytest tests/unit/test_load_budget.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py -q`
- Hosen gates, when a portal session is available: `.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard/test_screen2_sanity.py tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v`
- Portal load, when a portal session is available: `.\venv\Scripts\python.exe -m pytest tests/sanity/test_portal_navigation.py -m sanity -v`
- Constitution III: `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q`
- A `page.goto`, catalog, session, or report-ready timeout fails as `[LOAD_TIMEOUT]`. A missed visual fails as `right_click_target`, `context_menu`, `show_as_table_click`, or `read_grid` and names the selector and the cause. It does not assert `title: ""`.
- Marker `sanity` applies to the Hosen and portal tests. Fleet smoke has no `sanity` filter. A live load failure is reported as environment and is not patched by lengthening a click.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing session fixture.

**Project Type**: Internal validation framework. Layer 0 `core/portal/page.py`. Session fixture in root `conftest.py`. Layer 2 `core/components/visual_table.py`. Domain page `pages/hosen_status/page.py`. Portal shell page `pages/portal/portal_page.py` only for its report-render wait.

**Performance Goals**: Load steps may wait up to 120 seconds. Action steps stay on 30 seconds (`DEFAULT_TIMEOUT`). No `sleep`, no new `wait_for_timeout`, no `networkidle`. The fleet SLA remains 30 seconds.

**Constraints**:

- Add `LOAD_TIMEOUT_MS`. Do not change `DEFAULT_TIMEOUT` or `DASHBOARD_LOAD_SLA_MS`.
- Do not assign `BasePage.timeout` or `HosenPage.timeout` from the load budget. Credit, status-picture, and population pages that already set `self.timeout = 120_000` stay as they are.
- Do not right-click a chart mark. `force=True` is allowed only for a point whose hit is an in-bounds overlay such as `rect.tooltip-overlay`, and the next step must still require the exact menu item.
- Plot candidates for a Hosen chart come from that chart host. Do not search `ownerDocument` or the report frame for `svg, canvas`.
- A date Enter and a grid re-resolve use the action budget. One re-resolve, then raise.
- A visible chart failure is logged and raised. `''` and `title: ""` remain only for a section that is not on screen, or for a confirmed grid with no data rows (`[]`, not a blank title).
- Leave `data/hosen/db_sanity.yaml`, spec 074, and `core/` report titles untouched.
- Comments inside edited functions stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `config/settings.py` | EDIT | `LOAD_TIMEOUT_MS`, default 120000. |
| `.env` | EDIT | Set `LOAD_TIMEOUT_MS=120000`. Leave `DEFAULT_TIMEOUT` and `DASHBOARD_LOAD_SLA_MS`. |
| `conftest.py` | EDIT | Session context navigation timeout only. |
| `core/portal/page.py` | EDIT | Catalog, iframe load, report ready, and SSO popup load use the load budget. Wrap those timeouts as `LoadTimeoutError`. |
| `pages/portal/portal_page.py` | EDIT | Report-render wait uses `LOAD_TIMEOUT_MS` instead of a hardcoded 90000. |
| `core/components/visual_table.py` | EDIT | Hit decision, overlay workaround, exact menu item, one grid re-resolve. Action budget only. |
| `pages/hosen_status/page.py` | EDIT | Host-scoped plot below the title. Date textbox re-resolve. Visible chart failure raises. |
| `core/errors.py` | NONE | `LoadTimeoutError` already exists. |
| `tests/unit/test_load_budget.py` | NEW | Load budget is larger than the action budget and is not the chart timeout. |
| `tests/unit/test_visual_table_hit.py` | NEW | Clear point, in-bounds overlay, chart mark, outside hit. |
| `tests/unit/test_visual_table_bounds.py` | NONE | Box-inside-box cases from spec 074 stay. |
| `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py` | NONE | Golden trend dates stay the oracle. |
| `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` | NONE | Golden final-score title stays the oracle. |
| `tests/sanity/test_portal_navigation.py` | NONE | Portal load stays the oracle. |
| `data/hosen/db_sanity.yaml` | NONE | Golden values stay. |
| `specs/074-chart-table-read-guard/` | NONE | Prior chart-read plan stays. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. Navigation, catalog, iframe, and report-ready waits stay on `ReportShell`. The session fixture only sets the context navigation timeout. Domain pages do not grow a second catalog opener.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `tooltip-overlay` and the existing Power BI menu labels are generic chrome. `ציון חוסן סופי`, category titles, and `תאריך התחלה` / `תאריך סיום` stay on the Hosen page. The load budget is a number in settings.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. Layer 0 navigation waits and Layer 2 click behavior change, so fleet smoke is a gate and must pass at 100%. `navigate` still raises `LoadTimeoutError` when the report never becomes ready. `read_chart_segments` keeps its public call. The fleet SLA constant is not raised. Hosen Screen 2 and Screen 3 keep their golden comparisons.
- **Page object discipline (IV)**: PASS. Tests do not gain locators. The date textbox and the chart host stay on `HosenPage`. Menu, overlay, and grid locators stay on `VisualTable`.
- **Warehouse as source of truth (V)**: PASS for this slice. The Hosen contract remains UI versus `data/hosen/db_sanity.yaml`. No business SQL is added.
- **Observability (VI)**: PASS. Screenshot and trace hooks stay. A load miss keeps the `[LOAD_TIMEOUT]` text. A chart miss logs the step, selector, and cause. The HTML report can tell those apart.
- **Extract shared behavior only (VII)**: PASS. The load budget and the overlay rule are shared Power BI portal and visual behavior. Which title maps to which host, and the geographic date labels, stay on the domain page.

**Post-design re-check**: PASS. The design adds one settings value, points session navigation and Layer 0 load waits at it, and keeps action timeouts on `DEFAULT_TIMEOUT`. The visual reader classifies hits and still requires the exact menu item. The Hosen page re-resolves its date textbox and does not store a failed visible chart as an empty title. The Hebrew strings, the golden file, the fleet SLA, and spec 074 stay. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/075-load-timeout-dom-guard/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── load-budget.md
│   └── interaction-guard.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
config/settings.py
  # EDIT: LOAD_TIMEOUT_MS = int(env, "120000")
conftest.py
  # EDIT: context.set_default_navigation_timeout(settings.LOAD_TIMEOUT_MS)
  #       context.set_default_timeout(settings.DEFAULT_TIMEOUT) stays
core/portal/page.py
  # EDIT: catalog search-box and catalog-result waits
  #       iframe wait when the caller did not pass a short probe
  #       navigate() report-ready deadline and expect
  #       SSO expect_page, popup load, auth-popup wait
  #       TimeoutError on those steps -> LoadTimeoutError
pages/portal/portal_page.py
  # EDIT: report render wait reads LOAD_TIMEOUT_MS
core/components/visual_table.py
  # EDIT: click_point_action(kind, hit)
  #       overlay workaround only for an in-bounds tooltip overlay
  #       exact הצג כטבלה / Show as a table before the item click
  #       grid/table/treegrid attached before _collect_rows
  #       one re-resolve, then read_grid
  #       timeout remains the action budget
pages/hosen_status/page.py
  # EDIT: _plot_click_target stays on the host, below the title
  #       _fill_date_textbox re-resolves after detach
  #       visible chart does not return title ""
tests/unit/test_load_budget.py
  # NEW: load budget > action budget
tests/unit/test_visual_table_hit.py
  # NEW: mark and outside hit are not clicks
```

**Structure Decision**: Validation Core Layer 0 owns how long a page, session, or report may take to appear. Layer 2 owns how a visual is right-clicked and how a replaced grid is read. The Hosen page owns which host is the chart and how its date textbox is found. Fleet keeps calling the reader with the section it already resolved.

## Complexity Tracking

No constitution violation. A separate load budget is the smaller change. Raising `DEFAULT_TIMEOUT` would also lengthen overlay and date-field misses and would hide the DOM bugs this slice is required to report. A second click helper on `HosenPage` would copy the menu path the constitution puts in Layer 2.

## Implementation slices

Dependencies run downward. `tasks.md` remains the task list.

### Slice 1 — Two budgets

**Objective**: Navigation can wait 120 seconds. A click still waits 30 seconds.

**Areas**: `config/settings.py`, `.env`, `conftest.py`, `tests/unit/test_load_budget.py`. See `contracts/load-budget.md`.

**Changes**: `LOAD_TIMEOUT_MS` reads the environment and defaults to 120000. `.env` sets that value and does not change `DEFAULT_TIMEOUT=30000` or `DASHBOARD_LOAD_SLA_MS=30000`. The session context calls `set_default_navigation_timeout(LOAD_TIMEOUT_MS)` and keeps `set_default_timeout(DEFAULT_TIMEOUT)`.

**Exit**: The unit test asserts `LOAD_TIMEOUT_MS > DEFAULT_TIMEOUT`. `VisualTable.__init__` still falls back to `DEFAULT_TIMEOUT`.

### Slice 2 — Load steps on the shell

**Objective**: Portal, catalog, session, and report-ready waits use the load budget and fail as load failures.

**Areas**: `core/portal/page.py`, `pages/portal/portal_page.py`.

**Changes**:

1. Catalog search-box `wait_for` and catalog-result `expect` use `LOAD_TIMEOUT_MS`. Remove the `min(self.timeout, 20000)` cap on the catalog search box after the catalog URL navigation.
2. `_wait_for_dashboard_iframe` uses `LOAD_TIMEOUT_MS` when the caller omits `timeout`. Callers that pass 400, 1000, or 3000 stay on that probe.
3. `navigate` ready deadline and the final `expect(ready)` use `LOAD_TIMEOUT_MS`. A `TimeoutError` or ready `AssertionError` on goto, catalog ready, or report ready raises `LoadTimeoutError` and keeps the `[LOAD_TIMEOUT]` prefix.
4. SSO `expect_page`, the popup `domcontentloaded` wait, and `wait_for_auth_popups_to_finish` use `LOAD_TIMEOUT_MS`. The login button click stays at 5000.
5. `PortalPage.assert_dashboard_loaded` uses `LOAD_TIMEOUT_MS` for the spinner-clear render wait. Delete the hardcoded 90000 once that setting is the source.
6. `reload_and_measure_ready_ms` keeps its 400 ms polls and the SLA comparison. Its give-up budget may extend to the load budget so a slow paint is measured and then judged against the unchanged SLA.

`search.click`, `search.fill`, and `search.press` stay on the action timeout. Do not add `sleep` or `wait_for_timeout`.

**Exit**: A code read shows load waits passing `LOAD_TIMEOUT_MS`, and click calls in those functions not passing it. A catalog timeout message contains `[LOAD_TIMEOUT]`.

### Slice 3 — Hit, overlay, menu, grid

**Objective**: The right-click lands on the verified visual, the menu item is exact, and a replaced grid is not an empty read.

**Areas**: `core/components/visual_table.py`, `tests/unit/test_visual_table_hit.py`. See `contracts/interaction-guard.md`.

**Changes**:

1. `click_point_action(kind, hit)` returns `click` for a clear point, `overlay` when the hit is an in-bounds cover whose label contains `tooltip-overlay`, and `reject` for a child mark, an outside hit, or an empty probe. No Playwright object is required.
2. Samples stay inside the target box. A `click` sample uses an unforced right-click at that point. An `overlay` sample may dismiss the tooltip (pointer move or Escape) and probe again. If the cover remains and its box is inside the target, the right-click may use `force=True` at that same in-bounds point. A `reject` sample is not clicked.
3. After the right-click, click `הצג כטבלה` or `Show as a table` only when that exact item is visible and enabled. Any other menu is step `context_menu` and names the hit label. Do not collect rows.
4. Before `_collect_rows`, require an attached visible `grid`, `table`, or `treegrid`. If the node detaches, resolve it once more inside the action budget. A second failure is step `read_grid` and includes the detach cause. Do not return `[]` for that miss.
5. `read_rows` does not read `LOAD_TIMEOUT_MS`.

**Exit**: The unit test rejects a chart-mark hit and an outside hit, and it accepts `tooltip-overlay` only as `overlay`. A code read shows `force=True` only on that overlay branch.

### Slice 4 — Hosen target, date, and empty title

**Objective**: Screen 2 and Screen 3 click the chart under the requested title. A replaced date field is checked on the new node. A visible failed chart is not blank.

**Areas**: `pages/hosen_status/page.py`.

**Changes**:

1. `_plot_click_target` keeps querying `svg, canvas` on the host only. The chosen box stays inside the host, horizontally overlapping the title, and below the title (`dy` still within the existing window). No `ownerDocument` plot scan.
2. `_fill_date_textbox` resolves the textbox immediately before click, fill, and Enter. Enter keeps a short action timeout. On `TimeoutError` or a detached-node error, discard that locator, resolve the textbox again, and press Enter on the new node when it shows the typed value. The value assertion uses another fresh resolve. A visible field that still does not contain the value raises with the label, the shown value, and the detach or timeout cause. It does not return `""`.
3. `_read_chart` does not catch the read error and continue. When the title is visible and no in-bounds plot is read, raise with the phrase and the host. `_read_final_score_chart` and a visible category title both propagate that error. The empty `title: ""` object remains only when the section is not on screen.

**Exit**: A code read shows no document-wide `svg, canvas` query in `_plot_click_target`. A visible final-score or category miss cannot return `title: ""`. The date labels do not appear under `core/`.

### Slice 5 — Gates and classification

**Objective**: Unit checks pass without a browser. Live failures are labeled load or DOM before anyone edits a timeout.

**Exit**:

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit/test_load_budget.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py -q
.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q
```

When the portal session is up:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/test_portal_navigation.py -m sanity -v
.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard/test_screen2_sanity.py tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v
```

A live `[LOAD_TIMEOUT]` stops the slice as an environment result. A live `right_click_target`, `context_menu`, `show_as_table_click`, or `read_grid` is a code failure. Do not answer that failure by raising the action budget.

## Verification

| Requirement | Check |
|---|---|
| US1, FR-001, FR-002, SC-001 | Unit test: load budget is 120000 by default and greater than `DEFAULT_TIMEOUT`. Chart reader timeout is the action budget. Catalog and report-ready waits pass the load budget. Date Enter does not. |
| US2, FR-003, FR-004, FR-005, SC-002 | Hit unit test. Host-only plot selection. Exact menu labels. No document plot scan. |
| US3, FR-006 | Date commit re-resolves. Grid is attached before row collection. Second detach is `read_grid`. |
| US4, FR-007, FR-008, SC-003 | Visible chart miss names step, selector, and cause. Navigation timeout is `[LOAD_TIMEOUT]` and does not use a chart step name. |
| FR-009, AC-001 through AC-005, SC-004, SC-005 | Diff stays on the paths in Scale/Scope. Fleet smoke is 100%. SLA constant and golden file are unchanged. |

## Risks

| Risk | What fails | Mitigation |
|---|---|---|
| Home link slower than 120 seconds | Portal navigation still raises `[LOAD_TIMEOUT]`. | Report it as environment. Do not raise click timeouts. The setting remains an env override. |
| Fleet SLA test on that same link | Elapsed load time exceeds 30000 ms and the smoke SLA assert fails. | Leave the SLA. The message is a slow load, not a chart step. |
| Overlay click still selects a point | Screen 2 dates stay on the unfiltered or wrongly filtered series. | Do not click a child mark. Require the exact menu item. Fail `context_menu` with the hit label instead of reading rows. |
| `force=True` on a real overlay | Playwright skips actionability for that one point. | The point must already be inside the target, and the menu check still runs. A wrong menu does not collect rows. |
| Category charts now raise | Screen 3 fails on a category that used to be omitted. | The error names `category_<index>`, the selector, and the cause. The golden file stays. |
| Stale date locator | Enter waits on the detached node until the action budget. | The press timeout stays short. The retry uses a new locator. The assertion does not use the detached one. |

**Compatibility**: No migration. `read_rows(container, *, name="visual", bounds=None)` still works. `navigate` still raises `LoadTimeoutError` for a report that never becomes ready. There is no feature flag.

**Rollout**: The two budgets land first. Shell load waits then use the load budget. The hit rule lands before the Hosen date and empty-title edits, so a live miss already names a step. Fleet smoke is required because navigation timeout and the shared click both change. A live load failure and a live DOM failure stop in different places. The suite is opt-in by path.

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No `update-agent-context` script is present under `.specify/scripts/`. The marker edit is the update this command defines.

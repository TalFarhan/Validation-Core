---
description: "Task list for the load budget and interaction guard"
---

# Tasks: Load Budget and Interaction Guard

**Input**: Design documents from `/specs/075-load-timeout-dom-guard/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/load-budget.md, contracts/interaction-guard.md, quickstart.md

**Tests**: Spec SC-001 and SC-002 require browser-free unit tests. Write `tests/unit/test_load_budget.py` in T004 so it fails before T005 adds `LOAD_TIMEOUT_MS`. Write `tests/unit/test_visual_table_hit.py` in T010 so it fails before T011 adds `click_point_action`. This slice edits Layer 0 `core/portal/page.py` and Layer 2 `core/components/visual_table.py`, so `pytest tests/ui/fleet_dashboard/` is a completion gate (T018). Live portal, Screen 2, and Screen 3 run only after the stories are in, and a `[LOAD_TIMEOUT]` result is environment, not a reason to lengthen a click. Do not add a Playwright fake.

**Organization**: US1 (P1) gives page, session, and report-ready waits a 120 second load budget and leaves clicks on the 30 second action budget. US2 (P1) keeps the right-click inside the visual and requires the exact show-as-table item. US3 (P1) re-resolves a replaced date textbox and a replaced grid. US4 (P1) raises a visible chart failure instead of returning `title: ""`. US2 and US3 both edit `core/components/visual_table.py`, in that order. US2, US3, and US4 edit `pages/hosen_status/page.py`, in that order. All four stories are P1. A live Hosen run is meaningful only after US4, because that is when a visible miss stays a named error.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, US3, or US4 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Load budget: `config/settings.py`, `.env`, root `conftest.py`, `core/portal/page.py`, `pages/portal/portal_page.py`
- Reader: `core/components/visual_table.py` (`click_point_action`, `read_rows`, `_right_click`)
- Hosen page: `pages/hosen_status/page.py` (`_plot_click_target`, `_fill_date_textbox`, `_read_chart`, `_read_final_score_chart`, `_read_category_charts`)
- Unit tests: `tests/unit/test_load_budget.py` (new), `tests/unit/test_visual_table_hit.py` (new), `tests/unit/test_visual_table_bounds.py` (unchanged)
- Live gates: `tests/sanity/test_portal_navigation.py`, `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py`, `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`
- Fleet gate: `tests/ui/fleet_dashboard/`
- Contracts: `specs/075-load-timeout-dom-guard/contracts/load-budget.md`, `specs/075-load-timeout-dom-guard/contracts/interaction-guard.md`
- Load error type: `core/errors.py` (`LoadTimeoutError`, already present)
- OFF-LIMITS: `data/hosen/db_sanity.yaml`, `specs/074-chart-table-read-guard/`, `pages/fleet_dashboard/main_dashboard_page.py`, `pages/credit_consumption/credit_consumption_page.py`, `pages/status_picture/status_picture_page.py`, `pages/alerts_analysis/population_page.py`, `pages/public_inquiries/page.py`, `db/`, the test modules listed above (do not edit them to make a run pass)

Do not switch git branches. Checkout stays `test/rescue-dashborad`. Comments added in the edited Python stay English. Do not put a report title, `ציון חוסן סופי`, `תאריך התחלה`, or `תאריך סיום` under `core/`. Do not add `הצג טבלה`. Do not change `DEFAULT_TIMEOUT` or `DASHBOARD_LOAD_SLA_MS`. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not pass `force=True` except for an in-bounds `tooltip-overlay` point inside `_right_click`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the load waits and the click path that still miss

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/075-load-timeout-dom-guard"`. Git checkout stays `test/rescue-dashborad`. Do not edit `specs/074-chart-table-read-guard/`, `data/hosen/db_sanity.yaml`, `pages/fleet_dashboard/main_dashboard_page.py`, or the sanity test modules named in Path Conventions.
- [X] T002 [P] Inventory without editing. In `config/settings.py`, confirm `DEFAULT_TIMEOUT` defaults to `"15000"` and `DASHBOARD_LOAD_SLA_MS` defaults to `"30000"`, and that `LOAD_TIMEOUT_MS` is absent. In `.env`, confirm `DEFAULT_TIMEOUT=30000` and `DASHBOARD_LOAD_SLA_MS=30000`. In root `conftest.py` `browser_context`, confirm `context.set_default_timeout(settings.DEFAULT_TIMEOUT)` and no `set_default_navigation_timeout`. In `core/portal/page.py`, confirm `_open_all_products_catalog` waits for the search box with `min(self.timeout, 20000)` after the catalog URL, catalog search uses `timeout=self.timeout`, `navigate` ends with `expect(ready).to_be_visible(timeout=self.timeout)`, and SSO uses `expect_page(timeout=15000)`, popup `domcontentloaded` timeout `30000`, and `btn.click(timeout=5000)`. In `pages/portal/portal_page.py`, confirm `_RENDER_TIMEOUT_MS = 90000`. In `core/components/visual_table.py` `_right_click`, confirm `kind` `covered` and `child` both `click(..., force=True)` on the top band. In `pages/hosen_status/page.py`, confirm `_fill_date_textbox` can `expect` the same `field` after a detach, `_plot_click_target` queries `host.locator("svg, canvas")`, and `_read_category_charts` `continue`s when `_read_chart` returns `None`. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden file and the fleet SLA are unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Keep the existing load-error type and the existing step formatter. No new wait is wired yet.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `core/errors.py`, confirm `LoadTimeoutError` is an `AssertionError` whose message starts with `[LOAD_TIMEOUT]`. Do not change that class. In `core/components/visual_table.py`, confirm `logger = logging.getLogger(__name__)` and `format_read_failure` already exist. Do not add `LOAD_TIMEOUT_MS` to that module. Do not change `read_rows`, `_right_click`, or `_fill_date_textbox`.

**Checkpoint**: Load misses already have a type, and chart misses already have a formatter. Timeouts and click behavior are unchanged.

---

## Phase 3: User Story 1 - Slow portal loads finish, clicks still fail fast (Priority: P1) 🎯 MVP

**Goal**: Navigation, catalog, session popup load, and report-ready waits use 120 seconds. A click, a menu, a date Enter, and a grid read stay on `DEFAULT_TIMEOUT`.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/unit/test_load_budget.py -q` passes. `core/portal/page.py` catalog and report-ready waits pass `settings.LOAD_TIMEOUT_MS`. `core/components/visual_table.py` does not mention `LOAD_TIMEOUT_MS`. The fleet SLA number is unchanged. The browser gates stay in T019 and T020.

### Tests for User Story 1

> Write this test first. It must fail on import before T005 adds the setting.

- [X] T004 [US1] Create `tests/unit/test_load_budget.py`. No Playwright and no page object. Import `settings` from `config.settings`. Read the text of `conftest.py`, `core/portal/page.py`, `core/components/visual_table.py`, and `config/settings.py` from the repo root. Assert `settings.LOAD_TIMEOUT_MS > settings.DEFAULT_TIMEOUT`. Assert `settings.LOAD_TIMEOUT_MS == 120000` when the environment value is `120000` or unset (do not mutate `DEFAULT_TIMEOUT`). Assert `config/settings.py` still contains `_env("DEFAULT_TIMEOUT", "15000")` and `_env("DASHBOARD_LOAD_SLA_MS", "30000")`. Assert `conftest.py` contains `set_default_navigation_timeout(settings.LOAD_TIMEOUT_MS)` and still contains `set_default_timeout(settings.DEFAULT_TIMEOUT)`. Assert the text of `core/components/visual_table.py` does not contain `LOAD_TIMEOUT`. Run `.\venv\Scripts\python.exe -m pytest tests/unit/test_load_budget.py -q` and confirm it fails because `LOAD_TIMEOUT_MS` is missing. If the interpreter is `.venv\Scripts\python.exe`, use that instead. Do not add the setting in this task.

### Implementation for User Story 1

- [X] T005 [P] [US1] In `config/settings.py`, add `LOAD_TIMEOUT_MS = int(_env("LOAD_TIMEOUT_MS", "120000"))` next to `DEFAULT_TIMEOUT`. Comment in English that this budget is only for page navigation, session establishment, catalog open, and report ready. Do not change the `DEFAULT_TIMEOUT` or `DASHBOARD_LOAD_SLA_MS` lines. Do not import this value from `core/components/visual_table.py`.
- [X] T006 [P] [US1] In `.env`, add `LOAD_TIMEOUT_MS=120000` beside `DEFAULT_TIMEOUT`. Leave `DEFAULT_TIMEOUT=30000` and `DASHBOARD_LOAD_SLA_MS=30000` as they are. Do not add secrets.
- [X] T007 [P] [US1] In root `conftest.py` `browser_context`, immediately after `context.set_default_timeout(settings.DEFAULT_TIMEOUT)`, call `context.set_default_navigation_timeout(settings.LOAD_TIMEOUT_MS)`. Do not change the action timeout. After T005 and this task, re-run `.\venv\Scripts\python.exe -m pytest tests/unit/test_load_budget.py -q` and confirm it passes. `core/components/visual_table.py` already has no `LOAD_TIMEOUT` text, so that assertion does not wait on T008. Do not edit `core/portal/page.py` in this task.
- [X] T008 [P] [US1] In `core/portal/page.py`, pass `settings.LOAD_TIMEOUT_MS` to these waits only: the catalog search-box `wait_for` calls in `_open_all_products_catalog` (delete the `min(self.timeout, 20000)` cap), the catalog-result `expect(...).to_be_visible` calls, `_wait_for_dashboard_iframe` when the caller omits `timeout`, the `navigate` ready deadline and final `expect(ready)`, SSO `expect_page`, the popup `wait_for_load_state("domcontentloaded")`, and `wait_for_auth_popups_to_finish`. Leave `btn.click(timeout=5000)` and every call that already passes `400`, `1000`, `1500`, `3000`, or `5000`. Leave `search.click`, `search.fill`, and `search.press` on the default action timeout. Catch `TimeoutError` from those load waits and from `page.goto` in `navigate` and `_open_all_products_catalog`, and raise `LoadTimeoutError` with a description of `portal navigation`, `catalog`, `session`, or `report ready`. The message must still start with `[LOAD_TIMEOUT]` and must not contain `right_click_target`, `context_menu`, `show_as_table_click`, or `read_grid`. In `reload_and_measure_ready_ms`, keep the `400` ms polls and the SLA comparison. Its give-up may be `settings.LOAD_TIMEOUT_MS`. Do not add `sleep`, `wait_for_timeout`, or `networkidle`.
- [X] T009 [P] [US1] In `pages/portal/portal_page.py` `assert_dashboard_loaded`, set the render wait to `settings.LOAD_TIMEOUT_MS` instead of `max(self.timeout, _RENDER_TIMEOUT_MS)`. Remove `_RENDER_TIMEOUT_MS` if nothing else reads it. Do not change click timeouts in that file. Import `settings` only if it is not already imported.

**Checkpoint**: `tests/unit/test_load_budget.py` passes. Catalog and report-ready waits use 120 seconds. `VisualTable` still uses `DEFAULT_TIMEOUT`. The fleet SLA line is unchanged. No browser test has been run.

---

## Phase 4: User Story 2 - The click stays on this visual (Priority: P1)

**Goal**: A chart mark and a node outside the visual are not right-clicked. An in-bounds `tooltip-overlay` may be worked around, and the menu must then show exact `הצג כטבלה` or `Show as a table`. Hosen picks the plot from the host, below the title.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_hit.py tests/unit/test_visual_table_bounds.py -q` passes. A code read of `_right_click` in `core/components/visual_table.py` shows `force=True` only on the overlay branch. `_plot_click_target` in `pages/hosen_status/page.py` does not query `ownerDocument` or the report frame for `svg, canvas`. Screen 2 stays in T020.

### Tests for User Story 2

> Write this test first. It must fail on import before T011 adds the helper.

- [X] T010 [US2] Create `tests/unit/test_visual_table_hit.py`. Import `click_point_action` from `core.components.visual_table`. No Playwright and no page object. Assert `click_point_action("clear", "svg")` is `"click"`. Assert `click_point_action("covered", "rect.tooltip-overlay")` is `"overlay"`. Assert `click_point_action("child", "path.interactivity-line")` is `"reject"`. Assert `click_point_action("outside", "div")` is `"reject"`. Assert `click_point_action("none", "")` is `"reject"`. Assert `click_point_action("covered", "div.other")` is `"reject"`. Run `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_hit.py -q` and confirm it fails because `click_point_action` is missing. Do not implement it in this task.

### Implementation for User Story 2

- [X] T011 [US2] In `core/components/visual_table.py`, add `click_point_action(kind: str, hit: str) -> str` with the six results from T010. English docstring. No Playwright call and no report title. Do not change `_right_click` in this task. Re-run `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_hit.py tests/unit/test_visual_table_bounds.py -q` and confirm both pass.
- [X] T012 [US2] In `core/components/visual_table.py` `_right_click`, keep samples inside the target box via the existing `_HIT_PROBE_JS`. For each sample, call `click_point_action`. On `"click"`, `target.click(button="right", position=...)` without `force`. On `"overlay"`, log `covered_by` at WARNING, then either move the pointer or press Escape and probe once more. If the hit is still an in-bounds `tooltip-overlay`, `target.click(button="right", force=True, position=...)` at that probed point only, with `timeout=self._timeout`. On `"reject"`, do not click that sample. If every sample is rejected, raise through the existing `right_click_target` path and include `hit=` in the cause. Do not force-click `kind == "child"`. Do not read `LOAD_TIMEOUT_MS`. In `_click_show_as_table`, keep the exact labels in `_SHOW_TABLE`. When the deadline passes, the `context_menu` cause must include the last hit label. Do not collect rows from any other menu. Do not add `הצג טבלה`.
- [X] T013 [P] [US2] In `pages/hosen_status/page.py` `_plot_click_target`, keep `plots = host.locator("svg, canvas")`. Do not add `ownerDocument`, `querySelectorAll`, or a frame-level `svg, canvas` locator. Keep `target_within_bounds` against the host box, the horizontal title overlap, and the existing `dy` window so the plot stays below the title. When no plot qualifies, return the host only if it is visible and `_host_has_plot(host)` is true. Otherwise raise `AssertionError` that includes the host locator and `no in-bounds svg or canvas`. Do not edit `_fill_date_textbox` or `_read_chart` in this task. Do not edit `data/hosen/db_sanity.yaml`.

**Checkpoint**: A chart mark is not a click. An overlay click still has to see the exact menu item. The Hosen plot search stays inside the host. The golden file is unchanged. Screen 2 has not been run.

---

## Phase 5: User Story 3 - A replaced control is read from the live node (Priority: P1)

**Goal**: Enter after a date fill checks a newly resolved textbox. Rows are collected only from an attached `grid`, `table`, or `treegrid`. A second detach raises.

**Independent Test**: A code read of `_fill_date_textbox` in `pages/hosen_status/page.py` shows the value assertion uses a locator resolved after Enter, not the locator that timed out. A code read of `read_rows` in `core/components/visual_table.py` shows `_collect_rows` runs only after an attached visible grid, with one re-resolve inside `self._timeout`. Screen 3 stays in T020.

### Implementation for User Story 3

- [X] T014 [US3] In `pages/hosen_status/page.py` `_fill_date_textbox`, resolve `_date_textbox(label)` immediately before click, fill, and Enter. Keep `field.press("Enter", timeout=3_000)` so a detach fails inside the action budget, not the load budget. On `PlaywrightTimeoutError` or Playwright `Error`, discard that locator, resolve `_date_textbox(label)` again, and press Enter on the new node when its value contains the typed text. Assert the value with `expect` on another fresh `_date_textbox(label)`, not on the locator that detached. When the field is visible and the value still does not contain the typed text, raise `AssertionError` with the label, the shown value, and the timeout or detach cause. Do not return `""`. Do not use `settings.LOAD_TIMEOUT_MS`. Do not edit `_read_chart` in this task.
- [X] T015 [P] [US3] In `core/components/visual_table.py`, before `_collect_rows`, require the locator from `_visible_table` to be visible. On Playwright `Error` that the node is detached or not attached during `_expect_data_cell` or `_collect_rows`, call `_visible_table` once more inside `self._timeout`. A second failure raises `AssertionError(format_read_failure(name, "read_grid", "role=grid|table|treegrid", cause))` from the cause, after `logger.error` with that step, `name`, the selector, and the cause. Do not return `[]` for that miss. A grid that stayed attached and has no data rows may still return `[]`. Do not read `LOAD_TIMEOUT_MS`. Do not add `sleep`.

**Checkpoint**: The date check and the row read use the live node. A second grid detach names `read_grid`. The load budget is not used. Screen 3 has not been run.

---

## Phase 6: User Story 4 - A failed visible chart keeps its cause (Priority: P1)

**Goal**: A chart whose title is on screen does not come back as `''` or `title: ""` when the open or the read fails. A navigation timeout stays a load failure.

**Independent Test**: A code read of `_read_chart`, `_read_final_score_chart`, and `_read_category_charts` in `pages/hosen_status/page.py` shows a visible title that fails raises, and the empty `title: ""` dict is returned only when the section is not on screen. `format_read_failure` still passes in `tests/unit/test_visual_table_bounds.py`. The browser gates stay in T019 and T020.

### Implementation for User Story 4

- [X] T016 [US4] In `pages/hosen_status/page.py` `_read_chart`, do not catch `AssertionError` from `read_rows` and do not `continue` to the next title after that error. When a title node was visible and no in-bounds plot is read, raise `AssertionError` that includes the phrase, `right_click_target`, and the host or the cause. Do not return `None` for that visible title. In `_read_final_score_chart`, return `{"title": "", "legend": "", "data": []}` only when `screen_3_section_visible("final_resilience_score")` is false. When it is true, let the read error propagate and do not replace it with that empty dict. In `_read_category_charts`, do not `continue` past a visible title whose `_read_chart` returned `None` or raised. A confirmed grid with no date rows may still produce `data: []` inside a chart dict that has its real title. Do not edit `data/hosen/db_sanity.yaml`. Do not edit `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`. Do not turn a `LoadTimeoutError` into a chart step.

**Checkpoint**: A visible chart miss names the step. An absent title may still be the empty chart. The golden file is unchanged. Screen 2, Screen 3, and fleet smoke have not been run.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Run the unit tests, fleet smoke, and the live portal checks, then confirm frozen files stayed frozen

- [X] T017 From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/unit/test_load_budget.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py -q`. If that interpreter is missing, use `.venv\Scripts\python.exe`. All three modules pass. Do not edit `tests/unit/test_visual_table_bounds.py`. Report the command and pass or fail. Result: passed, 12 tests in those three modules (22 with `test_visual_table_rows.py`), `result/runs/20261217_144149`.
- [X] T018 From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q` (or `.venv\Scripts\python.exe`). This gates the Layer 0 navigation timeout and the Layer 2 click change. Pass means 100% green. On a failure whose message contains `[LOAD_TIMEOUT]`, report it as a slow load and do not raise `DASHBOARD_LOAD_SLA_MS`. On a failure in `read_chart_segments` / `read_rows`, report the step name and the cause. Do not restore a force-click of a chart mark, and do not edit `pages/fleet_dashboard/main_dashboard_page.py` unless the chart section itself is hidden or has no box. Report the command and pass or fail. Result: passed, 11 tests, 305.08s, `result/runs/20261217_144209`.
- [X] T019 From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/test_portal_navigation.py -m sanity -v` (or `.venv\Scripts\python.exe`). Pass means the portal and catalog become ready inside the load budget. A failure whose message contains `[LOAD_TIMEOUT]` stops the slice as environment: report the step (`portal navigation`, `catalog`, `session`, or `report ready`) and do not edit click timeouts. A failure that names `right_click_target` or `context_menu` is not this test's expected classification; report it and do not treat it as a slow link. Do not edit `tests/sanity/test_portal_navigation.py`. Report the command and pass or fail. Result: passed, 2 tests, 282.63s, `result/runs/20261217_144726`.
- [X] T020 From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard/test_screen2_sanity.py tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v` (or `.venv\Scripts\python.exe`). Pass means both tests match `data/hosen/db_sanity.yaml`. A `[LOAD_TIMEOUT]` failure stops the slice as environment and does not change `core/components/visual_table.py`. A failure whose message contains `right_click_target`, `context_menu`, `show_as_table_click`, or `read_grid` stops the slice as a DOM failure: report the step, the selector, and the cause, and do not raise the action budget or edit the golden file. A failure that is only `title: ui=''` means T016 is still swallowing the read; fix `pages/hosen_status/page.py` and run this command again. A later golden mismatch on a value other than a failed open is reported and not rewritten. Do not edit the two test modules. Report the command and pass or fail. Result: first run failed as DOM (`trends_by_date` hit `rect.tooltip-overlay`; `category_5` hit `rect.clearCatcher`), `result/runs/20261217_145218`. After those covers were classified as overlays, the rerun passed, 2 tests, 929.16s, `result/runs/20261217_150448`. Golden file was not edited.
- [X] T021 Confirm `data/hosen/db_sanity.yaml`, `specs/074-chart-table-read-guard/`, `pages/fleet_dashboard/main_dashboard_page.py`, and `DASHBOARD_LOAD_SLA_MS` have no diff from this work. Confirm `core/components/visual_table.py` contains no `LOAD_TIMEOUT`. Confirm `force=True` in that file appears only on the in-bounds overlay branch (`_click_overlay`, for `tooltip-overlay` and `clearCatcher`). Confirm `ציון חוסן סופי`, `תאריך התחלה`, and `תאריך סיום` do not appear as new literals under `core/`. Do not switch git branches. Result: those frozen paths and the SLA value are unchanged. `DEFAULT_TIMEOUT` stays 30000. `force=True` in `visual_table.py` is only `_click_overlay`. Checkout stayed `test/rescue-dashborad`.

**Checkpoint**: Unit tests and fleet smoke have been run. Live portal and Hosen results are classified as load or DOM. The golden file, spec 074, the fleet page, and the SLA value are unchanged.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks US1, US2, US3, and US4.
- **User Story 1 (Phase 3)**: Depends on T003. No dependency on US2, US3, or US4.
- **User Story 2 (Phase 4)**: Depends on T003. It does not depend on the load budget. T012 continues `core/components/visual_table.py` and must finish before T015.
- **User Story 3 (Phase 5)**: Depends on T012 for the reader and on T013 for the Hosen page. The date edit and the grid edit are different files.
- **User Story 4 (Phase 6)**: Depends on T014. It edits `_read_chart` after the plot and date edits on the same page.
- **Polish (Phase 7)**: Depends on T009, T016, and T015. T018, T019, and T020 need one workstation. T017 does not need the portal.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T003. The unit test is written first and fails until T005. T006 can run with T005. T007, T008, and T009 wait until `LOAD_TIMEOUT_MS` exists. Does not require the hit rule.
- **User Story 2 (P1)**: Starts after T003. The hit test is written first and fails until T011. T013 can run with T012. It does not require US1, but a live Screen 2 run is T020 and needs US1 so catalog navigation is not on the 30 second budget.
- **User Story 3 (P1)**: Starts after T012 and T013. T014 and T015 can run together. It does not change the load budget.
- **User Story 4 (P1)**: Starts after T014. Closing `title: ""` on a visible chart requires T016. A load timeout must remain `LoadTimeoutError`.

### Within Each User Story

- US1: T004 fails before T005. T005 completes before T007, T008, and T009. T006 does not block T007.
- US2: T010 fails before T011. T011 completes before T012. T013 does not edit the reader.
- US3: T014 and T015 stay on the action budget. No new test module in this phase.
- US4: T016 does not add a timeout. No new test module in this phase.
- T018, T019, and T020 run after the story files are done. T019 and T020 need the portal. T017 and T018 do not need each other, but T018 should not share the browser with T019 or T020.

### Parallel Opportunities

- T002 can run with T001 (read-only, different files).
- After T004, T005 (`config/settings.py`) and T006 (`.env`) can run together.
- After T005, T007 (`conftest.py`), T008 (`core/portal/page.py`), and T009 (`pages/portal/portal_page.py`) can run together.
- After T011, T012 (`core/components/visual_table.py`) and T013 (`pages/hosen_status/page.py`) can run together.
- After T012 and T013, T014 (`pages/hosen_status/page.py`) and T015 (`core/components/visual_table.py`) can run together.
- T012 and T015 cannot run in parallel. They edit `_right_click` and the grid path in order.
- T013, T014, and T016 cannot run in parallel. They edit `pages/hosen_status/page.py` in that order.
- T019 and T020 should not run at the same time. They both drive Chromium against the portal.

---

## Parallel Example: User Story 1

```text
# After T004 has the failing unit test, add the setting in both places:
Task: "T005 LOAD_TIMEOUT_MS in config/settings.py"
Task: "T006 LOAD_TIMEOUT_MS=120000 in .env"

# After T005, wire the three load consumers:
Task: "T007 navigation timeout in conftest.py"
Task: "T008 catalog, session, and report-ready waits in core/portal/page.py"
Task: "T009 report render wait in pages/portal/portal_page.py"
```

## Parallel Example: User Story 2

```text
# After T011 has click_point_action:
Task: "T012 overlay versus chart-mark click in core/components/visual_table.py"
Task: "T013 host-only plot below the title in pages/hosen_status/page.py"
```

## Parallel Example: User Story 3

```text
# After T012 and T013:
Task: "T014 re-resolve the date textbox in pages/hosen_status/page.py"
Task: "T015 re-resolve the grid in core/components/visual_table.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `pytest tests/unit/test_load_budget.py -q`
5. Portal navigation can wait 120 seconds. Clicks still use the action budget. Overlay and empty-title bugs are not closed yet.

### Incremental Delivery

1. Setup + Foundational → load-error type confirmed, no behavior change
2. User Story 1 → load budget wired, unit test green (MVP for the slow link)
3. User Story 2 → hit rule and in-host plot (stops the chart-mark click)
4. User Story 3 → date field and grid survive one replace
5. User Story 4 → a visible chart failure is raised
6. Polish → unit tests, fleet smoke, then portal and Hosen if the session is up

### Parallel Team Strategy

1. Complete T001 through T005 together.
2. Then one person takes T008 and later T012 and T015 in the shared reader and shell, and another takes T013, T014, and T016 in `pages/hosen_status/page.py`.
3. T007 and T009 can be taken by whoever is not in `core/portal/page.py`.
4. T019 and T020 stay single-threaded on one workstation.

---

## Notes

- [P] tasks use different files and do not wait on each other.
- US3's grid edit is not parallel with US2's `_right_click` edit. US4 is not parallel with US3's date edit.
- The reported `title: ""` result is T016, not the hit unit test.
- A `[LOAD_TIMEOUT]` result is T008's classification. Do not answer it by editing `core/components/visual_table.py`.
- Commit after each task or logical group only when the user asks for a commit.
- Do not switch git branches.
- Avoid editing the golden file or the fleet SLA to make a live run pass.

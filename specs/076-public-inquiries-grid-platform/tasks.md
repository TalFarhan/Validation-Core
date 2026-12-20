---
description: "Task list for the public inquiries grid wait and platform visual"
---

# Tasks: Public Inquiries Grid Wait and Platform Visual

**Input**: Design documents from `/specs/076-public-inquiries-grid-platform/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/grid-data-wait.md, contracts/platform-visual.md, quickstart.md

**Tests**: Spec SC-001 and SC-002 require browser-free unit tests. Write `tests/unit/test_public_inquiries_grid_wait.py` in T004 so it fails before T005 changes `_poll_grid_data`. Write `tests/unit/test_public_inquiries_chart_host.py` in T006 so it fails before T007 adds `chart_host_matches`. This slice does not edit `core/portal`, `ReportShell`, or shared navigation. Fleet smoke is a completion gate only when `core/` has a diff (T012). The live public inquiries sanity file runs in T011. A portal or report-ready timeout is environment. Do not edit the golden file or the sanity tests to make that run pass.

**Organization**: US1 (P1) waits for Screen 2 and Screen 4 grid cells on the live locator. US2 (P1) selects the platform chart host and leaves the message-reception series on its own chart. US3 (P2) keeps `VisualTable.read_rows`, `collect_virtualized_rows`, and `displayed_title_text` unchanged for other callers. US1 and US2 both edit `pages/public_inquiries/page.py`, in that order. US2 starts after US1 so the two edits do not collide. US3 starts after both.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, or US3 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/public_inquiries/page.py` (`_poll_grid_data`, `_poll_body_script`, `_chart_visual_container`, `_smallest_chart_host`, `_hosts_another_chart`, `_chart_below_title`, `_read_category_chart`, `_CHART_TITLES`)
- Existing title helper, called and not edited: `displayed_title_text` in `core/components/visual.py`
- Existing table reader, called and not edited: `VisualTable.read_rows` in `core/components/visual_table.py`
- Existing row collector, called and not edited: `collect_virtualized_rows` in `core/components/virtual_grid.py`
- Unit tests: `tests/unit/test_public_inquiries_grid_wait.py` (new), `tests/unit/test_public_inquiries_chart_host.py` (new), `tests/unit/test_public_inquiries_grid_binding.py` (unchanged)
- Shared-helper unit tests, unchanged: `tests/unit/test_visual_table_bounds.py`, `tests/unit/test_visual_table_hit.py`, `tests/unit/test_scope_host.py`
- Live gate: `tests/sanity/public_inquiries_dashboard/`
- Contracts: `specs/076-public-inquiries-grid-platform/contracts/grid-data-wait.md`, `specs/076-public-inquiries-grid-platform/contracts/platform-visual.md`
- OFF-LIMITS: `core/`, `data/hasbara/db_sanity.yaml`, `specs/075-load-timeout-dom-guard/`, `tests/sanity/public_inquiries_dashboard/`, `pages/fleet_dashboard/main_dashboard_page.py`, `db/`

Do not switch git branches. Checkout stays `test/rescue-dashborad`. Comments added in the edited Python stay English. Do not put `פילוח פלטפורמות`, `מוקד טלפוני`, `במידה רבה`, `במידה בינונית`, or `במידה מועטה` under `core/`. Do not call `wait_for_function` on a `Locator` or a `FrameLocator`. Do not pass an element handle into `Page.wait_for_function` or `Frame.wait_for_function`. Do not change `DEFAULT_TIMEOUT`, `LOAD_TIMEOUT_MS`, `virtual_grid._wait_for_paint`, `Chart._container`, or `VisualTable.read_rows`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the failing wait and the parent host that still wins

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/076-public-inquiries-grid-platform"`. Git checkout stays `test/rescue-dashborad`. Do not edit `specs/075-load-timeout-dom-guard/`, `core/`, `data/hasbara/db_sanity.yaml`, or `tests/sanity/public_inquiries_dashboard/`.
- [X] T002 [P] Inventory without editing. In `pages/public_inquiries/page.py`, confirm `_poll_grid_data` calls `node.wait_for_function` and is called from `_read_grid` and `_read_via_show_as_table`. Confirm `_poll_body_script` calls `body.evaluate` in a `time.monotonic` loop and does not call `wait_for_function`. Confirm `_chart_visual_container` can return the legacy host from `_visual_container(title, charts_only=False)`, and that `_hosts_another_chart` returns `False` when `inner_text` raises. Confirm `_smallest_chart_host` does not reject a host that contains another chart title. Confirm `_read_category_chart` calls `self._charts.read_rows(container, name=title)`. In `core/components/visual.py`, confirm `displayed_title_text(container)` exists. In `core/components/virtual_grid.py`, confirm `_wait_for_paint` only awaits two animation frames. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden file is unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Confirm the locator loop and the title helper this page will call. No new `core/` API.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/public_inquiries/page.py`, confirm the imports already include `time`, `Error`, `PlaywrightTimeoutError`, `Locator`, and `VisualTable`. Confirm `displayed_title_text` can be imported from `core.components.visual`. Do not add a wait helper to `core/components/virtual_grid.py` or `core/components/visual_table.py`. Do not change `_poll_grid_data` or `_chart_visual_container` in this task. Leave `read_rows(container, *, name="visual", bounds=None)` as it is.

**Checkpoint**: The page can call `Locator.evaluate` and `displayed_title_text`. Shared readers are unchanged. Neither the grid wait nor the host rule is implemented yet.

---

## Phase 3: User Story 1 - Screen 2 and Screen 4 grids are waited on a live node (Priority: P1) 🎯 MVP

**Goal**: `_poll_grid_data` waits by evaluating the live locator. Screen 2 and Screen 4 no longer raise `AttributeError`. A header-only grid still returns from the wait.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py -q` passes. The source of `_poll_grid_data` in `pages/public_inquiries/page.py` contains `evaluate` and does not contain `wait_for_function`. Both call sites still pass their locator into `_poll_grid_data`. The live Screen 2 and Screen 4 tests stay in T011.

### Tests for User Story 1

> Write this test first. It must fail before T005 replaces `node.wait_for_function`.

- [X] T004 [US1] Create `tests/unit/test_public_inquiries_grid_wait.py`. No browser and no Playwright page. Build `PublicInquiriesPage` with `PublicInquiriesPage.__new__(PublicInquiriesPage)` so `__init__` does not run. Use a locator double whose only method is `evaluate`. The double records each call and returns scripted results. It must not define `wait_for_function`. Assert three behaviors of `_poll_grid_data`: `evaluate` returning `True` returns immediately and records one call; `evaluate` returning `False` with `timeout_ms=0` returns without raising and does not sleep; the first `evaluate` raising `playwright.sync_api.Error` and the second returning `True` returns and records two calls. Also assert `inspect.getsource(PublicInquiriesPage._poll_grid_data)` contains `evaluate` and does not contain `wait_for_function`. Run `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py -q` and confirm it fails. If the interpreter is `.venv\Scripts\python.exe`, use that instead. Do not edit `pages/public_inquiries/page.py` in this task.

### Implementation for User Story 1

- [X] T005 [US1] In `pages/public_inquiries/page.py` `_poll_grid_data`, keep the existing predicate that returns true when a `[role='gridcell']`, `[role='cell']`, `td`, or `.pivotTableCellWrap` inside `.mid-viewport` has text. Delete the `node.wait_for_function` call. Loop until `time.monotonic()` passes `timeout_ms / 1000`. On each pass call `node.evaluate` with that predicate. Return when it returns true. On `Error` or `PlaywrightTimeoutError`, continue. When the deadline is already due, return after at most one evaluate and do not call `time.sleep`. Otherwise pace with `time.sleep(0.25)` only while time remains, matching `_poll_body_script`. Default `timeout_ms` stays `4000`. Leave the calls in `_read_grid` (`self._poll_grid_data(host)`) and `_read_via_show_as_table` (`self._poll_grid_data(export)`). Do not raise when the budget ends. Do not read `LOAD_TIMEOUT_MS`. Re-run `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py -q` and confirm it passes.

**Checkpoint**: The grid wait uses the live locator. A missing `wait_for_function` is gone. Header-only grids still leave the wait. Screen 2 and Screen 4 have not been run in the browser.

---

## Phase 4: User Story 2 - Screen 3 platform rows come from the platform visual (Priority: P1)

**Goal**: `platforms_breakdown` is read from the host whose title is the platform chart. A parent that also contains `האם המידע שהתקבל סייע` is skipped. `read_rows` still receives one container.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_chart_host.py -q` passes. `_chart_visual_container` in `pages/public_inquiries/page.py` does not return a host that failed `chart_host_matches`. The golden file is unchanged. The live distribution test stays in T011.

### Tests for User Story 2

> Write this test first. It must fail on import before T007 adds the helper.

- [X] T006 [US2] Create `tests/unit/test_public_inquiries_chart_host.py`. Import `chart_host_matches` from `pages.public_inquiries.page`. No Playwright and no page object. Use requested aliases `("פילוח פלטפורמות", "פלטפורמות")` and other titles `("האם המידע שהתקבל סייע", "ערוצי פנייה מובילים")`. Assert `chart_host_matches` returns `False` when `text_known` is `False`. Assert `False` when `body_text` contains both `פילוח פלטפורמות` and `האם המידע שהתקבל סייע`. Assert `False` when `own_title` is `האם המידע שהתקבל סייע`. Assert `True` when `own_title` is `פילוח פלטפורמות`, `text_known` is `True`, and `body_text` is `פילוח פלטפורמות`. Assert `True` when `own_title` is `""`, `geometric` is `True`, `text_known` is `True`, and `body_text` has no other chart title. Assert `True` when `own_title` is `""`, `geometric` is `False`, `text_known` is `True`, and `body_text` contains `פילוח פלטפורמות` and no other chart title. Assert `False` when `own_title` is `האם המידע שהתקבל סייע` even if `body_text` also contains `פלטפורמות`. Collapse whitespace before comparison by asserting `own_title="פילוח  פלטפורמות"` matches the alias `פילוח פלטפורמות`. Run `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_chart_host.py -q` and confirm it fails because `chart_host_matches` is missing. Do not implement it in this task. Do not edit `data/hasbara/db_sanity.yaml`.

### Implementation for User Story 2

- [X] T007 [US2] In `pages/public_inquiries/page.py`, add module-level `chart_host_matches(own_title, requested_aliases, body_text, other_titles, *, text_known, geometric) -> bool` with the results from T006. English docstring. No Playwright call. Collapse whitespace on the title and the body before comparing. An other title counts only when its length is 8 or more and it is not a requested alias. Import `displayed_title_text` from `core.components.visual`. Add `_chart_host_ok(self, host, title, *, geometric)` that sets `requested_aliases` to the `_CHART_TITLES` tuple containing `title`, builds `other_titles` from the remaining aliases of length 8 or more, reads `displayed_title_text(host)` (empty string when that call raises), reads `host.inner_text(timeout=1_000)` ( `text_known=False` when that call raises), and returns `chart_host_matches(...)`. In `_chart_visual_container`, consider the legacy host, the host from `_chart_below_title` (`geometric=True`), and the visible `has-text` hosts (`geometric=False`). Keep a host only when `_chart_host_ok` is true, the host does not cover the report, and it is at least 160×80, except the geometric host may be kept when it matches and is chart-sized under the existing `_chart_below_title` size check. Return the smallest matching host. When none match, raise `AssertionError` that includes the requested title. Do not return the legacy parent after it fails the check. Pass `title` into `_smallest_chart_host` and skip hosts that fail `_chart_host_ok` there too, or stop using an unfiltered `_smallest_chart_host` result as a fallback. In `_hosts_another_chart`, return `True` when `inner_text` raises so an unreadable host is skipped. Do not change `_visual_container` when `charts_only` is `False`. Leave `_read_category_chart` calling `self._charts.read_rows(container, name=title)`. Do not add a parameter to `read_rows`. Do not edit `core/components/visual_table.py`, `core/components/chart.py`, or `data/hasbara/db_sanity.yaml`. Re-run `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_wait.py -q` and confirm both pass.

**Checkpoint**: A parent that contains the message chart is not the platform container. `read_rows` is still the table reader. The golden platform label `מוקד טלפוני` is unchanged. Screen 3 has not been run in the browser.

---

## Phase 5: User Story 3 - Shared helpers keep their current callers (Priority: P2)

**Goal**: `core/` has no diff from this slice. Callers of `read_rows`, `collect_virtualized_rows`, and `displayed_title_text` keep the behavior those unit tests already lock.

**Independent Test**: `git diff -- core/` is empty. `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py tests/unit/test_public_inquiries_grid_binding.py -q` passes.

### Implementation for User Story 3

- [X] T008 [P] [US3] Confirm `git diff -- core/` is empty. The diff for this slice may include `pages/public_inquiries/page.py` and the two new files `tests/unit/test_public_inquiries_grid_wait.py` and `tests/unit/test_public_inquiries_chart_host.py`. It must not include `core/components/visual.py`, `core/components/visual_table.py`, `core/components/virtual_grid.py`, `core/components/chart.py`, `core/portal/page.py`, or `data/hasbara/db_sanity.yaml`. Do not edit those paths to satisfy this task. If `core/` has a diff, stop and satisfy T012 before calling the slice done.
- [X] T009 [P] [US3] Run `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py tests/unit/test_public_inquiries_grid_binding.py -q`. Do not edit those tests. Do not edit `core/` to make them pass. A failure here means this slice changed a shared helper and must be reverted before T010.

**Checkpoint**: Shared helpers match their existing tests. The public inquiries page is the only product file this slice edits.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Run the offline set from quickstart.md, then the live sanity file when a portal session exists

- [X] T010 Run the offline command from `specs/076-public-inquiries-grid-platform/quickstart.md`: `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`. All of those tests pass. Do not edit `data/hasbara/db_sanity.yaml`.
- [ ] T011 When the organizational portal session is available, run `.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/ -m sanity -v`. Screen 2 investigation rows, Screen 3 distributions, and Screen 4 feedback rows pass. A catalog or report-ready timeout is recorded as a load failure and is not fixed by raising the 4000 ms paint budget or by editing `data/hasbara/db_sanity.yaml`. An `AttributeError` from `_poll_grid_data`, or `platforms_breakdown` values `במידה רבה`, `במידה בינונית`, and `במידה מועטה`, is a code failure and returns to T005 or T007. Do not edit `tests/sanity/public_inquiries_dashboard/`.
- [ ] T012 In the same change, confirm `git diff --name-only -- core/ core/portal/` is empty. Fleet smoke stays unrun in that case. If either path has a diff, run `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q` and require a pass at 100% before the slice is done. Do not change fleet tests to obtain that pass.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. MVP. No dependency on US2 or US3.
- **User Story 2 (Phase 4)**: Depends on Foundational and on T005, because T007 edits `pages/public_inquiries/page.py` after the grid-wait edit.
- **User Story 3 (Phase 5)**: Depends on T005 and T007. It checks that those edits stayed out of `core/`.
- **Polish (Phase 6)**: Depends on US1, US2, and US3.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. Test T004 fails, then T005 makes it pass. Independently testable without a browser.
- **User Story 2 (P1)**: Test T006 can be written as soon as Phase 2 is done. Implementation T007 waits until T005 has landed in `pages/public_inquiries/page.py`. Independently testable without a browser. The live distribution check is T011.
- **User Story 3 (P2)**: Starts after T005 and T007. No product code of its own. Independently testable by the empty `core/` diff and the shared unit tests.

### Within Each User Story

- T004 fails before T005. T006 fails before T007.
- US1 page edit finishes before the US2 page edit.
- US3 runs after both page edits.
- T011 runs after T010. T012 runs on the finished diff.

### Parallel Opportunities

- T002 can run in parallel with T001.
- T008 and T009 can run in parallel after T007.
- T004 and T006 touch different new test files. T006 still waits to be implemented until T005 is done, so do not implement T005 and T007 at the same time.

---

## Parallel Example: User Story 3

```text
# After T007, run together:
Task: "Confirm git diff -- core/ is empty"
Task: "pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py tests/unit/test_public_inquiries_grid_binding.py -q"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete T004 and T005.
3. Stop and run `tests/unit/test_public_inquiries_grid_wait.py`.
4. Screen 2 and Screen 4 still need the live run in T011 to prove the grids compare.

### Incremental Delivery

1. Setup and foundational confirmation leave product code unchanged.
2. User Story 1 removes the `AttributeError` on the grid wait.
3. User Story 2 stops the platform read from using the message-reception parent.
4. User Story 3 proves `core/` stayed untouched.
5. Polish runs the offline set, then the public inquiries sanity file.

### Parallel Team Strategy

One implementer owns `pages/public_inquiries/page.py` through T005 and then T007. A second person can write T006 while T005 is in progress, and can run T008 and T009 together after T007.

---

## Notes

- [P] tasks use different files or commands and do not edit `pages/public_inquiries/page.py` at the same time.
- [US1], [US2], and [US3] map to spec.md. Setup, foundational, and polish tasks have no story label.
- T004 and T006 are written to fail before their implementation tasks.
- Do not commit unless the user asks.
- The live gate needs the existing portal session. A load timeout is not a reason to edit the golden file.

---
description: "Task list for Marsal brand logo and visible text"
---

# Tasks: Marsal Brand Logo and Visible Text

**Input**: Design documents from `/specs/071-marsal-brand-logo/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/marsal-brand-logo.md, quickstart.md

**Tests**: No new test module. The gate is the existing `pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py -m sanity -v` (quickstart.md, SC-001). Fleet smoke is not a gate: `core/portal/`, `ReportShell`, and `navigate` are not edited. `tests/ui/marsal_dashboard/` is not edited. `tests/sanity/marsal_dashboard/yaml_screen.py` and `test_dashboard_sanity.py` change only if T007 shows the page cannot satisfy the current fold-compare.

**Organization**: US1 (P1) requires the sidebar logo image to be visible and loaded, and does not read brand phrases from that `<img>`. US2 (P1) finds each `brand` string in visible report text. Both edit `_read_brand` in `pages/marsal/page.py`, so US2 follows US1. The sanity file can stay red after US1 because the old whole-element text match is still in place until US2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1 or US2 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/marsal/page.py` (`MarsalPage`)
- Golden record: `data/marsel/db_sanity.yaml` (`dashboard.right_sidebar.brand` only; spelling `marsel`)
- Suite: `tests/sanity/marsal_dashboard/test_dashboard_sanity.py`
- Comparison: `tests/sanity/marsal_dashboard/yaml_screen.py` (`_fold_quotes`, `assert_dashboard_matches`)
- Contract: `specs/071-marsal-brand-logo/contracts/marsal-brand-logo.md`
- OFF-LIMITS: `data/marsel/db_sanity.yaml`, `core/portal/page.py`, `core/components/`, `tests/ui/marsal_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, `pages/authorities_status/`, `data/reshuyot/`, `specs/062-marsal-dashboard-sanity/`, `specs/070-screen7-gap-tab-scope/`, every other dashboard page and sanity suite

Do not switch git branches. Checkout stays `test/dashboards-sanity`. Comments added in `pages/marsal/page.py` stay English. Do not add Python literals `מרס"ל` or `מרכז סיוע לאזרח`. The existing `DASHBOARD_SEARCH_TERM = 'מרס"ל'` stays and is not proof of `brand.name`. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not read `alt`, `innerText`, or `textContent` of `div.imageContainer img` as `brand.name` or `brand.subtitle`. Empty `alt` is expected and is not a failure by itself.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the brand reader that already exists

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/071-marsal-brand-logo"`. Git checkout stays `test/dashboards-sanity`. Do not edit `specs/070-screen7-gap-tab-scope/`, `specs/062-marsal-dashboard-sanity/`, `data/marsel/db_sanity.yaml`, `core/`, or `tests/ui/marsal_dashboard/`.
- [X] T002 [P] Inventory without editing. In `data/marsel/db_sanity.yaml`, confirm `dashboard.right_sidebar.brand.name` is the single-quoted `'מרס"ל'` and `brand.subtitle` is `"מרכז סיוע לאזרח"`. In `pages/marsal/page.py`, confirm `MarsalPage` subclasses `ReportShell`, `DASHBOARD_SEARCH_TERM` is `'מרס"ל'`, `_fold` maps U+05F4 to `"`, `_quote_variants` builds those forms from its argument, `_read_brand` (about line 426) calls `_visible_phrase` for keys `name` and `subtitle`, and `_visible_phrase` (about line 437) walks `self.page.frames` and keeps a node only when `_fold(raw) == _fold(variant)` (about line 455). Confirm `_visible_phrase` has no other caller. Confirm `_read_mapping` routes a `brand` dict to `_read_brand` (about line 826). Confirm `expect` is already imported from `playwright.sync_api`. In `tests/sanity/marsal_dashboard/yaml_screen.py`, confirm `_fold_quotes` uses the same quote fold and `_assert_value` compares other strings with it. In `tests/sanity/marsal_dashboard/test_dashboard_sanity.py`, confirm `test_marsal_dashboard_matches_golden` calls `read_dashboard` then `assert_dashboard_matches`. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden brand leaves are unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Report-surface frames shared by the logo search and the text search

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/marsal/page.py`, add `_report_surface_frames(self)` on `MarsalPage`. Return the dashboard frame and its descendant frames, not the portal page. Resolve the dashboard frame with `self._dashboard_iframe().element_handle()` and that handle's `content_frame()`. Include every entry of `self.page.frames` that is that dashboard frame or has it as an ancestor through `parent_frame`. Skip `self.page.main_frame` unless it is the dashboard frame. If the handle or `content_frame()` is missing, return a one-item list containing `self._report_frame()`. Do not edit `core/portal/page.py`. Do not change `_read_brand` or `_visible_phrase` in this task. Docstring in English. Do not embed `מרס"ל` or `מרכז סיוע לאזרח`.

**Checkpoint**: The page can list report frames. Brand reading is still the old `_visible_phrase` path. The golden file is unchanged.

---

## Phase 3: User Story 1 - The sidebar logo is a loaded image (Priority: P1) 🎯 MVP

**Goal**: `_read_brand` requires a visible `div.imageContainer img` in the report surface with `naturalWidth > 0`, and does not take `brand.name` or `brand.subtitle` from that image.

**Independent Test**: After T005, `_read_brand` in `pages/marsal/page.py` resolves `div.imageContainer img` on the frames from T003, waits inside `self.timeout`, and raises `dashboard.right_sidebar.brand: sidebar logo image was not loaded (visible=..., naturalWidth=...)` when the image is missing, hidden, or still at width 0. The method does not read `alt`. The full sanity file may still fail on the text compare until US2.

### Implementation for User Story 1

- [X] T004 [US1] In `pages/marsal/page.py`, add `_sidebar_logo(self)` on `MarsalPage`. For each root from `_report_surface_frames`, collect visible `root.locator("div.imageContainer img")` nodes (`is_visible()`). If none are visible, return the locator from `self._report_frame().locator("div.imageContainer img").first` so the caller can report it missing. If one is visible, return that locator. If several are visible, drop an image whose ancestor `[class*='visualContainer']` contains `svg` and does not contain `[role='combobox']`. Among the rest, choose the image whose box center has the smallest horizontal distance to a visible `get_by_role("combobox")` box in `self._report_frame()`. If no combobox box exists, keep the first image that was not dropped as a chart image. Do not read `alt`, `innerText`, or `textContent`. Do not use `brand.name`, `brand.subtitle`, or `DASHBOARD_SEARCH_TERM` to choose the image. Docstring in English.
- [X] T005 [US1] In `pages/marsal/page.py`, at the start of `_read_brand`, require the logo from `_sidebar_logo` before the existing `name` / `subtitle` loop. `expect(logo).to_be_visible(timeout=self.timeout)`, then `expect.poll(lambda: logo.evaluate("el => el.naturalWidth || 0"), timeout=self.timeout).to_be_greater_than(0)`. `expect` is already imported. Do not call `sleep`, `wait_for_timeout`, or `networkidle`. On a missing locator, a hidden image, a timeout, or `naturalWidth` still 0, raise `AssertionError` with the text `dashboard.right_sidebar.brand: sidebar logo image was not loaded (visible=<bool>, naturalWidth=<int>)`. Read `naturalWidth` only for that message. Do not put `node["name"]` or `node["subtitle"]` into the returned dict in order to pass. Do not read `alt`. Leave the existing `_visible_phrase` loop in place for this task. Do not edit `data/marsel/db_sanity.yaml`, `tests/sanity/marsal_dashboard/yaml_screen.py`, or `tests/sanity/marsal_dashboard/test_dashboard_sanity.py`.

**Checkpoint**: A brand read fails when the sidebar logo is not a loaded image. Phrase matching is still whole-element equality via `_visible_phrase`. The golden file is unchanged.

---

## Phase 4: User Story 2 - Brand phrases are visible dashboard text (Priority: P1)

**Goal**: Each string on the `brand` node is found in visible report text outside the logo image, and the returned slice fold-compares to the YAML leaf.

**Independent Test**: `pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py -m sanity -v` after T006 and T007. `brand.name` and `brand.subtitle` match under `_fold_quotes`. A missing phrase still omits that key so the comparer raises `dashboard.right_sidebar.brand.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק`.

### Implementation for User Story 2

- [X] T006 [US2] In `pages/marsal/page.py`, add `_brand_visible_slice(self, text: str) -> str | None` and use it from `_read_brand` instead of `_visible_phrase`. Keep the T005 logo requirement first. Then walk `node.items()`. For each value that is a `str`, call `_brand_visible_slice(value)`. If it returns `None`, omit that key. If it returns a slice, store it under that key. Do not iterate a hardcoded pair of Hebrew phrases. Do not return the YAML argument itself when the screen shows a different quote form; return the on-screen slice. `_brand_visible_slice` collects `inner_text` from `body` on each root from `_report_surface_frames` (header and footer lines inside the report count). Do not read `self.page.locator("body")` and do not walk frames that `_report_surface_frames` excluded. Do not read `alt`, `innerText`, or `textContent` of `div.imageContainer img`. Join the body texts, run them through the same bidi strip as `_plain`, then `_fold`. `needle = _fold(text)`. If `needle` is empty or not contained in the folded text, return `None`. `_fold` replaces quotes one-for-one, so the index of `needle` in the folded string is the index of the slice in the bidi-stripped text. Return that slice. A longer line that contains the phrase is a match. Do not change `_visible_phrase` (it stays in the file, and `_read_brand` no longer calls it). Do not change `_fold` or `_quote_variants`. Do not edit `tests/sanity/marsal_dashboard/yaml_screen.py` in this task. Do not edit `data/marsel/db_sanity.yaml`. Do not embed `מרס"ל` or `מרכז סיוע לאזרח`.

**Checkpoint**: `_read_brand` checks the logo, then returns on-screen slices for the brand strings. The sanity gate has not been run yet.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Run the existing Marsal sanity gate and confirm the frozen files stayed frozen

- [X] T007 From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py -m sanity -v`. Pass means the dashboard comparison matches, including `brand.name` and `brand.subtitle`, and the brand read already required a visible logo with `naturalWidth > 0`. A missing phrase is `dashboard.right_sidebar.brand.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק`; fix `_brand_visible_slice` in `pages/marsal/page.py` and run the same command again. A logo failure is `dashboard.right_sidebar.brand: sidebar logo image was not loaded (visible=..., naturalWidth=...)`; fix `_sidebar_logo` or the wait in `_read_brand` and run the same command again. A non-brand `ui=` versus `golden=` mismatch is reported and not rewritten: do not edit `data/marsel/db_sanity.yaml`, and do not start a third run for that mismatch. Edit `tests/sanity/marsal_dashboard/yaml_screen.py` or `test_dashboard_sanity.py` only when the on-screen slice cannot satisfy the current `_fold_quotes` compare. Do not edit `core/` or `tests/ui/marsal_dashboard/`. Report the command and pass or fail. Result: failed in `result/runs/20261213_130902` (241.96s). `read_dashboard` returned, and the compare passed `right_sidebar.brand` (the file's brand block is `name` only) before failing on `dashboard.top_kpis[total_supplied_resource_items].value` (`ui=''` against golden `0`). That is a non-brand mismatch. The golden file was not edited. No second run.
- [X] T008 Confirm `data/marsel/db_sanity.yaml` has no diff. Confirm the only `מרס"ל` literal in `pages/marsal/page.py` is the existing `DASHBOARD_SEARCH_TERM`, and `מרכז סיוע לאזרח` does not appear in that file or in `tests/sanity/marsal_dashboard/`. Confirm `core/portal/page.py` and `specs/070-screen7-gap-tab-scope/` have no diff from this work. Do not switch git branches.

**Checkpoint**: The Marsal sanity test has been run. The golden file is unchanged. Screen 7 and `core/` are unchanged.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks US1 and US2.
- **User Story 1 (Phase 3)**: Depends on T003. No dependency on US2.
- **User Story 2 (Phase 4)**: Depends on T005. It edits `_read_brand` after the logo wait is in that method.
- **Polish (Phase 5)**: Depends on T006.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T003. Logo check only. Does not require the new text slice.
- **User Story 2 (P1)**: Starts after T005. Same file as US1, so it is not parallel with US1. The text helper does not change the logo wait.

### Within Each User Story

- US1: T004 (`_sidebar_logo`) before T005 (the wait inside `_read_brand`).
- US2: T006 adds `_brand_visible_slice` and switches `_read_brand` off `_visible_phrase` in one edit, after the logo wait from T005.
- No new test file is written before implementation. T007 runs the existing test after both stories.

### Parallel Opportunities

- T002 can run with T001 (read-only, different files).
- T004 and T005 touch `pages/marsal/page.py` and stay sequential.
- T006 touches that same file and stays after T005.
- T008 stays after T007 because T007 may still edit the page.

---

## Parallel Example: User Story 1

```text
# T001 and T002 only. US1 has no [P] tasks: both edits are pages/marsal/page.py.

T001: Confirm .specify/feature.json pins specs/071-marsal-brand-logo
T002: Inventory brand leaves and _read_brand without editing
```

US2 has no parallel task. `_brand_visible_slice` and the `_read_brand` call site are the same file.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: `_report_surface_frames`.
3. Complete Phase 3: sidebar logo visible and `naturalWidth > 0`.
4. **STOP and VALIDATE**: `_read_brand` raises the logo message when the image is missing or unloaded, and it does not read `alt`. The sanity comparison may still fail on brand text until US2.

### Incremental Delivery

1. Setup + Foundational → report frames are listed. Brand behavior is unchanged.
2. User Story 1 → logo load check is in `_read_brand`. Golden file still unchanged.
3. User Story 2 → brand strings come from visible report text. Then T007 runs the sanity gate.
4. T008 confirms the YAML, `core/`, and Screen 7 specs were not edited.

### Parallel Team Strategy

One developer. US1 and US2 both edit `pages/marsal/page.py`, so they stay in order T003 → T004 → T005 → T006 → T007.

---

## Notes

- [P] tasks = different files, no dependencies.
- [US1] and [US2] map to the two P1 stories in spec.md.
- The shippable gate is T007. US1 alone does not turn the sanity test green.
- Do not copy the golden phrases into Python. They arrive on the `brand` node from `load_dashboard()`.
- Commit only when the user asks.

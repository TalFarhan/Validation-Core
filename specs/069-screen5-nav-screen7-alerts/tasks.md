---
description: "Task list for the Screen 5 targets page and the Screen 7 alerts chart"
---

# Tasks: Screen 5 Targets Page and Screen 7 Alerts Table

**Input**: Design documents from `/specs/069-screen5-nav-screen7-alerts/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen5-targets-page.md, contracts/screen7-alerts-table.md, quickstart.md

**Tests**: The sanity modules already exist. Do not add a test file. US1 re-runs `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`. US2 re-runs `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`. US3 does not open the portal. Polish re-runs Screen 3 and Screen 6 because they share the Show as a table helpers. Polish does not run fleet smoke. `core/portal` and `core/components` are not edited.

**Organization**: Tasks follow user-story priority in spec.md. US1 (P1) leaves `הזנות יקל״ר מלאות לייצוא` before `בחירת משימות מתוך יעדים` is searched. That story is already in `pages/authorities_status/page.py`. US2 (P1) reads the alerts bar chart through the existing Show as a table helpers so `התרעות.table_data` includes `מטה יהודה`. US3 (P2) skips the menu when the grid is already visible and keeps the return inside `_read_menu_rows`. US1, US2, and US3 edit `pages/authorities_status/page.py`, so they stay sequential.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, or US3 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`AuthoritiesStatusPage`)
- Golden record (do not edit): `data/reshuyot/db_sanity.yaml`
- Existing Screen 5 test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`
- Existing Screen 7 test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`
- Assertion helper (do not edit): `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- Contracts: `specs/069-screen5-nav-screen7-alerts/contracts/screen5-targets-page.md`, `specs/069-screen5-nav-screen7-alerts/contracts/screen7-alerts-table.md`
- OFF-LIMITS: `core/portal/`, `core/components/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, `specs/068-screen7-total-screen3-exit/`

Do not switch git branches. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed `אספקת מים ומזון למשק חי`, `מטה יהודה`, `גליל עליון`, `5434`, `100`, or `חלקית` in `pages/authorities_status/page.py` as a selected option, a row, or a measure. The button caption `לצפייה ביעדים` is the targets control and may appear as that lookup. The menu labels `הצג כטבלה` and `חזרה לדוח` already live in `_show_table_pattern` and `_back_button_pattern`. Do not add a second copy. Comments inside edited functions stay English. Hebrew stays in the YAML and in the captions the reader looks up.

`_read_tab_section` (about line 10204) clicks `tab_name` and `time_range_filter`. When both a time range and a distinctive header exist, `use_header_visual` (about line 10234) calls `_visual_for_headers` and `_read_header_rows`. If that returns no rows it raises `התרעות.table_data: header was not visible` (about line 10242 and again about line 10269). The visual under `התרעות` and `מתחילת המלחמה` is a bar chart, so that header is absent until Show as a table. `_read_menu_rows` (about line 8720) already calls `_open_show_as_table` (about line 4749) and `_back_to_report` (about line 4678) in `try` / `finally`. `_menu_host` (about line 8699) returns the first visible grid, which is the compliance or daily-trend stand-in. Do not pass it for this tab.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record both failure sites

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/069-screen5-nav-screen7-alerts"`. Git checkout stays `main`. Do not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, or `specs/068-screen7-total-screen3-exit/`.
- [X] T002 [P] Inventory without editing `pages/authorities_status/page.py` or `data/reshuyot/db_sanity.yaml`. Confirm `apply_block_filters` calls `_ensure_targets_page` before `בחירת_משימות_מתוך_יעדים` is searched. Confirm `_read_tab_section` raises `header was not visible` on the `use_header_visual` branch and does not call `_read_menu_rows` there. Confirm `_read_menu_rows` calls `_open_show_as_table` and `_back_to_report` in `finally`. Confirm `_menu_host` returns the first visible grid. In `data/reshuyot/db_sanity.yaml`, confirm `dashboard.screen_5_tasks_and_targets.title` is `הזנות יקל"ר מלאות לייצוא`, `filters.בחירת_משימות_מתוך_יעדים` lists `אספקת מים ומזון למשק חי`, and `dashboard.screen_7_educational_institutions.bottom_tabs_section.alerts` has `tab_name: "התרעות"`, `time_range_filter: "מתחילת המלחמה"`, and a first row `רשות: "מטה יהודה"` with `מתחילת_המלחמה: 5434`.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Keep the shared readers fixed before the alerts miss path changes

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, leave these functions as they are for the rest of this slice: `open_screen_4`, `open_screen_6`, `open_screen_7`, `open_screen_by_title`, `wait_for_block_idle`, `_block_ready_locator`, `_click_page_nav`, `_read_section`, `_read_screen3_visible`, `_read_screen3_table`, `_menu_host`, `_grid_for_headers`, `_grid_containing_header`, `_header_folds`, `_identity_keys`, `_align_record`, `_select_date_range`, `_header_dates`, `read_screen_5_metrics`, `read_screen_7_metrics`, `_open_show_as_table`, `_click_show_table_in_any_frame`, `_read_menu_rows`, `_back_to_report`, `_leave_show_as_table`, `_chart_candidates`, `_largest_plot`, and `_chart_host`. Later edits may add `_open_tab_chart` and may change only the `use_header_visual` branch of `_read_tab_section`. They call `_read_menu_rows`. They do not rewrite it.

**Checkpoint**: Screen 4, Screen 6, Screen 7's other sections, the Screen 3 grid zip, and the shared Show as a table helpers stay. The alerts branch still raises `header was not visible`.

---

## Phase 3: User Story 1 - Screen 5 selects the task on the targets page (Priority: P1) 🎯 MVP

**Goal**: Before any option of `בחירת משימות מתוך יעדים` is searched, the active page is the targets page. The export caption is not that page. `אספקת מים ומזון למשק חי` is then selected from the golden list, and `table_data` plus `show_as_table_summary` still match.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`

### Implementation for User Story 1

- [X] T004 [US1] Add `_active_page_caption(self) -> str` on `AuthoritiesStatusPage` in `pages/authorities_status/page.py`, next to `_block_page_name`. The docstring is English. In `self._report_frame()`, walk `_SCREEN_2_NAV_ROLES` the way `_click_page_nav` does. A control is the active page only when `aria-selected` is `true` or `aria-current` is `page` or `true`. Read `aria-label`, then inner text, then `title`, and strip a leading `ניווט בין עמודים` or `Page navigation` the way `_click_page_nav` already splits that prefix. Return that page part. If no control is selected, look only in the top 72px of `self._report_content_frame()` for a visible element whose computed font-weight is at least 600 and whose quote-folded text equals `_fold_quotes(self._block_title)`. Return that text. An unbold copy, a page-rail item below that band, and `_block_ready_locator()` do not count. If neither source matches, return `""`. Do not hardcode the export title.
- [X] T005 [US1] Add `_ensure_targets_page(self, block: dict) -> None` on `AuthoritiesStatusPage` in `pages/authorities_status/page.py`. The docstring is English. From `apply_block_filters`, call it once when the filter key is `בחירת_משימות_מתוך_יעדים`, before the first label of that key is passed to `_select_block_label`. Other keys do not call it. Let `caption` be `_active_page_caption()`. When `caption` is non-empty and `_fold_quotes(caption) == _fold_quotes(self._block_title)`, click the visible button in `self._report_frame()` whose folded accessible name is `לצפייה ביעדים`. Then `expect` until `_active_page_caption()` is empty or its folded text differs from `_block_title`, and until `_filter_host(self._filter_role_name("בחירת_משימות_מתוך_יעדים"))` is visible. The timeout is `self.timeout`. If the folded caption still equals `_block_title` when that wait ends, raise `AssertionError` naming the caption and `לצפייה ביעדים`, and do not search. When the caption was already different, or was empty, do not click the button. If `block.get("date")` is a list of two dates and `_header_dates()` does not contain both `_canon_date` values, call `_select_date_range` with those two dates before returning.
- [X] T006 [US1] In `_select_titled_checkbox` in `pages/authorities_status/page.py`, add `host_only: bool = False`. The default path is unchanged. When `host_only` is true, search only `_filter_host(role_name)`, use only `input[placeholder='חיפוש']` inside that host, and do not append the report frame as a root. In `_select_block_label`, when `key == "בחירת_משימות_מתוך_יעדים"`, `_ensure_targets_page` has already run from T005. Before the checkbox call, `expect` a visible `[class*='slicerItem'], [role='checkbox']` inside that host whose text makes `_checkbox_score(value, shown)` at least 8. The probe may use the first 12 characters of `value` when `value` is longer than 12. The timeout is `self.timeout`. Then call `_select_titled_checkbox(role_name, value, host_only=True)`. Do not put the golden option text in the page. Other slicer keys keep `host_only=False`.
- [X] T007 [US1] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`. Pass means the task slicer selects every golden label, including `אספקת מים ומזון למשק חי`, and `table_data` and `show_as_table_summary` still match `dashboard.screen_5_tasks_and_targets`. The assertion `had no option 'אספקת מים ומזון למשק חי'` is still a failure. If it fails, read the assertion text and `screenshot.png` under `result/runs/<stamp>/authorities_status/screen5/`. The header caption at the failure is the page that was searched. Fix only `_active_page_caption`, `_ensure_targets_page`, or the `host_only` branch in `pages/authorities_status/page.py`, and run the same command once more. Do not edit `data/reshuyot/db_sanity.yaml`. Do not edit `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py` or `tests/sanity/authorities_status_dashboard/yaml_screen.py`. Do not start a third run. Report the command and pass or fail.

**Checkpoint**: Screen 5 searches the task slicer on the targets page. The golden file is unchanged.

---

## Phase 4: User Story 2 - The alerts chart is read through Show as a table (Priority: P1)

**Goal**: After `התרעות` and `מתחילת המלחמה`, if no grid already shows `מתחילת המלחמה`, Show as a table opens on the alerts chart. `alerts.table_data` includes `מטה יהודה` and that row's `מתחילת_המלחמה` measure. The report view is restored. Compliance and the daily trend still match.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

### Implementation for User Story 2

- [X] T008 [US2] `_distinctive_headers` and `_visual_for_headers` are already on `AuthoritiesStatusPage` in `pages/authorities_status/page.py`. Leave their match rules. A grid that only shares `רשות` is not eligible. Do not hardcode `מתחילת המלחמה`. Do not change `_grid_for_headers` or `_grid_containing_header`.
- [X] T009 [US2] `_read_header_rows` is already on `AuthoritiesStatusPage` in `pages/authorities_status/page.py`. Leave it as the reader for a grid that already exposes the distinctive header. It stores the row header on the identity key and the measure on the matched schema key through `_align_record`. Do not call it for the bar chart.
- [X] T010 [US2] In `pages/authorities_status/page.py`, add `_open_tab_chart(self) -> Locator` next to `_chart_candidates`. The docstring is English. Start from `_chart_candidates()`. Keep a container only when it has a visible `svg` or `canvas` whose box is at least 120 by 80. Drop a container that contains a visible `grid`, `table`, or `treegrid`. Among the rest, return the one with the greatest `bounding_box()["y"]` (the bottom-tab chart, not the donut and not the daily trend). If none qualify, raise `AssertionError` with the words `alerts chart was not visible`. Do not call `_menu_host`. Do not copy `_open_show_as_table`.
- [X] T011 [US2] In the `use_header_visual` branch of `_read_tab_section` in `pages/authorities_status/page.py`, keep `_visual_for_headers` and `_read_header_rows` when that call returns rows. When `grid is None`, replace the immediate `header was not visible` raise with `raw_rows = self._read_menu_rows(self._open_tab_chart(), str(spec["tab_name"]))`. Do not call `_menu_host`, `_open_show_as_table`, or `_back_to_report` from this branch. `_read_menu_rows` already opens `הצג כטבלה`, waits inside `self.timeout`, reads `_read_open_export_rows`, and returns with `חזרה לדוח` from `finally`. Leave the later `if use_header_visual and not details: raise AssertionError(... header was not visible)` in place so an export grid that still lacks the distinctive header fails by name. Do not call `_read_labeled_bars` on this branch. Leave the `else` branch (tabs with no `time_range_filter`) unchanged. Do not edit `_read_section`.
- [ ] T012 [US2] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`. Pass means `bottom_tabs_section.alerts.table_data` includes the golden row `רשות` `מטה יהודה` with `מתחילת_המלחמה` `5434`, `pikud_haoref_compliance.table_data` and `daily_trend_summary.table_data` still match, and the run is back on the report view after the alerts read. `התרעות.table_data: header was not visible` and `ui=[(('רשות', 'גליל עליון'),)]` on the alerts path are still failures. If it fails, read the assertion path. The screenshot under `result/runs/<stamp>/authorities_status/screen7/` is the last tab, not the alerts table. Fix only `_open_tab_chart` or the `use_header_visual` branch in `pages/authorities_status/page.py`, and run the same command once more. Do not edit `_open_show_as_table`, `_read_menu_rows`, `_back_to_report`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`, or `tests/sanity/authorities_status_dashboard/yaml_screen.py`. Do not start a third run. Report the command and pass or fail.

**Checkpoint**: Screen 7 alerts rows come from Show as a table on the alerts chart. Compliance and the daily trend are unchanged.

---

## Phase 5: User Story 3 - An alerts grid that is already visible is not switched (Priority: P2)

**Goal**: A grid that already shows `מתחילת המלחמה` is read without Show as a table. A slow menu stays inside the page timeout. Leaving the export view cannot be skipped.

**Independent Test**: No portal run. The Screen 7 check in T012 covers the live chart. This phase only checks the guards in `pages/authorities_status/page.py`.

### Implementation for User Story 3

- [X] T013 [US3] In the `use_header_visual` branch of `_read_tab_section` in `pages/authorities_status/page.py`, call `_read_menu_rows` only when `_rows_carry_measure` is false. A grid that already returns the distinctive measure, including a one-row grid, stays on `_read_header_rows` and does not call `_open_tab_chart`. The filter button `מתחילת המלחמה` is not that grid. The branch still does not call `_menu_host`. Do not open the portal.
- [X] T014 [US3] In `pages/authorities_status/page.py`, read `_read_menu_rows`. Confirm the `finally` calls `_back_to_report` whenever `_open_show_as_table` has run, including when the row read raises, and that the wait is `_export_back_visible(self.timeout)` with no `sleep`. The alerts branch from T011 must call `_read_menu_rows` only. It must not add a second context-menu click or a second `חזרה לדוח` click. If that `finally` is missing, restore it inside `_read_menu_rows` rather than copying it into `_read_tab_section`. Do not open the portal.

**Checkpoint**: An already-visible alerts grid is not switched. The chart path still returns through `_back_to_report`.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Keep the slice inside the page object and confirm the shared menu helpers still serve the other screens

- [X] T015 Confirm the diff for this slice edits only `pages/authorities_status/page.py` plus specs under `specs/069-screen5-nav-screen7-alerts/`. Confirm it does not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, or `specs/068-screen7-total-screen3-exit/`. Confirm `pages/authorities_status/page.py` contains no new literal `אספקת מים ומזון למשק חי`, `מטה יהודה`, `גליל עליון`, or `5434` used as a selected option, a row, or a measure. The button lookup `לצפייה ביעדים` may be present. Confirm comments added on `_open_tab_chart` and the edited `use_header_visual` branch are English. Confirm `_read_section`, `_grid_for_headers`, `_read_screen3_visible`, `_open_show_as_table`, `_read_menu_rows`, `_back_to_report`, `read_screen_5_metrics`, and `read_screen_7_metrics` are unchanged. Fleet smoke is not required.
- [ ] T016 From the repo root, after T012 has passed, run `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v` and then `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`. A failure means the shared Show as a table helpers were edited. Restore `_open_show_as_table`, `_read_menu_rows`, and `_back_to_report` in `pages/authorities_status/page.py` and run the failing file once more. Do not edit the tests or the golden file. Do not start a third run of either file. Report each command and pass or fail.
- [X] T017 [P] Read `specs/069-screen5-nav-screen7-alerts/quickstart.md` and confirm T007 and T012 are the two gates named there, and that T016 is the surrounding Screen 3 and Screen 6 regression. Do not start another portal run from this task.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately. Already complete.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story. Already complete.
- **User Story 1 (Phase 3)**: Depends on Foundational. No dependency on US2 or US3. Already complete.
- **User Story 2 (Phase 4)**: Depends on Foundational. The header helpers from T008 and T009 stay. T010 and T011 are the remaining work. Start after US1 because both edit `pages/authorities_status/page.py`.
- **User Story 3 (Phase 5)**: Depends on T011. It only checks guards in the methods US2 added.
- **Polish (Phase 6)**: Depends on US1, US2, and US3. T016 also depends on T012 passing.

### User Story Dependencies

- **User Story 1 (P1)**: After Foundational. Screen 5 only. Does not read the alerts chart.
- **User Story 2 (P1)**: After Foundational. Screen 7 alerts only. Does not click `לצפייה ביעדים`.
- **User Story 3 (P2)**: After US2. Same alerts branch. No new portal run.

### Within Each User Story

- US1: caption, then the targets wait, then the host-only search, then the Screen 5 pytest. Done.
- US2: keep the existing header readers, add `_open_tab_chart`, switch the miss path to `_read_menu_rows`, then the Screen 7 pytest.
- US3: already-visible guard, then the `finally` and timeout guard. No pytest.

### Parallel Opportunities

- T002 can run beside T001. T002 does not edit files. Both are done.
- T017 can run beside T015. T017 only reads `specs/069-screen5-nav-screen7-alerts/quickstart.md`.
- T004 through T014 edit `pages/authorities_status/page.py` and stay sequential.
- T016 is a portal run. Do not run it beside T012 or beside another sanity file.

---

## Parallel Example: Setup

```text
Task: "Confirm .specify/feature.json pins specs/069-screen5-nav-screen7-alerts"
Task: "Inventory _read_tab_section, _read_menu_rows, and the two golden blocks without editing"
```

User Story 1, User Story 2, and User Story 3 have no parallel tasks. Each implementation step edits `pages/authorities_status/page.py` or checks the edit that came before it.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: leave the shared readers in `pages/authorities_status/page.py` as they are.
3. Complete Phase 3: reach the targets page before the task search, then run Screen 5.
4. **STOP and VALIDATE**: `אספקת מים ומזון למשק חי` is selected and the Screen 5 block still matches.

US1 is already checked. The next increment is US2.

### Incremental Delivery

1. Setup, the do-not-edit fence, and User Story 1 are already in the page.
2. User Story 2 opens Show as a table on the alerts chart when `מתחילת המלחמה` is not already a grid header, then returns to the report. Screen 7 is that check.
3. User Story 3 confirms an already-visible grid is not switched and that `_read_menu_rows` still leaves the export view.
4. Polish checks the diff, then Screen 3 and Screen 6. It does not run fleet smoke.

### Parallel Team Strategy

One implementer. The targets guard and the alerts reader are the same page object, and each sanity check uses the portal. Do not split T006 and T011 across two edits that land separately.

---

## Notes

- [P] is only on T002 and T017. Every other task is sequential.
- [US1], [US2], and [US3] map to spec.md. Setup, Foundational, and Polish have no story label.
- The Screen 5 test already encodes the task list. The Screen 7 test already encodes `מטה יהודה` and `5434`. Do not copy those into the page as the read result.
- A search that runs while the header caption equals `_block_title` is a failure of the guard. The export title stays in the YAML.
- `header was not visible` after T011 means the alerts chart was not switched, or the export grid still lacked `מתחילת המלחמה`. `ui` of only `גליל עליון` on `alerts.table_data` means `_menu_host` was used. Compliance and the daily trend are allowed to return that authority on their own headers.
- Commit after each task or logical group only when the user asks for a commit.

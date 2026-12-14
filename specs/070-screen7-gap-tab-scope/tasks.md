# Tasks: Screen 7 Split Grid and Gap Tab

**Input**: Design documents from `/specs/070-screen7-gap-tab-scope/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: No new test module. The gate is the existing Screen 7 sanity test in `quickstart.md`. `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` is edited only when that test still fails after the page reads the right cells. Fleet smoke is not a gate: `navigate`, `core/portal`, and `ReportShell` stay unchanged.

**Organization**: Tasks follow spec.md user-story order. The live test is one function, `test_authorities_screen7_matches_golden`, and `_read_tab_section` reads `alerts` before `gap_reasons_breakdown`. A red alerts header stops the run before the gap row is compared. Land the alerts tasks before treating the gap assertion as observed.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Domain page: `pages/authorities_status/page.py`
- Golden file (do not edit): `data/reshuyot/db_sanity.yaml`
- Sanity test: `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`
- Comparator (do not edit): `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- Contracts: `specs/070-screen7-gap-tab-scope/contracts/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this feature and keep the golden contract outside the diff

- [ ] T001 Confirm `.specify/feature.json` `feature_directory` is `specs/070-screen7-gap-tab-scope` and leave the git checkout on `main` (do not create or switch branches)
- [ ] T002 [P] Leave `data/reshuyot/db_sanity.yaml` unchanged, including `bottom_tabs_section.alerts` first row `רשות: "מטה יהודה"` / `מתחילת_המלחמה: 5434` and `gap_reasons_breakdown` first row `פער: "סיום לימודים"` / `פער_מופיע: 1`
- [ ] T003 [P] Leave `tests/sanity/authorities_status_dashboard/yaml_screen.py` and every file under `core/` unchanged (`yaml_screen._plain` already strips commas, so painted `5,434` matches golden `5434`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Freeze the shared readers and the tab loop that every story edits around

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 In `pages/authorities_status/page.py`, do not modify `_open_show_as_table`, `_click_show_table_in_any_frame`, `_read_menu_rows`, `_read_open_export_rows`, `_back_to_report`, `_menu_host`, `_open_tab_chart`, `_read_section`, or `_read_table_rows` (screens 1–6, compliance, and the daily trend call these)
- [ ] T005 In `pages/authorities_status/page.py` `_read_tab_section`, keep `expected.items()` order (`alerts`, then `gap_reasons_breakdown`, then `institutions_analysis`), `_click_named` plus `wait_for_block_idle` for each `tab_name` and for `time_range_filter`, and `_confirm_label` only for `secondary_time_range` (`שבוע אחרון` is not clicked)

**Checkpoint**: Helpers and tab order are intact. Story edits stay inside `_read_tab_section` (a private helper on the same page is allowed only for the open split-grid search or the gap mismatch text).

---

## Phase 3: User Story 1 - Gap reasons come from the open tab (Priority: P1) 🎯 MVP

**Goal**: After `פילוח סיבות לפערי פתיחה` is clicked, and before `נתוני פתיחת מוס"ח` is clicked, `פער` and `פער_מופיע` come from that tab's grid. `סיום לימודים` is `1` because that cell is `1`. The institutions grid and the lower summary cards are not read.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v` reports `gap_reasons_breakdown` matching the golden block, including `פער_מופיע` `1` for `סיום לימודים` and `0` for the other eight labels. This assertion is reached only after the alerts branch returns to the report (User Story 2).

### Implementation for User Story 1

- [ ] T006 [US1] In `pages/authorities_status/page.py` `_read_tab_section` `else` branch, during the `פילוח סיבות לפערי פתיחה` iteration, accept a grid only when that same grid shows both schema headers `פער` and `פער_מופיע` (use `_header_folds` / `_filter_role_name`; do not hardcode `1`)
- [ ] T007 [US1] In `pages/authorities_status/page.py` `_read_tab_section`, reject for the gap iteration a grid with zero column headers, the institutions matrix (`סה"כ` / a visible `12` without the gap pair, including `נתוני פתיחת מוס"ח`), and summary cards with no gap column headers (`כל הרשויות`, `שינוי מגמה חיובי`)
- [ ] T008 [US1] In `pages/authorities_status/page.py` `_read_tab_section`, do not call `_read_labeled_bars` to fill `פער_מופיע` for the gap tab, and do not call `_read_menu_rows(self._menu_host())` when that host fails the gap header pair (those paths are what write `0` today)
- [ ] T009 [US1] In `pages/authorities_status/page.py` `_read_tab_section`, when the selected grid does not cover `פער` and `פער_מופיע`, raise an assertion that includes that grid's column headers and the values on the row whose identity is `סיום לימודים`; do not substitute `1` and keep the comment English

**Checkpoint**: The gap iteration reads only the gap matrix. Institutions is still unread at this point in the loop.

---

## Phase 4: User Story 2 - Alerts and institutions analysis stay on their readers (Priority: P1)

**Goal**: `התרעות` with `מתחילת המלחמה` returns `מטה יהודה` under `מתחילת_המלחמה`. While Show as a table is open, the split grid is found in the active report view, then `< חזרה לדוח` runs. `נתוני פתיחת מוס"ח` still returns `סיום לימודים` / `גליל עליון` / `סהכ` `12`.

**Independent Test**: The same Screen 7 pytest passes `alerts.table_data` (first row `מטה יהודה`, measure `5434`, painted `5,434` allowed) and `institutions_analysis`. The failure text `visuals=` from `_visuals_under_tab` is gone. The report view is back before the gap tab click.

### Implementation for User Story 2

- [ ] T010 [US2] In `pages/authorities_status/page.py` `_read_tab_section` `use_header_visual` branch, when a grid inside `_visuals_under_tab(tab_name)` passes `_grid_matches_distinctive` for `_distinctive_headers(schema)`, read it with `_read_header_rows` and do not open Show as a table
- [ ] T011 [US2] In `pages/authorities_status/page.py` `_read_tab_section`, when that under-tab grid is absent, call `_open_show_as_table(self._open_tab_chart(), tab_name)` and do not call `_read_menu_rows` or pass `_menu_host()` (that helper returns to the report before the split grid can be read, and it does not search `_export_search_roots`)
- [ ] T012 [US2] In `pages/authorities_status/page.py` `_read_tab_section`, inside `try` after the menu returns, require the back control visible (`< חזרה לדוח` / `Back to report`, leading `<` already handled by `_back_label_text`) and locate a visible `grid`, `table`, or `treegrid` on `_export_search_roots()` whose headers expose `מתחילת_המלחמה`; do not use `_visuals_under_tab` or `_describe_tab_visuals` for this open view; read the grid with `_read_header_rows`, then `_rows_with_measure` and `_align_record`
- [ ] T013 [US2] In `pages/authorities_status/page.py` `_read_tab_section`, call the existing `_back_to_report(tab_name)` from `finally` only after the split-grid read returns or the header failure text is built; do not add a second back-button clicker; if `_open_show_as_table` raises before the view opens, do not click a back control that is absent
- [ ] T014 [US2] In `pages/authorities_status/page.py` `_read_tab_section`, keep the raise `{tab_name}.table_data: header was not visible` when the detail rows lack the distinctive measure, and include column headers collected inside the `try` from the open view instead of an empty `visuals=` string
- [ ] T015 [US2] In `pages/authorities_status/page.py` `_read_tab_section` `else` branch, keep `institutions_analysis` on its own schema (`סיבות_לפערי_פתיחה`, `רשות`, `סהכ`, and the status columns) so the institutions grid with `סהכ` `12` is accepted only after `נתוני פתיחת מוס"ח` is clicked, and the golden row `סיום לימודים` / `גליל עליון` / `סהכ` `12` still matches

**Checkpoint**: Alerts returns to the report with the war-to-date column. Institutions still matches. Shared menu helpers are untouched.

---

## Phase 5: User Story 3 - A late tab grid is still the active tab (Priority: P2)

**Goal**: If the gap grid is not painted on the first look, the reader waits inside the page timeout for `פער` and `פער_מופיע` in the active region. It does not take another frame grid during that wait. If no region can be resolved, the frame search still runs and still requires the active schema.

**Independent Test**: The same Screen 7 pytest passes `gap_reasons_breakdown` when the gap matrix appears after the tab click. A resolved empty region does not lock onto `פער_מופיע` from another visual before the wait ends.

### Implementation for User Story 3

- [ ] T016 [US3] In `pages/authorities_status/page.py` `_read_tab_section` gap path, when the active tab region is known and the header pair is not visible yet, wait inside `self.timeout` (existing `_await_active_tab_root` or the same `expect` policy) for one grid in that region that shows both `פער` and `פער_מופיע`; do not scan the report frame for `פער_מופיע` during the wait; do not add `sleep`, `wait_for_timeout`, or `networkidle`
- [ ] T017 [US3] In `pages/authorities_status/page.py` `_read_tab_section`, run the full-frame grid search only when no tab region resolves, or when the in-region wait ends with no grid that covers the active schema; accept a frame grid only when it covers that schema (gap pair, or the institutions schema on the institutions iteration); leave `_read_section` and `_read_table_rows` on today's one-header match

**Checkpoint**: A late gap grid is the one that is read. Compliance and the daily trend are unchanged.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Prove the three bottom tabs and confirm screens 1–6 still pass

- [ ] T018 In `pages/authorities_status/page.py`, confirm every comment added for this pass is English and that T004's helpers plus `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/yaml_screen.py`, and `core/` have no diff
- [ ] T019 Run `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v` from the repo root and require `alerts`, `gap_reasons_breakdown`, and `institutions_analysis` to pass (`specs/070-screen7-gap-tab-scope/quickstart.md`)
- [ ] T020 Only if T019 fails after the page reads the correct cells and the failure is in `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` itself, adjust that test without changing golden values in `data/reshuyot/db_sanity.yaml`, then re-run T019; otherwise leave the test file unchanged
- [ ] T021 After T019 is green, run `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational. Edits the `else` branch of `_read_tab_section`
- **User Story 2 (Phase 4)**: Depends on Foundational. Edits the `use_header_visual` branch of the same method. Implement this phase before using the Screen 7 pytest to judge User Story 1, because the test raises on alerts before it compares the gap block
- **User Story 3 (Phase 5)**: Depends on User Story 1's gap selection (T006–T009). It is the wait and the fallback around that selection
- **Polish (Phase 6)**: Depends on User Stories 1–3

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. No dependency on User Story 2's code, but the shared pytest cannot show it until User Story 2 stops raising `header was not visible`
- **User Story 2 (P1)**: Starts after Phase 2. Does not require the gap rejection. Institutions acceptance (T015) must not undo T007
- **User Story 3 (P2)**: Starts after User Story 1. Does not change the alerts `try` / `finally`

### Within Each User Story

- T006 before T007 before T008 before T009 (same branch, each tightens the previous)
- T010 before T011 before T012 before T013 before T014 (open the view only when the in-place grid is absent; return only after the read)
- T015 after T007 so the institutions schema is not rejected on its own iteration
- T016 before T017
- T018 before T019 before T020 before T021

### Parallel Opportunities

- T002 and T003 can run with T001 (different files, no code dependency)
- T006–T017 all edit `pages/authorities_status/page.py` and are not parallel
- T019 and T021 are sequential: Screen 7 first, then screens 1–6

---

## Parallel Example: Setup

```text
Task: "T002 Leave data/reshuyot/db_sanity.yaml unchanged"
Task: "T003 Leave tests/sanity/authorities_status_dashboard/yaml_screen.py and core/ unchanged"
```

User Stories 1–3 are one page method. Do not split them across parallel editors.

---

## Implementation Strategy

### MVP First

1. Complete Phase 1 and Phase 2
2. Complete Phase 4 (User Story 2) so Show as a table is read and the report view returns
3. Complete Phase 3 (User Story 1) so the next tab is the gap grid
4. **STOP and VALIDATE**: Run T019. `alerts` and `gap_reasons_breakdown` must match
5. Complete Phase 5 (User Story 3) if the gap grid is late or the frame fallback still selects another visual
6. Complete T015's institutions check inside T019, then T021

User Story 1 is the spec's first story. The smallest slice the existing test can finish is User Story 2 plus User Story 1, because `test_authorities_screen7_matches_golden` reads the whole screen in tab order.

### Incremental Delivery

1. Setup + Foundational → frozen helpers and tab order
2. User Story 2 → alerts column is read; `חזרה לדוח` runs after the read
3. User Story 1 → `פער_מופיע` `1` on `סיום לימודים`; rejected grids are logged, not substituted
4. User Story 3 → late paint still uses that gap grid
5. Polish → Screen 7 green, then screens 1–6

### Parallel Team Strategy

Not available for the page edits. One owner for `pages/authorities_status/page.py`. T002 and T003 are the only parallel checks, and they are "do not edit."

---

## Notes

- [P] tasks = different files, no dependencies
- [US1], [US2], and [US3] map to spec.md stories in that order
- Do not hardcode `מטה יהודה`, `5434`, `5,434`, `גליל עליון`, `1`, or `12` as returned cell values. `סיום לימודים` may appear only in the gap mismatch text (T009)
- Comments added in `pages/authorities_status/page.py` stay English
- Fleet smoke (`tests/ui/fleet_dashboard/`) is out of scope

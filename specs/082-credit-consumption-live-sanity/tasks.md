---
description: "Task list for the credit consumption live sanity readers"
---

# Tasks: Credit Consumption Live Sanity Readers

**Input**: Design documents from `/specs/082-credit-consumption-live-sanity/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen1-readers.md, contracts/export-table-scroll.md, quickstart.md

**Tests**: Spec 082 does not require new browser-free unit tests. Independent checks are source reads of the frame bind, live titles, skip guards, export scroll, and `\xa0` fold, plus the live credit sanity suite and credit smoke. This slice does not edit `core/portal`, `ReportShell`, or shared navigation. Fleet smoke is a completion gate only when `core/` has a diff (T022). A portal or report-ready timeout is environment. Do not edit the golden file to make a live run pass.

**Organization**: US1 (P1) rebinds KPI and slicers to `_report_frame()` and copies live KPI titles. US2 (P1) points chart readers at live visual titles. US3 (P1) scrolls the export grid and folds `\xa0`. US4 (P2) retries one catalog timeout, then fixes credit-page waits only if it repeats. US5 (P2) keeps credit smoke and `verify_freshness` unchanged. US1, US2, and US3 edit `pages/credit_consumption/credit_consumption_page.py`, so those page edits run in order. Skip-guard edits in `tests/sanity/credit_consumption_dashboard/test_data_validation.py` also run in story order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, US3, US4, or US5 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/credit_consumption/credit_consumption_page.py` (`__init__`, `_KPI_SPECS`, `TRENDS_CHART`, `_TRENDS_TITLE`, `AUTHORITY_CHART`, `ALERTS_CHART`, `read_kpi_metrics`, `read_daily_trends`, `read_expenses_by_authority`, `read_daily_alerts`, `read_export_table`, `_plain_cell`, `_visible_table_rows`, `_report_frame`)
- Re-export, read and not edited unless the import breaks: `pages/credit_consumption/page.py`
- Sanity tests: `tests/sanity/credit_consumption_dashboard/test_data_validation.py` (`_assert_nested`, `_assert_golden_rows`, `_index_rows`)
- Golden file, read and not edited: `data/credit/db_sanity_purim2026.yaml`
- Live gate: `tests/sanity/credit_consumption_dashboard/test_data_validation.py`
- Smoke: `tests/ui/credit_consumption_dashboard/`
- Contracts: `specs/082-credit-consumption-live-sanity/contracts/screen1-readers.md`, `specs/082-credit-consumption-live-sanity/contracts/export-table-scroll.md`
- Evidence: `result/runs/20261223_133625/`
- OFF-LIMITS: `core/`, `data/credit/db_sanity_purim2026.yaml`, `pages/marsal/`, `pages/authorities_status/`, `pages/hosen_status/`, fleet, alerts, status picture, `verify_freshness`, `specs/044-credit-consumption-sanity/`, `specs/046-credit-ui-validation/`, `specs/081-marsal-row-pair-read/`

Do not switch git branches. Checkout stays `fix/credit_consumption`. Comments added in the edited Python stay English. Do not invent Hebrew titles. Copy painted titles from the live report. Do not filter out `מגאר`. Do not broaden skips to hide a broken reader. Do not change `LOAD_TIMEOUT_MS`. Do not parse SVG or tooltips. Keep `quantity` as `int` and `amount` as a comma-formatted string such as `"1,944.97"`. Keep the export key `(transaction_date, authority_name, sub_category)`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record why the last live run failed or skipped

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/082-credit-consumption-live-sanity"`. Git checkout stays `fix/credit_consumption`. Confirm `.cursor/rules/specify-rules.mdc` points at `specs/082-credit-consumption-live-sanity/plan.md`. Do not edit `specs/044-credit-consumption-sanity/`, `specs/046-credit-ui-validation/`, `specs/081-marsal-row-pair-read/`, `core/`, or `data/credit/db_sanity_purim2026.yaml`.
- [X] T002 [P] Inventory without editing. In `pages/credit_consumption/credit_consumption_page.py`, confirm `__init__` sets `self.dashboard = page.frame_locator("main iframe")` and constructs `KPI` and `Slicer` on that host. Confirm `navigate()` / `READY_VISUAL` use `_report_frame()`. Confirm `TRENDS_CHART = "מגמת הוצאות"` and `_TRENDS_TITLE = "סכום הוצאות לפי יום בשבוע"`. Confirm `read_daily_trends()` calls `_show_as_table_rows(self.TRENDS_CHART)`. Confirm `AUTHORITY_CHART = "הוצאות לפי רשות"` and `ALERTS_CHART = "התרעות לפי תאריך"`. Confirm `read_export_table()` reads `_visible_table_rows()` only. Confirm `_plain_cell` strips bidi marks and does not replace `\xa0`. In `tests/sanity/credit_consumption_dashboard/test_data_validation.py`, confirm `_assert_nested` skips on a falsy map and `_assert_golden_rows` skips on `if not actual`. Confirm run `result/runs/20261223_133625` recorded `test_export_page_opens` `[LOAD_TIMEOUT] catalog`, KPI skip `Missing Page Object reader for kpi_metrics`, chart skips `returned no rows`, and export failure missing `('03/03/2026', 'מגאר', 'רשתות מזון סופרמרקטים ומרכולים')`. Confirm `data/credit/db_sanity_purim2026.yaml` still has export authorities `מגאר`, `אופקים`, `טירה`, `גן יבנה`, and `מעלה יוסף`, with `מגאר` amount `"1,944.97"`. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden file is unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Confirm the page already owns the readers, and add the rendered checks the skip guards need. No new `core/` API.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/credit_consumption/credit_consumption_page.py`, confirm `CreditConsumptionPage` still subclasses `ReportShell`, keeps `DASHBOARD_SEARCH_TERM = "צריכת אשראי"`, and keeps `READY_VISUAL = "ממוצע הוצאות לקנייה בשגרה"`. Confirm `pages/credit_consumption/page.py` still re-exports `CreditConsumptionPage`. Confirm `tests/ui/credit_consumption_dashboard/conftest.py` still imports from `pages.credit_consumption.page`. Confirm Layer 2 `collect_virtualized_rows` exists in `core/components/virtual_grid.py` and is report-agnostic. Do not edit `core/` in this task. Do not change reader methods yet.
- [X] T004 In `pages/credit_consumption/credit_consumption_page.py`, add rendered checks used by the skip guards: `any_kpi_card_rendered()` true when at least one `_KPI_SPECS` title is visible through `_report_frame()`; `visual_is_rendered(title)` true when the chart title is visible as text or as a group name, without opening Show as a table; `export_grid_is_rendered()` true when Screen 2 shows a visible `grid` or `table`. English comments. Do not change skip policy in the test module in this task. Depends on T003.

**Checkpoint**: The page can tell a missing visual from an empty parse. Frame bind, live titles, export scroll, and skip-guard edits are not implemented yet.

---

## Phase 3: User Story 1 - Screen 1 readers use the same report frame as navigate (Priority: P1) 🎯 MVP

**Goal**: KPI cards and slicers bind through `_report_frame()`. After `פורים 2026`, `read_kpi_metrics()` returns nested golden keys. A missing card omits that key. An empty map on an open dashboard fails.

**Independent Test**: A source read shows `KPI` and `Slicer` using `_report_frame()`, not constructor `frame_locator("main iframe")`. `_KPI_SPECS` titles match the live cards. `test_kpi_metrics_match_golden` fails on `{}` when golden KPIs exist. The live KPI check is T020.

### Implementation for User Story 1

- [X] T005 [US1] In `pages/credit_consumption/credit_consumption_page.py`, rebind KPI cards, `Slicer`, and period locators to `_report_frame()` at read and apply time. Do not keep constructor `page.frame_locator("main iframe")` as the reader host. Rebind after navigate, because the iframe may not exist in `__init__`. Keep `READY_VISUAL` as the Screen 1 ready phrase. English comments. Do not change chart titles or export scroll in this task. Depends on T004.
- [X] T006 [US1] Open Credit Consumption Screen 1 on the live portal and copy each painted KPI card title into `_KPI_SPECS` in `pages/credit_consumption/credit_consumption_page.py`. Keep `READY_VISUAL` `ממוצע הוצאות לקנייה בשגרה` for the routine-expense card unless the live caption differs. Do not invent a Hebrew title. Keep omitting a missing card. Do not collapse the whole map to `{}` when other cards read. Depends on T005.
- [X] T007 [US1] In `tests/sanity/credit_consumption_dashboard/test_data_validation.py`, change `_assert_nested` so a non-empty golden `kpi_metrics` and an empty reader result fail. In `test_kpi_metrics_match_golden`, skip only when `any_kpi_card_rendered()` is false. Do not skip with `Missing Page Object reader for kpi_metrics`. Do not edit `data/credit/db_sanity_purim2026.yaml`. Depends on T006.

**Checkpoint**: KPI and slicer lookups use `_report_frame()`. Live KPI titles are stored. An empty KPI map on an open dashboard fails. Chart titles and export scroll are still the later stories.

---

## Phase 4: User Story 2 - Chart readers use the live visual titles (Priority: P1)

**Goal**: Daily trends, authority amounts, and daily alerts open Show as a table on the live visual title. Empty rows fail when that title is present.

**Independent Test**: A source read shows `read_daily_trends()` searching `סכום הוצאות לפי יום בשבוע`, not `מגמת הוצאות`. `AUTHORITY_CHART` and `ALERTS_CHART` match the live Screen 1 captions. Chart tests fail on `[]` when the title is present. The live chart checks are T020.

### Implementation for User Story 2

- [X] T008 [US2] In `pages/credit_consumption/credit_consumption_page.py`, point `read_daily_trends()` and Show as a table at `_TRENDS_TITLE` (`סכום הוצאות לפי יום בשבוע`). Stop searching stale `TRENDS_CHART` `מגמת הוצאות`. Keep toggle clicks on `_TRENDS_TITLE`. Keep `transactions_count_bar` list `values`. English comments. Depends on T007.
- [X] T009 [US2] Open Screen 1 on the live portal. Copy the painted authority visual title into `AUTHORITY_CHART` and the painted alerts visual title into `ALERTS_CHART` in `pages/credit_consumption/credit_consumption_page.py` when the current constants differ. Current candidates to verify are `הוצאות לפי רשות` and `התרעות לפי תאריך`. Do not invent replacements. Keep Show as a table as the extraction path. Depends on T008.
- [X] T010 [US2] In `tests/sanity/credit_consumption_dashboard/test_data_validation.py`, change `_assert_golden_rows` so a non-empty golden list and an empty reader result fail. In `test_daily_trends_match_golden`, `test_expenses_by_authority_match_golden`, and `test_daily_alerts_match_golden`, skip only when `visual_is_rendered` is false for that live title. Do not skip with `returned no rows` when the visual is present. Depends on T009.

**Checkpoint**: Chart readers search live titles. Empty chart tables fail when the visual is present. Export scroll is still US3.

---

## Phase 5: User Story 3 - Export table scroll finds every golden row (Priority: P1)

**Goal**: `read_export_table()` walks the virtualized Screen 2 grid until every golden row is found or the table ends. `\xa0` folds to a regular space. `quantity` stays `int`. `amount` stays comma-formatted.

**Independent Test**: A source read shows export collection beyond `_visible_table_rows()`. `_plain_cell` or the export mapper folds `\xa0`. `test_export_table_match_golden` requires `מגאר`, `אופקים`, `טירה`, `גן יבנה`, and `מעלה יוסף`. The live export check is T020.

### Implementation for User Story 3

- [X] T011 [US3] In `pages/credit_consumption/credit_consumption_page.py`, fold `\xa0` and repeated whitespace to a regular space in `_plain_cell` or the export mapper. Keep comma thousands separators in `amount`. Keep `_parse_number` for `quantity` only. Do not rewrite `data/credit/db_sanity_purim2026.yaml`. English comments. Depends on T010.
- [X] T012 [US3] In `pages/credit_consumption/credit_consumption_page.py` `read_export_table()`, locate the Screen 2 `grid` or `table` through `_report_frame()` and scroll every virtualized viewport until all golden export keys are collected or the table ends. Compose `core.components.virtual_grid.collect_virtualized_rows` with the existing visible-row mapper if that helper fits the credit grid. Do not edit `core/components/virtual_grid.py`. Keep header mapping through `_EXPORT_HEADERS`. Keep `quantity` as `int` and `amount` as a comma-formatted string. Depends on T011.
- [X] T013 [US3] In `tests/sanity/credit_consumption_dashboard/test_data_validation.py`, fold `\xa0` and whitespace on export comparison keys without mutating golden values. Keep the key `(transaction_date, authority_name, sub_category)`. In `test_export_table_match_golden`, skip only when `export_grid_is_rendered()` is false. Fail when the grid is present and the reader returns no rows. Extra UI rows stay ignored. Depends on T012.

**Checkpoint**: Export read scrolls past the first viewport. Folded keys can match golden `מגאר` `"1,944.97"`. Catalog retry and smoke are still US4 and US5.

---

## Phase 6: User Story 4 - Catalog timeout is retried once, then treated as a load defect (Priority: P2)

**Goal**: One blank-catalog timeout is retried. A repeated timeout is fixed on the credit page. `core/` stays unchanged unless the credit page cannot recover.

**Independent Test**: `test_export_page_opens` opens Screen 2. The live suite command is retried once after a single `[LOAD_TIMEOUT] catalog`. A second catalog timeout returns to a credit-page wait fix, not a YAML edit.

### Implementation for User Story 4

- [X] T014 [US4] Do not change catalog waits before the first live sanity run. Treat the last run's blank-catalog `[LOAD_TIMEOUT] catalog` as transient, matching `result/runs/20261223_133625/credit_consumption/data_validation/test_export_page_opens/screenshot.png` and the next test opening the dashboard. Do not skip `test_export_page_opens`. Do not edit `core/portal/page.py` in this task. Depends on T013.
- [X] T015 [US4] If the live sanity command in T020 hits one `[LOAD_TIMEOUT] catalog`, retry that same command once. If the timeout repeats, fix navigation or waits on `pages/credit_consumption/credit_consumption_page.py` without editing `core/` unless the credit page cannot recover. Do not change `LOAD_TIMEOUT_MS`. Do not edit `data/credit/db_sanity_purim2026.yaml`. Depends on T014. The retry itself runs with T020/T021.

**Checkpoint**: Catalog handling is defined. The live retry happens in polish. Smoke remains US5.

---

## Phase 7: User Story 5 - Credit smoke stays green (Priority: P2)

**Goal**: `pytest tests/ui/credit_consumption_dashboard/` still calls `verify_freshness()` and stays green. This slice does not edit that check.

**Independent Test**: `tests/ui/credit_consumption_dashboard/test_dashboard_smoke.py` is unchanged. The smoke command in T021 passes.

### Implementation for User Story 5

- [X] T016 [P] [US5] Confirm `tests/ui/credit_consumption_dashboard/test_dashboard_smoke.py` still calls `dashboard.verify_freshness()` and is not rewritten. Confirm `pages/credit_consumption/credit_consumption_page.py` does not override `verify_freshness`. Confirm `pages/credit_consumption/page.py` still re-exports `CreditConsumptionPage`. Do not edit those smoke files. Depends on T013.
- [X] T017 [US5] Confirm public reader names and return shapes stay: `read_kpi_metrics`, `read_daily_trends`, `read_expenses_by_authority`, `read_daily_alerts`, `read_export_table`, `apply_filters`, `open_export_page`. Confirm new comments in edited Python are English. Depends on T013.

**Checkpoint**: Smoke and freshness contracts are intact. Live gates run in polish.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Prove the allowed diff, run the live sanity suite, retry one catalog timeout, then run credit smoke

- [X] T018 Confirm `git diff --name-only` for this slice is limited to `pages/credit_consumption/credit_consumption_page.py`, `tests/sanity/credit_consumption_dashboard/test_data_validation.py`, and spec artifacts under `specs/082-credit-consumption-live-sanity/`. Confirm `git diff -- core/ data/credit/db_sanity_purim2026.yaml pages/marsal/ pages/authorities_status/ pages/hosen_status/` is empty. Confirm `verify_freshness` has no diff. Confirm the golden file still contains `מגאר` and amount `"1,944.97"`. Do not edit those paths to satisfy this task.
- [X] T019 Confirm `specs/082-credit-consumption-live-sanity/quickstart.md` still names the credit page and sanity skip/compare edits, and that `data/credit/db_sanity_purim2026.yaml` is unchanged.
- [ ] T020 When the organizational portal session is available, run `.\venv\Scripts\python.exe -m pytest tests/sanity/credit_consumption_dashboard/test_data_validation.py -m sanity -v`. If the interpreter is `.venv\Scripts\python.exe`, use that instead. Pass means 6 passed, 0 skipped, 0 failed, 0 errors. Confirm golden export rows for `מגאר`, `אופקים`, `טירה`, `גן יבנה`, and `מעלה יוסף`. Record the `result/runs/...` path. A skip, fail, or error after the reader fixes returns to the matching US1, US2, or US3 task. Do not edit the golden file to make this run pass.
- [ ] T021 If T020 hits one `[LOAD_TIMEOUT] catalog`, retry the same command once. If that timeout repeats, return to T015. After a green sanity run, run `.\venv\Scripts\python.exe -m pytest tests/ui/credit_consumption_dashboard/` and require it to stay green.
- [X] T022 In the same change, confirm `git diff --name-only -- core/ core/portal/` is empty. Fleet smoke stays unrun in that case. If either path has a diff, run `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q` and require a pass at 100% before the slice is done. Do not change fleet tests to obtain that pass. Do not run the full multi-dashboard suite unless `core/` was modified.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. MVP. No dependency on US2 or US3 for the frame bind itself.
- **User Story 2 (Phase 4)**: Depends on T007, because T008–T010 edit the same credit page and sanity module after the KPI frame bind.
- **User Story 3 (Phase 5)**: Depends on T010. T011–T013 edit the same page and test module after chart titles.
- **User Story 4 (Phase 6)**: Depends on T013. The live retry runs with T020/T021.
- **User Story 5 (Phase 7)**: Depends on T013. Smoke confirmation can run beside T014.
- **Polish (Phase 8)**: Depends on US1, US2, US3, US4, and US5.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. T005, then T006, then T007. Independently testable by the `_report_frame()` bind, live KPI titles, and the KPI fail-on-empty guard. The live six-test gate is T020.
- **User Story 2 (P1)**: Starts after T007. T008, then T009, then T010. Independently testable by live chart titles and fail-on-empty chart reads.
- **User Story 3 (P1)**: Starts after T010. T011, then T012, then T013. Independently testable by export scroll, `\xa0` fold, and the five golden authorities.
- **User Story 4 (P2)**: Starts after T013. Independently testable by one catalog retry and `test_export_page_opens`.
- **User Story 5 (P2)**: Starts after T013. Independently testable by the unchanged smoke module and T021.

### Within Each User Story

- T005 finishes before T006. T006 finishes before T007.
- T008 finishes before T009. T009 finishes before T010.
- T011 finishes before T012. T012 finishes before T013.
- T016 and T017 wait until T013.
- T020 runs after T018 and T019. T021 runs after T020. T022 runs on the finished diff.

### Parallel Opportunities

- T002 can run in parallel with T001.
- T016 can run in parallel with T014 after T013, because T016 only reads smoke files.
- Do not implement T005–T013 at the same time. They edit `pages/credit_consumption/credit_consumption_page.py` and `tests/sanity/credit_consumption_dashboard/test_data_validation.py`.

---

## Parallel Example: User Story 1

```text
# After Phase 2, finish the KPI sequence in order:
Task: "T005 rebind KPI and slicers to _report_frame() in pages/credit_consumption/credit_consumption_page.py"
Task: "T006 copy live KPI titles into _KPI_SPECS in pages/credit_consumption/credit_consumption_page.py"
Task: "T007 fail empty kpi_metrics in tests/sanity/credit_consumption_dashboard/test_data_validation.py"
```

## Parallel Example: User Story 5

```text
# After T013, run together:
Task: "T014 leave catalog waits unchanged before the first live run"
Task: "T016 confirm tests/ui/credit_consumption_dashboard/test_dashboard_smoke.py still calls verify_freshness()"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete T005, T006, and T007.
3. Stop and confirm KPI/slicer lookups use `_report_frame()` and empty KPI maps fail.
4. The live six-test suite still needs US2 chart titles and US3 export scroll.

### Incremental Delivery

1. Setup and foundational confirmation leave product readers unchanged, then add rendered checks.
2. User Story 1 rebinds Screen 1 KPI and slicers and copies live KPI titles.
3. User Story 2 points chart readers at live titles and fails empty chart reads.
4. User Story 3 scrolls the export grid and folds `\xa0`.
5. User Story 4 retries one catalog timeout.
6. User Story 5 proves smoke and `verify_freshness` stayed intact.
7. Polish runs the live sanity suite, retries one catalog timeout if needed, then runs credit smoke.

### Parallel Team Strategy

One implementer owns `pages/credit_consumption/credit_consumption_page.py` and the sanity module through T005–T013. A second person can inventory T002 while T001 is confirmed, and can run T016 while T014 is recorded after T013.

---

## Notes

- [P] tasks use different files or commands and do not edit the credit page at the same time.
- [US1], [US2], [US3], [US4], and [US5] map to spec.md. Setup, foundational, and polish tasks have no story label.
- Spec 082 does not require new unit-test files. Live sanity and credit smoke are the completion tests.
- Do not commit unless the user asks.
- The live gate needs the existing portal session. A load timeout is not a reason to edit the golden file.
- Total tasks: 22. US1: 3. US2: 3. US3: 3. US4: 2. US5: 2. Setup: 2. Foundational: 2. Polish: 5.

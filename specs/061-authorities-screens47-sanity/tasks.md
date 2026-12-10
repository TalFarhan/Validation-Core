---
description: "Task list for Authorities Status Screens 4–7 YAML sanity"
---

# Tasks: Authorities Status Screens 4–7 YAML Sanity

**Input**: Design documents from `/specs/061-authorities-screens47-sanity/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/authorities-screens47-sanity.md, quickstart.md

**Tests**: The four sanity modules already exist (spec.md FR-010). Screens 1–4 passed in `result/runs/20261208_113256`. The open work is the Screen 5, Screen 6, and Screen 7 reader fixes, then those three pytest files. Fleet smoke is not a gate: `core/portal` and `core/components` are not edited. Authorities smoke stays `dashboard.verify_freshness()` and is not edited. Screen 1–4 sanity modules and the Screen 4 golden block are not edited.

**Organization**: Tasks follow user stories in spec.md. US1 is Screen 4 (summaries, donuts, gauges, cards, null filters). US2 is Screen 5 (show as a table, multi-select). US3 is Screen 6 (role cards). US4 is Screen 7 (tabs, composite rows, totals). Shared open, filter, compare, and the metrics entry point are foundational because every story calls them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, US3, or US4 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`AuthoritiesStatusPage`)
- Golden record: `data/reshuyot/db_sanity.yaml` (only the block named by the failing screen)
- Shared assertion: `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- New sanity modules: `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`, `test_screen5_sanity.py`, `test_screen6_sanity.py`, `test_screen7_sanity.py`
- Existing sanity fixture (do not recreate): `tests/sanity/authorities_status_dashboard/conftest.py`
- Existing tests (do not edit): `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `test_screen2_sanity.py`, `test_screen3_sanity.py`, `test_screen4_sanity.py`
- Screen 4 golden block (do not edit): `dashboard.screen_4_protection_and_activation` in `data/reshuyot/db_sanity.yaml`
- Catalog: `docs/COVERAGE_CATALOG.md` section 12, after the Screen 3 table
- Contract: `specs/061-authorities-screens47-sanity/contracts/authorities-screens47-sanity.md`
- OFF-LIMITS: `core/portal/`, `core/components/` (including `core/components/visual_table.py`, `core/components/kpi.py`, `core/components/slicer.py`), `pages/hosen_status/`, `tests/sanity/hosen_status_dashboard/`, `tests/ui/hosen_status_dashboard/`, `tests/ui/authorities_status_dashboard/`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`, `dashboard.screen_1_national_status`, `dashboard.screen_2_service_targets`, `dashboard.screen_3_reference_yaklar`, `dashboard.screen_4_protection_and_activation`, `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/`, `specs/058-extended-golden-blocks/`, `specs/059-screen3-golden-blocks/`, `specs/060-authorities-screen3-sanity/`, `tests/helpers/` (no new module), `db/`, root `conftest.py`

Do not add `pages/authorities_status/__init__.py`. Comments inside functions stay English. Hebrew stays in locator constants already on the page, or in the YAML. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed golden dates, filter values, municipality names, role names, tab names, column headers, visual titles, or expected numbers in the page or the tests. Do not hardcode `title`. Do not call `VisualTable.read_rows`. Do not switch git branches. Do not change `_FILTER_ROLES`, `_role_name`, `_read_plain_grid`, `_read_screen3_visible`, `extract_visual_as_table`, `_open_show_as_table`, `open_screen_2`, `open_screen_3`, `read_screen_1_metrics`, `read_screen_2_metrics`, or `read_screen_3_metrics`. The Screen 4 Hebrew-key donut branch in `pages/authorities_status/page.py` stays. An empty UI value, `NaN`, `Error`, or a different real number does not replace a golden value in `data/reshuyot/db_sanity.yaml`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the helpers and golden shapes that already exist

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/061-authorities-screens47-sanity"`. Git checkout stays `054-authorities-screen2-sanity`. Do not edit `core/`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`, `tests/ui/authorities_status_dashboard/`, `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/`, `specs/058-extended-golden-blocks/`, `specs/059-screen3-golden-blocks/`, or `specs/060-authorities-screen3-sanity/`.
- [X] T002 [P] Inventory without editing. In `pages/authorities_status/page.py`, confirm `DASHBOARD_SEARCH_TERM` is `הערכת מצב רשויות`, `_click_page_nav` and `_page_nav_labels` exist, `_select_date` already takes an optional `settle`, `_quote_spellings` exists, `_FILTER_ROLES` is only `date` / `district` / `sub_district`, and `extract_visual_as_table` calls `_open_show_as_table` then `_back_to_report`. Confirm `_show_table_pattern` matches both `הצג טבלה` and `הצג כטבלה`. Confirm `_read_plain_grid` keeps `split("\n")[0]`. In `core/components/visual_table.py`, confirm `_SHOW_TABLE` is only `הצג כטבלה` and `Show as a table`, and do not edit that file. In `core/components/kpi.py`, confirm `KPI.scale` returns `minimum`, `value`, and `maximum`, and `KPI.number` returns a number for a caller-supplied title, and do not edit that file. In `data/reshuyot/db_sanity.yaml`, `yaml.safe_load` `dashboard` and confirm: `screen_4_protection_and_activation` has `title`, `screen_number`, `filters` (every value `null`), no `date`, `summary`, `kpis`, and `optimal_protection`; `screen_5_tasks_and_targets` has `title`, `view_mode` `הצג טבלה`, `filters` with one list and the rest `null`, `table_data`, and `show_as_table_summary`; `screen_6_yaklar_attendance` has `title`, `date`, `filters` with one string and the rest `null`, and `roles`; `screen_7_educational_institutions` has `title`, `date`, `filters` with one string and the rest `null`, `summary`, `educational_institutions`, `pikud_haoref_compliance`, `daily_trend_summary`, and `bottom_tabs_section`. In `tests/sanity/authorities_status_dashboard/conftest.py`, confirm `authorities_status_dashboard = bind_dashboard(AuthoritiesStatusPage, "authorities_status_dashboard")`.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Generic navigation, null-safe filters, the shared walk, and a metrics entry point every screen calls

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, add `_block_title` (start as `""`). Add `open_screen_by_title(self, title: str) -> None`. Store `title`. Click a visible page-navigation control through `_page_nav_labels` and `_click_page_nav`. Do not hardcode any of the four golden titles. If the control is missing and the title text is not already visible in the report iframe, raise `AssertionError` naming the title and `_visible_nav_names()`. Then call `wait_for_block_idle()`. Add `wait_for_block_idle(self) -> None`: if the report iframe has a visible `[class*='spinner']` or `[aria-busy='true']` node, expect it hidden within `self.timeout`; then expect the stored title (via `_quote_spellings`, same phrase lookup Screen 3 uses) to be visible. A spinner that is not showing is not a failure. Do not use `_report_ready_locator()`, `_screen_2_ready_locator()`, or `_screen_3_ready_locator()` for this wait. Do not call `sleep`, `wait_for_timeout`, or `networkidle`. Add `open_screen_4`, `open_screen_5`, `open_screen_6`, and `open_screen_7`, each `(self, title: str) -> None`, and each calls `open_screen_by_title`. Do not change `open_screen_2` or `open_screen_3`.
- [X] T004 In `pages/authorities_status/page.py`, add `apply_block_filters(self, block: dict) -> None`. If `date` is present and not `null`, call `_select_date` with that string and a settle that calls `wait_for_block_idle` and returns false, matching `_screen_3_settle`. If `filters` is a mapping, walk it in YAML key order. Skip a value that is `null`. A string is one selection. A list is one `str(item)` selection per item. Never pass `str(list)` as the label. The accessible name is the YAML key with each `_` replaced by a space. When that name is a combobox, build `core.components.slicer.Slicer` with one `SlicerDefinition` (`kind="dropdown"`, id = the YAML key, `role_name` = the spaced name) and the block settle, then `Slicer.select`. When it is not a combobox, call `_select_sandbox` with the spaced name. Do not call `_role_name` for these keys. Do not extend `_FILTER_ROLES`. Do not clear a label already selected. After each label, call `wait_for_block_idle()`. Do not embed a date or a filter value. Do not edit `core/components/slicer.py`.
- [X] T005 [P] Create `tests/sanity/authorities_status_dashboard/yaml_screen.py` with `assert_screen_matches_golden(page, block_name: str) -> None`. Load `data/reshuyot/db_sanity.yaml` with `yaml.safe_load` and take `["dashboard"][block_name]` only. Map `screen_4_protection_and_activation` to `open_screen_4` / `read_screen_4_metrics`, and the same way for screens 5, 6, and 7. Inside `reports.test_run_report.validation_step` stages, in order: open from `title` when present and do not assert `title`; `apply_block_filters(block)`; `wait_for_block_idle()`; `read_screen_N_metrics(block)`; compare. Walk every golden key. Skip `title`, `screen_number`, and `view_mode` as data. Skip nested keys named `type`, `tab_name`, and `active_tab` as data (the page still uses them). A data key present on the block and absent from the returned dict raises `AssertionError` whose path is `dashboard.<block>.<key>` and whose text includes `העוגן לא נמצא ולכן הבלוק לא נבדק`. Integers parse grouped digits. Floats parse the displayed number. A trailing percent sign on the UI does not fail a numeric golden value. Booleans compare as booleans. Strings compare after bidi marks `U+200E`, `U+200F`, `U+202A`–`U+202C` and outer whitespace are removed. Golden string `X` passes only when the UI text exists, is non-empty after that plain step, and is not `NaN` or `Error`. Golden `null` is not compared. A list of strings matches by membership (extra UI strings do not fail). A list of mappings matches on the tuple of identity keys present on the golden row, in this order: `רשות`, `פער`, `אזור_הנחייה`, `role`, `name`, `date`, `English_Date`, `מחוז`, `סיבות_לפערי_פתיחה`, plus `תפקיד_נוסף` when that key is present. Extra UI rows do not fail. A missing golden row fails. A sibling mapping named `total` is compared as a mapping, not indexed by `רשות`. Failure text is `<yaml path>: ui=... golden=...`. Do not import `test_screen1_sanity.py`, `test_screen2_sanity.py`, or `test_screen3_sanity.py`. Do not add a module under `tests/helpers/`. Do not write the YAML file. Do not embed golden numbers, names, dates, or filter values.
- [X] T006 In `pages/authorities_status/page.py`, add `read_block_metrics(self, block: dict) -> dict`. Expect the stored title visible, then return `date` from the existing date-label read when `date` is in `block`, and `filters` containing only keys whose golden value is not `null` (a list golden value returns a list of selected labels; a string returns that one label). Omit `title`, `screen_number`, `view_mode`, `type`, `tab_name`, and `active_tab`. Do not yet fill `summary`, `kpis`, `optimal_protection`, `table_data`, `show_as_table_summary`, `roles`, or the Screen 7 section keys; later stories add those branches in this same method. Add `read_screen_4_metrics`, `read_screen_5_metrics`, `read_screen_6_metrics`, and `read_screen_7_metrics`, each `(self, block: dict) -> dict`, and each returns `read_block_metrics(block)`. Do not load the YAML file inside the page. Do not call `read_screen_1_metrics`, `read_screen_2_metrics`, or `read_screen_3_metrics` as this result. Do not call `sleep`, `wait_for_timeout`, or `networkidle`.

**Checkpoint**: A block can be opened and filtered from its own keys. The walk fails closed when a data section is missing from the read. Screen 1–3 methods are unchanged.

---

## Phase 3: User Story 1 - Screen 4 protection and activation (Priority: P1) 🎯 MVP

**Goal**: Screen 4 opens from `title`, skips every null filter, and compares `summary`, `kpis`, and `optimal_protection`.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v`

### Tests for User Story 1

- [X] T007 [P] [US1] Create `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`. Mark `test_authorities_screen4_matches_golden` with `@pytest.mark.sanity` and the fixture `authorities_status_dashboard`. The body calls `assert_screen_matches_golden(authorities_status_dashboard, "screen_4_protection_and_activation")` from `tests/sanity/authorities_status_dashboard/yaml_screen.py` and nothing else. Docstring sections: Objective, Preconditions / Active Filters, Test Steps, Expected Result. Objective states the block name. Steps are open, apply filters, read, compare. Expected result: `title` and `screen_number` are not data; `null` filters are skipped; `summary`, `kpis`, and `optimal_protection` match the golden block. Do not embed a title, a date, a filter value, a KPI name, or an expected number.

### Implementation for User Story 1

- [X] T008 [US1] In `read_block_metrics` in `pages/authorities_status/page.py`, fill mappings whose shape is a summary, a donut, a gauge, or a card, and lists of strings. A mapping with `type: donut` is scoped to the visual whose title is that YAML key with `_` replaced by a space. Return `status`, `count`, `percentage`, and any nested breakdown mapping, using only keys present beside `type`. Do not return `type`. A mapping with `type: gauge` calls `KPI.scale` with that same title and renames `minimum` to `min` and `maximum` to `max`. A mapping with `type: card` calls `KPI.number` for `value`. Any other mapping is a summary: each leaf is read from the label formed by replacing `_` with a space, and a key that already has a trailing space keeps it. A list of strings is the visible labels for that key (Screen 4 `שמות_הרשויות`). Import `KPI` from `core.components.kpi`. Do not edit `core/components/kpi.py`. Do not hardcode Screen 4 titles, KPI names, or numbers. A section the block contains that is not visible raises `AssertionError` naming that YAML key. This branch also covers a later donut that has a breakdown mapping; do not special-case screen number 4 inside the reader.
- [X] T009 [US1] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v`. Read a failure as `ui` versus `golden` at a path under `dashboard.screen_4_protection_and_activation`. If the reader dropped, shifted, or truncated visible Hebrew, fix that branch in `pages/authorities_status/page.py` and run the same command again. If the corrected export still has no value for a golden field, delete only that field under `dashboard.screen_4_protection_and_activation` in `data/reshuyot/db_sanity.yaml` in place: UTF-8, one key per line, the existing indent, and quotes around a string that contains a quote or a colon. Do not edit `screen_1_national_status`, `screen_2_service_targets`, `screen_3_reference_yaklar`, or the Screen 5–7 blocks. Do not write `NaN`, `Error`, or an empty read over a real golden value. A different real number is a failure, not a YAML edit. Do not start a third run. Report the command, pass or fail, and every YAML path that was updated.

**Checkpoint**: Screen 4 matches its golden block. `title` was only used to navigate. Null filters were not applied.

---

## Phase 4: User Story 2 - Screen 5 tasks and targets (Priority: P1)

**Goal**: Screen 5 applies the task list, leaves null filters unset, and reads `table_data` plus `show_as_table_summary` through the local show-as-a-table helper.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`

### Tests for User Story 2

- [X] T010 [P] [US2] Create `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`. Mark `test_authorities_screen5_matches_golden` with `@pytest.mark.sanity` and the fixture `authorities_status_dashboard`. The body calls `assert_screen_matches_golden(authorities_status_dashboard, "screen_5_tasks_and_targets")` only. Docstring sections match T007. Expected result: `view_mode` is not compared; the multi-select filter is applied; `table_data` rows match on `רשות`; `show_as_table_summary` includes `סך_הכל`; `VisualTable.read_rows` is not used. Do not embed task names, authority names, or expected numbers.

### Implementation for User Story 2

- [X] T011 [US2] In `read_block_metrics` in `pages/authorities_status/page.py`, add the table branch. When `view_mode` matches `_show_table_pattern`, or the key is `show_as_table_summary`, or a `table_data` visual is not already a grid whose folded headers cover the golden columns, call `extract_visual_as_table(visual, name=<yaml key>, prefer_native=False)`. Do not call `VisualTable.read_rows`. Do not change `extract_visual_as_table` or `_open_show_as_table`. Fold headers with `_plain`, then replace internal whitespace runs with `_`. Join every visible line of a cell with a single space after `_plain`. Do not call `_read_plain_grid` for this path and do not change its default. A native grid uses `collect_virtualized_rows` from `core/components/virtual_grid.py` without editing that file. Detail rows that carry an identity key stay in `table_data`. The export row or single mapping that carries `סך_הכל` becomes `show_as_table_summary` when the block has that key. Always return through `חזרה לדוח` before the next visual. If the menu never paints a grid, let the existing helper raise `AssertionError`. Do not hardcode `הצג טבלה` as a screen-5-only branch; the pattern and the key names decide. Do not copy golden column names into the page.
- [X] T012 [US2] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`. Apply the same failure rule as T009, limited to `dashboard.screen_5_tasks_and_targets` in `data/reshuyot/db_sanity.yaml`. Do not edit the other blocks. Do not start a third run. Report the command, pass or fail, and every YAML path that was updated. Recorded result in `result/runs/20261208_113256`: `dashboard.screen_5_tasks_and_targets.show_as_table_summary.סך_הכל` is `ui=''` against golden `0`, while the other summary fields matched, including a real `0` in another column. T021 fixes that reader. Do not write `""` over golden `0`.

- [X] T021 [US2] In `pages/authorities_status/page.py`, fix the `show_as_table_summary` path used by `_read_summary_record` and `_read_wide_menu_rows`. Leave `_read_screen3_visible`, `extract_visual_as_table`, and `_open_show_as_table` unchanged. For each export header, take the longest of the full painted text (every line, not the first line only), `title`, and `aria-label`. Remove bidi marks and Unicode format characters, then fold whitespace to `_` with the same fold the other summary columns already use. Store cells by `aria-colindex` and merge them across horizontal scroll into one row, including a totals row that has no `רשות`. `_align_record` copies a folded header onto the golden key and still returns `""` only when that header is absent after the full-width read. Do not put the totals header text, a date, or the golden number in the page or in `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`. Do not edit `data/reshuyot/db_sanity.yaml`.

- [X] T022 [US2] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`. Pass means `show_as_table_summary.סך_הכל` matches the golden number. If `ui` is still empty, `NaN`, or `Error`, stop and leave `data/reshuyot/db_sanity.yaml` unchanged. If the UI number is a different real number, stop and leave the file unchanged. Do not edit `dashboard.screen_4_protection_and_activation` or the Screen 1–3 blocks. Do not start a third run. Report the command, pass or fail, and every YAML path that was updated.

**Checkpoint**: Screen 5 matches its golden block. The matrix summary column is on the same record as the columns that already matched. Show as a table still closes with `חזרה לדוח`.

---

## Phase 5: User Story 3 - Screen 6 role attendance (Priority: P1)

**Goal**: Screen 6 applies `date` and the one non-null district filter, then compares each role card, including repeated authorities distinguished by `תפקיד_נוסף`.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`

### Tests for User Story 3

- [X] T013 [P] [US3] Create `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py`. Mark `test_authorities_screen6_matches_golden` with `@pytest.mark.sanity` and the fixture `authorities_status_dashboard`. The body calls `assert_screen_matches_golden(authorities_status_dashboard, "screen_6_yaklar_attendance")` only. Docstring sections match T007. Expected result: `date` is applied before filters; null filters are skipped; each `roles` item matches on `role`; `התייצב` is a boolean; rows that share `רשות` still match when `תפקיד_נוסף` differs. Do not embed role names, authority names, the date, or the district value.

### Implementation for User Story 3

- [X] T014 [US3] In `_mark_role_card` in `pages/authorities_status/page.py`, match the card whose own header label equals the `role` argument from the golden item. Normalize with the existing plain fold (bidi removed, whitespace collapsed, quote marks folded). The header's own label is its full text, or its `aria-label` or `title` when that is the heading. A descendant whose text is only the trailing word is not a header when the heading ancestor's full label is a different string. Count exact heading matches when climbing to the card. Do not use `split(role)` or a substring test. From inside that card, keep the current read of `summary` and `municipalities`, including `התייצב` (`True` for a check, `False` for a cross). A missing card still raises `AssertionError` naming `roles` and the `role` value taken from the argument. Do not put any role string in the page or in `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py`. Do not edit `data/reshuyot/db_sanity.yaml`.
- [X] T015 [US3] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`. Pass means each YAML `role` found its card and `summary` plus `municipalities` matched, including `התייצב`. If the card is still missing, or a count comes back empty, `NaN`, or `Error`, stop and leave `data/reshuyot/db_sanity.yaml` unchanged. A different real count is a failure, not a YAML edit. Do not edit the other blocks. Do not reconcile a summary count with the municipality booleans. Do not start a third run. Report the command, pass or fail, and every YAML path that was updated.

**Checkpoint**: Screen 6 matches its golden block. Repeated `רשות` rows under one role stay distinct.

---

## Phase 6: User Story 4 - Screen 7 educational institutions (Priority: P1)

**Goal**: Screen 7 applies `date` and the one non-null policy filter, then compares the summary, the institutions donut, the compliance table, the daily-trend tab, and each bottom tab.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

### Tests for User Story 4

- [X] T016 [P] [US4] Create `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`. Mark `test_authorities_screen7_matches_golden` with `@pytest.mark.sanity` and the fixture `authorities_status_dashboard`. The body calls `assert_screen_matches_golden(authorities_status_dashboard, "screen_7_educational_institutions")` only. Docstring sections match T007. Expected result: each bottom tab is selected; a tab-level `time_range_filter` is applied before that tab's `table_data` and `total`; `secondary_tab` and `secondary_time_range` confirm a control and do not invent rows; a row with both `סיבות_לפערי_פתיחה` and `רשות` matches on both. Do not embed tab names, the date, the policy value, or expected numbers.

### Implementation for User Story 4

- [X] T017 [US4] In `pages/authorities_status/page.py`, change the donut branch used when `type` is `donut` and the YAML key is not Hebrew (`_blob_for_schema` / `_read_typed_visual`). Do not search the page for the first Hebrew leaf. Locate the visual container on the already-open page by its heading and by the measure labels in the mapping. Inside that visual, a leaf whose spaced key is a caption supplies the adjacent number. The top-level numeric leaf that is not a percent and not inside the breakdown takes the total callout when that spaced key is not itself a caption. The percent leaf takes the percent caption. The breakdown mapping takes each nested leaf's caption. Leave the Hebrew-key donut branch from T008 unchanged so Screen 4 stays green. Keep the existing section and tab dispatch: nested `title` only locates, `active_tab` is clicked before `table_data`, `secondary_tab` adds no rows, `available_tabs` must be visible, `tab_name` is clicked, a non-null `time_range_filter` is selected before that tab's `table_data` and `total`, and a non-grid tab still uses the local show-as-a-table helper. After the donut returns, `read_block_metrics` continues to the compliance table, the daily trend, and `bottom_tabs_section`. Do not put the visual title, a tab name, or the golden total in the page or in `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`. Do not edit `data/reshuyot/db_sanity.yaml`.
- [ ] T018 [US4] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`. Pass means the donut leaves match, then the compliance table, the daily trend, and the bottom tabs match. If a measure is empty, `NaN`, or `Error`, stop and leave `data/reshuyot/db_sanity.yaml` unchanged. A different real number is a failure, not a YAML edit. Do not edit the other blocks. Do not start a third run. Report the command, pass or fail, and every YAML path that was updated.

**Checkpoint**: Screen 7 matches its golden block. Bottom tabs were read after their own `time_range_filter` when the block declared one.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Catalog the four readers and confirm closed files stayed closed

- [X] T019 [P] Update section 12 of `docs/COVERAGE_CATALOG.md`. Keep the existing Screen 1, Screen 2, and Screen 3 tables and the code-mapping list. After the Screen 3 table, add four subsections with columns `מפתח ב-YAML` | `שיטה בדף` | `טסט`. Screen 4 (`dashboard.screen_4_protection_and_activation`): `title` → `open_screen_4(title)` navigation only; `screen_number` → not walked; `filters` → `apply_block_filters` skipping `null`, then `read_screen_4_metrics(block)`; `summary`, `kpis`, `optimal_protection` → `read_screen_4_metrics(block)`. Test `test_authorities_screen4_matches_golden`. Screen 5: `title` → `open_screen_5(title)`; `view_mode` → not compared, selects `extract_visual_as_table`; `filters` → `apply_block_filters`; `table_data` and `show_as_table_summary` → `read_screen_5_metrics(block)` via the local helper, not `VisualTable.read_rows`. Test `test_authorities_screen5_matches_golden`. Screen 6: `title` → `open_screen_6(title)`; `date` and `filters` → `apply_block_filters`; `roles` → `read_screen_6_metrics(block)`. Test `test_authorities_screen6_matches_golden`. Screen 7: `title` → `open_screen_7(title)`; `date` and `filters` → `apply_block_filters`; `summary`, `educational_institutions`, `pikud_haoref_compliance`, `daily_trend_summary`, `bottom_tabs_section` → `read_screen_7_metrics(block)`, and the bottom-tab row notes the local helper when the tab is not a native grid. Test `test_authorities_screen7_matches_golden`. Add the four test paths next to the Screen 3 path in the code-mapping list. State the source is `data/reshuyot/db_sanity.yaml`, not SQL. Name `pages/authorities_status/page.py` and `tests/sanity/authorities_status_dashboard/yaml_screen.py`.
- [ ] T020 Confirm the diff does not edit `core/`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`, `tests/ui/authorities_status_dashboard/`, `pages/hosen_status/`, `tests/sanity/hosen_status_dashboard/`, `data/hosen/`, `dashboard.screen_1_national_status`, `dashboard.screen_2_service_targets`, `dashboard.screen_3_reference_yaklar`, `dashboard.screen_4_protection_and_activation`, `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/`, `specs/058-extended-golden-blocks/`, `specs/059-screen3-golden-blocks/`, `specs/060-authorities-screen3-sanity/`, `tests/helpers/`, `db/`, or root `conftest.py`. Confirm `_read_screen3_visible`, `extract_visual_as_table`, and `_open_show_as_table` in `pages/authorities_status/page.py` are unchanged, and skip `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v` when they are. Confirm the Screen 4 Hebrew-key donut branch is unchanged, and do not re-run `test_screen4_sanity.py`. Comments inside new functions are English. Fleet smoke is not required. `data/reshuyot/db_sanity.yaml` stays unchanged unless T022, T015, or T018 deleted a field the corrected export does not contain.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational. This is the MVP screen.
- **User Story 2 (Phase 4)**: T010–T012 are done. The open work is T021 then T022. T021 edits `pages/authorities_status/page.py` and does not need another Screen 4 run.
- **User Story 3 (Phase 5)**: T013 is done. T014 starts after T021 because both edit `pages/authorities_status/page.py`. T015 runs after T014.
- **User Story 4 (Phase 6)**: T016 is done. T017 starts after T014 because it edits the same page file, and it must leave the T008 Hebrew-key donut branch unchanged. T018 runs after T017.
- **Polish (Phase 7)**: T019 is done. T020 waits until T022, T015, and T018 have been reported.

### User Story Dependencies

- **User Story 1 (P1)**: Done. `test_screen4_sanity.py` stays green and is not re-run.
- **User Story 2 (P1)**: Next increment. Independently testable via `test_screen5_sanity.py`. Does not import the Screen 4 test.
- **User Story 3 (P1)**: Independently testable via `test_screen6_sanity.py` after T014. Does not import the Screen 5 test.
- **User Story 4 (P1)**: Independently testable via `test_screen7_sanity.py` after T017. The institutions donut no longer uses the first Hebrew leaf as a visual title. Tab dispatch from the first pass stays.

### Within Each User Story

- The thin test files already exist. Do not recreate them.
- T021, T014, and T017 land in `pages/authorities_status/page.py` before T022, T015, and T018.
- Each pytest task runs once after its reader fix. Run it once more only when that run's failure was an omitted golden field that was then deleted. Do not start a third run. An empty UI value, `NaN`, `Error`, or a different real number stops the story with the YAML unchanged.

### Parallel Opportunities

- Completed setup and test-file tasks (T002, T005, T007, T010, T013, T016, T019) are already done.
- T021, T014, and T017 all edit `pages/authorities_status/page.py` and stay sequential: T021, then T014, then T017.
- T022, T015, and T018 each wait for their own reader task. They are not launched together while that file is still being edited.
- T020 waits until T022, T015, and T018 have been reported.

---

## Parallel Example: User Story 2

```text
# T021 and T022 are sequential. They share pages/authorities_status/page.py
# with T014 and T017, so those stories do not run beside T021.
Task: "T021 fold the Screen 5 summary header and merge aria-colindex in pages/authorities_status/page.py"
Task: "T022 pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

User Story 1 is already green. Do not re-open it. The next increment is User Story 2.

1. Phase 1, Phase 2, and Phase 3 are complete.
2. Complete T021 and T022.
3. **STOP and VALIDATE**: `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`

### Incremental Delivery

1. Setup, Foundational, and User Story 1 are already in the tree. Screen 4 stays green.
2. User Story 2 → T021 then T022. The matrix summary column joins the summary record.
3. User Story 3 → T014 then T015. Each YAML `role` matches that card's own header.
4. User Story 4 → T017 then T018. The donut is read from its visual, then the tables and bottom tabs.
5. Polish → T020 confirms closed files stayed closed.

Each story's pytest file is the independent check. A green Screen 5 run does not require Screen 6 or Screen 7.

### Parallel Team Strategy

1. Setup, Foundational, the four thin tests, and the catalog are already done.
2. One person owns `pages/authorities_status/page.py` for T021, then T014, then T017. Those three edits are not split across people.
3. Run T022, T015, and T018 as soon as that story's edit is in place.
4. T020 follows the last of those three reports.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to spec.md user stories
- US1, US2, US3, and US4 are all P1. US1 is already the green MVP. The next increment is US2 (T021, T022).
- Do not call `VisualTable.read_rows`. Use the existing `extract_visual_as_table` / `_open_show_as_table` path for `הצג טבלה`. Do not change those two methods.
- Do not modify Screen 1–4 tests or their golden blocks.
- Do not write an empty UI value, `NaN`, `Error`, or a different real number into `data/reshuyot/db_sanity.yaml`.
- Fleet smoke is not a gate because Layer 0 and Layer 2 are not edited.

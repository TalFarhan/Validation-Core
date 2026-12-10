---
description: "Task list for Authorities Status Screen 3 YAML sanity"
---

# Tasks: Authorities Status Screen 3 YAML Sanity

**Input**: Design documents from `/specs/060-authorities-screen3-sanity/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/authorities-screen3-sanity.md, quickstart.md

**Tests**: The sanity test is the feature (spec.md User Story 2). Write it in this slice. Fleet smoke is not a gate: `core/portal` and `core/components` are not edited. Authorities smoke stays `dashboard.verify_freshness()` and is not edited. Screen 1 and Screen 2 sanity modules are not edited.

**Organization**: Tasks follow user stories in spec.md. US1 is the Screen 3 reader. US2 is the golden walk. US3 adds `רשות` row identity in the new test. US4 keeps full cell text and allows an omission-only golden edit.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, US3, or US4 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`AuthoritiesStatusPage`)
- Golden record: `data/reshuyot/db_sanity.yaml` (`dashboard.screen_3_reference_yaklar` only)
- New sanity module: `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`
- Existing sanity fixture (do not recreate): `tests/sanity/authorities_status_dashboard/conftest.py`
- Existing Screen 1 test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`
- Existing Screen 2 test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`
- Catalog: `docs/COVERAGE_CATALOG.md` section 12
- Contract: `specs/060-authorities-screen3-sanity/contracts/authorities-screen3-sanity.md`
- OFF-LIMITS: `core/portal/`, `core/components/` (including `core/components/visual_table.py`), `pages/hosen_status/`, `tests/sanity/hosen_status_dashboard/`, `tests/ui/hosen_status_dashboard/`, `tests/ui/authorities_status_dashboard/`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, `dashboard.screen_1_national_status`, `dashboard.screen_2_service_targets`, `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/`, `specs/058-extended-golden-blocks/`, `specs/059-screen3-golden-blocks/`, `tests/helpers/` (no new compare helper), `db/`, root `conftest.py`

Do not add `pages/authorities_status/__init__.py`. Comments inside functions stay English. Hebrew stays in locator constants already on the page, or in the YAML. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed golden dates, filter values, municipality names, column names, or expected numbers in the page or the test. Do not hardcode `title`. Do not call `VisualTable.read_rows` for this block. Do not switch git branches.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the helpers that already exist

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/060-authorities-screen3-sanity"`. Git checkout stays `054-authorities-screen2-sanity`. Do not edit `core/`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, `tests/ui/authorities_status_dashboard/`, `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/`, `specs/058-extended-golden-blocks/`, or `specs/059-screen3-golden-blocks/`.
- [X] T002 [P] Inventory without editing. In `pages/authorities_status/page.py`, confirm `DASHBOARD_SEARCH_TERM` is `הערכת מצב רשויות`, `_click_page_nav` and `_page_nav_labels` exist, `_select_date` already takes an optional `settle`, `_FILTER_ROLES` maps `date`, `district`, and `sub_district`, `_quote_spellings` exists, and `extract_visual_as_table` calls `_open_show_as_table` then `_back_to_report`. Confirm `_show_table_pattern` matches both `הצג טבלה` and `הצג כטבלה`. Confirm `_read_plain_grid` keeps `split("\n")[0]`. In `core/components/visual_table.py`, confirm `_SHOW_TABLE` is only `הצג כטבלה` and `Show as a table`, and do not edit that file. In `data/reshuyot/db_sanity.yaml`, `yaml.safe_load` the `dashboard.screen_3_reference_yaklar` block and confirm keys `title`, `date`, `table_data` (list of mappings whose first object contains `רשות`), and `show_as_table_summary` (one mapping). Confirm that block has no `filters` key today. In `tests/sanity/authorities_status_dashboard/conftest.py`, confirm `authorities_status_dashboard = bind_dashboard(AuthoritiesStatusPage, "authorities_status_dashboard")`. In `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, confirm `_row_identity` checks `name`, then `date`, then `English_Date`, then `מחוז`, else `title`.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Screen 3 idle and a settle hook so later stories can open, select, and read

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, keep `DASHBOARD_SEARCH_TERM`, `_report_ready_locator`, `wait_for_screen_1_idle`, and `wait_for_screen_2_idle` as they are. Add `_screen_3_title` (start as `""`), `_screen_3_page_name`, and `_screen_3_ready_locator` by mirroring `_screen_2_page_name` and `_screen_2_ready_locator`: the ready locator is the stored title, or the segment after the last ` - `, with `_quote_spellings` variants, exact text in the report iframe. Add `_screen_3_settle(kind="after_select", **_kwargs)` that, on `after_select`, calls `wait_for_screen_3_idle()` and returns false. Add `wait_for_screen_3_idle()`: if the report iframe has a visible `[class*='spinner']` or `[aria-busy='true']` node, expect it hidden within `self.timeout`; then expect `_screen_3_ready_locator()` visible. A spinner that is not showing is not a failure. Do not use `_report_ready_locator()` or `_screen_2_ready_locator()` for this wait. Do not call `sleep`, `wait_for_timeout`, or `networkidle`. Do not hardcode the golden title.

**Checkpoint**: The page can wait for Screen 3 without replacing Screen 1 or Screen 2 idle.

---

## Phase 3: User Story 1 - Screen 3 is opened and read (Priority: P1) 🎯 MVP

**Goal**: Open Screen 3 from the golden title, apply `date` and any declared `filters`, and return `date`, `filters`, `table_data`, and `show_as_table_summary`.

**Independent Test**: After the authorities fixture opens the report, `open_screen_3(title)` leaves the Screen 3 page name visible, and `read_screen_3_metrics()` returns those four keys and does not return `title`.

### Implementation for User Story 1

- [X] T004 [US1] In `pages/authorities_status/page.py`, add `open_screen_3(self, title: str) -> None`. Store `title` in `_screen_3_title`. Click a visible page-navigation control through `_page_nav_labels` and `_click_page_nav`. Do not hardcode `התייחסויות יקל"ר`. If the control is missing and `_screen_3_ready_locator()` is not already visible, raise `AssertionError` naming the title. Then call `wait_for_screen_3_idle()`. Do not assert `title` as a metric.
- [X] T005 [US1] In `pages/authorities_status/page.py`, add `select_screen_3_filter(self, slicer_id: str, value: str) -> None`. Resolve `slicer_id` with the existing `_role_name` / `_FILTER_ROLES` table (`date`, `district`, `sub_district`). An unknown id raises `KeyError` before any metric read. For `date`, call `_select_date(value, settle=self._screen_3_settle)`. For `district` and `sub_district`, when the control is a combobox, build `core.components.slicer.Slicer` with one `SlicerDefinition` (`kind="dropdown"`, that id, the page role name) and settle `_screen_3_settle`, then call `Slicer.select(slicer_id, value)`. A sandbox input that is not a combobox keeps the existing page-local input path, then `wait_for_screen_3_idle()`. Do not call `select_screen_1_filter` or `select_screen_2_filter`. Do not clear labels already selected on that slicer. Do not edit `core/components/slicer.py`. Do not embed a date or a filter label.
- [X] T006 [US1] In `pages/authorities_status/page.py`, add `screen_3_section_visible(self, section: str) -> bool`. Return false for `title` and for any unknown section. Return true for `date` when the `בחירת תאריך` combobox is visible. Return true for `filters` when a known slicer control from `_FILTER_ROLES` other than `date` is visible. Return true for `table_data` when a visible grid has a header containing `רשות`. Return true for `show_as_table_summary` when a Screen 3 visual other than that `רשות` grid is visible. A locator error returns false and does not raise. Do not change `section_anchor_visible` or `screen_2_section_visible`.
- [X] T007 [US1] In `pages/authorities_status/page.py`, add a Screen 3 grid read used only for `table_data`. Find the visible grid whose header contains `רשות` (identity key, not a value whitelist). Collect rows with `collect_virtualized_rows` from `core/components/virtual_grid.py` without editing that file. Fold each header with `_plain`, then replace internal whitespace runs with `_`. Join every visible line of a cell with a single space after `_plain`. Do not call `_read_plain_grid` in a way that keeps only `split("\n")[0]` for this path. Do not change the default result of `_read_plain_grid` for Screen 2. Do not call `VisualTable.read_rows`. Do not list golden column names or authority names in code. Return `[]` only when that grid is absent; a grid that is present and empty raises `AssertionError` naming `table_data`.
- [X] T008 [US1] In `pages/authorities_status/page.py`, add the `show_as_table_summary` read. Choose the Screen 3 visual that is not the `רשות` grid from T007. Call `extract_visual_as_table(host, name="show_as_table_summary", prefer_native=False)` so `_open_show_as_table` runs and `_back_to_report` clicks `חזרה לדוח`. Fold headers the same way as T007. If the export has one data row, that row is the summary dict. If it has several rows, use the row with no `רשות` value when other rows have `רשות`. Do not copy `table_data` into the summary. Do not call `VisualTable.read_rows`. Do not hardcode summary labels or numbers. If Show as a table never paints a grid, raise `AssertionError` from the existing helper. Do not leave the export open.
- [X] T009 [US1] In `pages/authorities_status/page.py`, add `read_screen_3_metrics(self) -> dict`. Expect `_screen_3_ready_locator()` visible, then return `date` from the existing date-label read, `filters` as the selected labels for the known slicer ids (empty string or empty mapping when nothing is selected), `table_data` from T007, and `show_as_table_summary` from T008. Do not return `title`. Do not change a slicer. Do not call `read_screen_1_metrics` or `read_screen_2_metrics` as this result. Do not call `sleep`, `wait_for_timeout`, or `networkidle`.

**Checkpoint**: `read_screen_3_metrics()` can open through `open_screen_3`, honor a Screen 3 settle, and return the four YAML keys. `title` is not in the dict.

---

## Phase 4: User Story 2 - The golden walk checks every visible section (Priority: P1)

**Goal**: Load `dashboard.screen_3_reference_yaklar` and compare every visible key. Skip `title`. Fail when `table_data` or `show_as_table_summary` was not checked.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v` runs `test_authorities_screen3_matches_golden`.

### Tests for User Story 2

- [X] T010 [P] [US2] Create `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`. Mark `test_authorities_screen3_matches_golden` with `@pytest.mark.sanity` and the fixture `authorities_status_dashboard`. Load `data/reshuyot/db_sanity.yaml` with `yaml.safe_load` and take `["dashboard"]["screen_3_reference_yaklar"]` only. Do not read `screen_1_national_status` or `screen_2_service_targets`. If `title` is present, call `open_screen_3(str(title))` inside a `validation_step` and do not assert `title`. If `date` is present and non-empty, call `select_screen_3_filter("date", str(date))` then `wait_for_screen_3_idle()`. For each `filters` item in YAML order, select a string once, or each list item in order via `str(item)`. Never pass `str(list)` as the label. After every selection, and once more before the read, call `wait_for_screen_3_idle()`, then `read_screen_3_metrics()`. Walk every golden key except `title` with private helpers in this file (do not import `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` or `test_screen2_sanity.py`, and do not add a helper under `tests/helpers/`). Duplicate Screen 2 `assert_value`, `_assert_rows`, and `_assert_tree` from `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`. An int matches grouped or plain digits. A float matches the displayed number. A string matches display text after bidi marks `U+200E`, `U+200F`, `U+202A`–`U+202C` and outer whitespace are removed. Object rows match through `_row_identity` (implemented in T011). Extra UI rows and extra UI columns do not fail. Skip a key when `screen_3_section_visible` is false. A visible section whose read is empty while the golden value has data fails, and the message includes the path `dashboard.screen_3_reference_yaklar...` in the form `<yaml path>: ui=... golden=...`. If `table_data` or `show_as_table_summary` is in the golden block and was not checked, raise `AssertionError` naming that path. Do not `pytest.skip` when those anchors are missing. Do not embed golden numbers, authority names, dates, filter values, or column names.

**Checkpoint**: The test module walks `screen_3_reference_yaklar`, skips `title`, and fails closed on a missing anchor.

---

## Phase 5: User Story 3 - Rows match on `רשות` (Priority: P1)

**Goal**: The Screen 3 row helper recognizes `רשות` after the Screen 2 identity keys. Screen 2's helper stays unchanged.

**Independent Test**: A golden `table_data` row whose first object contains `רשות` is indexed by `רשות`. A row whose first object contains `מחוז` and not `רשות` is still indexed by `מחוז`. `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` is unmodified.

### Implementation for User Story 3

- [X] T011 [US3] In `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`, implement `_row_identity(golden_rows)` so the first object is checked in this order: `name`, then `date`, then `English_Date`, then `מחוז`, then `רשות`, else `title`. Use that key inside `_assert_rows` the way `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` indexes rows. Do not edit `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` or `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`. Do not add a shared helper under `tests/helpers/`.

**Checkpoint**: `table_data` rows in the current golden block match on `רשות`. Screen 2's `_row_identity` still ends at `מחוז`.

---

## Phase 6: User Story 4 - Visible text survives the read (Priority: P2)

**Goal**: A wrapped Hebrew cell and every visible export column survive the Screen 3 read. The golden block changes only when the corrected export omits a field.

**Independent Test**: The value compared for a multi-line column is the full visible cell text. A column painted in the export remains a key on the row. `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v` is the reported command.

### Implementation for User Story 4

- [X] T012 [US4] In `pages/authorities_status/page.py`, confirm the Screen 3 `table_data` path from T007 and the summary path from T008 keep every visible line of a cell (including a wrapped narrative such as the golden `התייחסות_יקלר` field) and do not shift cells across headers. If a shared reader must grow a flag, the default remains `split("\n")[0]` so Screen 2 rows stay the same. Do not change `core/components/visual_table.py`. Do not add a column whitelist, a date, a municipality name, or an expected number.
- [X] T013 [US4] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`. Read a failure as `ui` versus `golden` at a path under `dashboard.screen_3_reference_yaklar`. If the reader dropped, shifted, or truncated a visible column or a multi-line cell, fix that Screen 3 path in `pages/authorities_status/page.py` and run the same command again. If the corrected export still has no value for a golden field, delete only that field under `dashboard.screen_3_reference_yaklar` in `data/reshuyot/db_sanity.yaml` in place: UTF-8, one key per line, the existing `table_data` indent, and quotes around a string that contains a quote or a colon. Keep the `רשות` identity key. Do not edit `screen_1_national_status` or `screen_2_service_targets`. Do not dump the document. If the live UI returns an empty table, `NaN`, `Error`, or a broken layout where the block expects rows, stop and do not write those states into the YAML. Do not weaken `assert_value` in `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`. Report the command, pass or fail, and every YAML path that was updated. Do not start a third run.

**Checkpoint**: The Screen 3 command has been run after the last reader or golden fix. A product-bug read is reported and is not stored.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Catalog the new reader and confirm closed files stayed closed

- [X] T014 [P] Update section 12 of `docs/COVERAGE_CATALOG.md`. Keep the existing Screen 1 and Screen 2 rows. Add a Screen 3 subsection for `dashboard.screen_3_reference_yaklar` mapping `title` to `open_screen_3` (navigation only), `date` and `filters` to `select_screen_3_filter` then `read_screen_3_metrics`, `table_data` to the visible `רשות` grid, and `show_as_table_summary` to `extract_visual_as_table` inside `read_screen_3_metrics`, all checked by `test_authorities_screen3_matches_golden`. State the source is `data/reshuyot/db_sanity.yaml`, not SQL. Name `pages/authorities_status/page.py`, `tests/sanity/authorities_status_dashboard/conftest.py`, and `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`.
- [X] T015 [P] Run `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v` from the repo root only when a shared helper's default output changed (for example `_read_plain_grid` in `pages/authorities_status/page.py` no longer returns the first line for Screen 2). If T007 and T012 kept that default, skip this command and say so. Do not edit `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` or `dashboard.screen_2_service_targets` to make a run pass.
- [X] T016 Confirm the diff does not edit `core/`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, `tests/ui/authorities_status_dashboard/`, `pages/hosen_status/`, `tests/sanity/hosen_status_dashboard/`, `data/hosen/`, `dashboard.screen_1_national_status`, `dashboard.screen_2_service_targets`, `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/`, `specs/058-extended-golden-blocks/`, `specs/059-screen3-golden-blocks/`, `tests/helpers/`, `db/`, or root `conftest.py`. Comments inside new functions in `pages/authorities_status/page.py` are English. Hebrew is limited to locator constants already on the page and to the YAML. Fleet smoke is not required.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational. This is the MVP reader.
- **User Story 2 (Phase 4)**: Depends on Foundational. The test file can be written in parallel with US1. A green run needs US1's methods.
- **User Story 3 (Phase 5)**: Depends on T010 in the same test file. A green `table_data` comparison needs this phase.
- **User Story 4 (Phase 6)**: Depends on US1 (reader) and US3 (identity). Owns the reported pytest command.
- **Polish (Phase 7)**: Depends on US4

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. No dependency on US2, US3, or US4.
- **User Story 2 (P1)**: Starts after Foundational. Calls US1 methods. Independently testable as a module once those methods exist.
- **User Story 3 (P1)**: Starts after T010. Does not edit the Screen 2 test.
- **User Story 4 (P2)**: Starts after US1 and US3. May edit only `dashboard.screen_3_reference_yaklar` when the corrected export omits a field.

### Within Each User Story

- US1 methods land in order: open, select, visibility, main table, summary export, then the combined reader.
- US2's test is the story. It calls `_row_identity` completed in US3.
- US4's pytest runs after the reader and the identity helper exist. A reader fix is followed by one confirmation run. A golden omission edit is followed by that same confirmation, not by an extra third run.

### Parallel Opportunities

- T002 can run alongside T001.
- After T003, T010 (test module) can be written while T004–T009 (page methods) are written.
- T014 and T015 touch different files and can run together after US4. T016 waits until both finish.

---

## Parallel Example: User Story 1 and User Story 2

```text
# After T003, different files:
Task: "T004–T009 Screen 3 methods in pages/authorities_status/page.py"
Task: "T010 test_authorities_screen3_matches_golden in tests/sanity/authorities_status_dashboard/test_screen3_sanity.py"
```

```text
# After US4, different files:
Task: "T014 Screen 3 rows in docs/COVERAGE_CATALOG.md"
Task: "T015 Screen 2 pytest only if a shared reader default changed"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `read_screen_3_metrics()` returns `date`, `filters`, `table_data`, and `show_as_table_summary` without returning `title`

### Incremental Delivery

1. Setup + Foundational → Screen 3 idle exists and Screen 1 / Screen 2 idle stay
2. User Story 1 → Screen 3 opens, filters, and reads (MVP reader)
3. User Story 2 → golden walk skips `title` and fails on a missing anchor
4. User Story 3 → `table_data` rows match on `רשות`
5. User Story 4 → full cell text, one pytest report, omission-only golden edit
6. Polish → catalog row and a closed-file check

A green `test_authorities_screen3_matches_golden` needs US1, US2, and US3. US1 alone is the reader MVP.

### Parallel Team Strategy

1. Complete Setup and Foundational together.
2. One person writes `pages/authorities_status/page.py` (US1, then US4 fixes). Another writes `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` (US2, then US3).
3. The pytest command in T013 starts only after both files are in place.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to spec.md user stories
- US1, US2, and US3 are P1. US4 is P2.
- Do not call `VisualTable.read_rows` for Screen 3. Use `extract_visual_as_table(..., prefer_native=False)`.
- Do not modify Screen 1 or Screen 2 tests or their golden blocks.
- Fleet smoke is not a gate because Layer 0 and Layer 2 are not edited.

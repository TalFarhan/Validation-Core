---
description: "Task list for Screen 2 golden YAML repair and remaining readers"
---

# Tasks: Screen 2 Golden YAML Repair and Remaining Readers

**Input**: Design documents from `/specs/056-screen2-yaml-coverage/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen2-yaml-coverage.md, quickstart.md

**Tests**: The feature does not ask for a new test module or TDD. User Story 1 is checked by `yaml.safe_load`. User Story 2 extends the existing `test_authorities_screen2_matches_golden` and is checked by that pytest. Fleet smoke is not a gate: `core/portal` and `core/components` are not edited. Screen 1 sanity and Authorities smoke are not edited and are not gates.

**Organization**: Tasks follow spec.md. US1 repairs `data/reshuyot/db_sanity.yaml`. US2 adds the two Screen 2 readers and the two test edits that make those blocks actually get compared. US2's pytest depends on US1. The page and test edits may be written beside the YAML edit because they are different files.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1 or US2 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Golden file (edit indentation only): `data/reshuyot/db_sanity.yaml` (`dashboard.screen_2_service_targets`)
- Page: `pages/authorities_status/page.py` (`AuthoritiesStatusPage`)
- Existing sanity test (two edits only): `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`
- Contract: `specs/056-screen2-yaml-coverage/contracts/screen2-yaml-coverage.md`
- OFF-LIMITS: `core/`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/ui/authorities_status_dashboard/`, `tests/sanity/authorities_status_dashboard/conftest.py`, root `conftest.py`, `docs/COVERAGE_CATALOG.md`, `pages/hosen_status/`, `data/hosen/`, `db/`, `specs/054-authorities-screen2-sanity/`, `specs/055-reportportal-launch-enrichment/`, `tests/helpers/`

Do not switch git branches. Checkout stays `054-authorities-screen2-sanity`. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed golden numbers, dates, authority names, or `23/06/2025` in the page or the test. Comments inside new functions stay English. Hebrew stays in locator and column-role constants. Do not load the YAML from the page. Do not import `test_screen1_sanity.py` or Hosen.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the broken load plus the Screen 2 surface that already exists

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/056-screen2-yaml-coverage"`. Git checkout stays `054-authorities-screen2-sanity`. Do not edit `core/`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/ui/authorities_status_dashboard/`, root `conftest.py`, `docs/COVERAGE_CATALOG.md`, `specs/054-authorities-screen2-sanity/`, or `specs/055-reportportal-launch-enrichment/`.
- [X] T002 [P] Inventory without editing product code. Run `yaml.safe_load` on `data/reshuyot/db_sanity.yaml` and confirm `ParserError` at line 382 (`expected <block end>, but found '-'`). Confirm `grade_trends:` and the following `data:` list of `{date, scores}` share an indent, and that `final_grade_trend:` is followed by a second `data:` at that same indent. In `pages/authorities_status/page.py`, confirm `read_screen_2_metrics` returns `date`, `filters`, `sector_profile`, `protection_data`, `service_targets`, `grade_trends` (`None`), and `data` from `_read_grade_trends`, and that `screen_2_section_visible` is false for `title` and `grade_trends`. Confirm `VisualTable` is already imported from `core.components.visual_table`. In `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, confirm `_row_identity` returns `name`, else `date`, else `title`.

**Checkpoint**: The slice directory is pinned. The parse error and the 054 reader shape are recorded. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Lock the region and the methods this slice must not rewrite

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `data/reshuyot/db_sanity.yaml`, identify the preserve range and do not edit it in this task: from `grade_trends:` through the last `scores` row of the sibling `data` list (the `{date, scores}` rows ending at `23/06/2025`). That `data` key must stay a sibling of `grade_trends`, not a child. In `pages/authorities_status/page.py`, do not change the signatures of `open_screen_2`, `select_screen_2_filter`, `wait_for_screen_2_idle`, `screen_2_section_visible`, or `read_screen_2_metrics`. Do not change `_read_grade_trends` or the `מגמת ציון מחוזי` label on `_SCREEN_2_SECTION_LABELS["data"]`. Do not edit `core/components/visual_table.py`.

**Checkpoint**: The legacy trend list and the existing Screen 2 methods are the base US1 and US2 extend.

---

## Phase 3: User Story 1 - Golden file loads without dropping Screen 2 rows (Priority: P1) 🎯 MVP

**Goal**: `yaml.safe_load` succeeds. `grade_trends` stays null. Sibling `data` stays the `{date, scores}` list. `final_grade_trend.data` and `table_data` are nested under `dashboard.screen_2_service_targets`.

**Independent Test**: The Python check in `specs/056-screen2-yaml-coverage/quickstart.md` prints `ok` and three counts, with no `ParserError`.

### Implementation for User Story 1

- [X] T004 [US1] In `data/reshuyot/db_sanity.yaml`, nest the final-grade series under `final_grade_trend` so it does not overwrite sibling `data`. Keep `final_grade_trend` at the same indent as `grade_trends`. Put child `data:` two spaces deeper. Put the sequence dashes at that same deeper column, and the row fields two spaces past the dash, matching how `service_targets` nests `name` under its dash. Move only the existing `English_Date` / `ציון_רשותי` rows (14/06/2025 through 27/06/2025). Do not change any number, date, or Hebrew string. Keep `selected: true` only on the `23/06/2025` row. Keep `ציון_רשותי: "ללא ציון"` as a string on the last row. Do not reindent the preserve range from T003.
- [X] T005 [US1] In `data/reshuyot/db_sanity.yaml`, nest `table_data` as a list under `screen_2_service_targets`. Put the sequence dash at the same column as the `service_targets` dashes (four spaces), and put each column key two spaces past the dash. Keep every value, including `מחוז: "מחוז דרום"` and the header `סניטצייה` (do not rename it to `סניטציה`). Do not edit the preserve range from T003. Do not edit `final_grade_trend` values from T004.
- [X] T006 [US1] From the repo root, run the parse check in `specs/056-screen2-yaml-coverage/quickstart.md`. It must print `ok` with three counts: legacy `data` rows, `final_grade_trend.data` rows, and `table_data` rows. Assert `grade_trends is None`, `data[0]` contains `scores`, `final_grade_trend["data"][0]` contains `English_Date` and `ציון_רשותי`, and `table_data[0]["מחוז"]` is `מחוז דרום`. If this fails, fix indentation in `data/reshuyot/db_sanity.yaml` only. Do not change values to make it pass.

**Checkpoint**: The golden file parses. Legacy trend rows and the new blocks are both present. The page is still the 054 reader.

---

## Phase 4: User Story 2 - Screen 2 read covers the new blocks (Priority: P1)

**Goal**: `read_screen_2_metrics()` returns `final_grade_trend` and `table_data` beside every existing key, the anchors are true when those visuals are on Screen 2, and the existing walk compares both blocks instead of skipping or collapsing them.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v` passes, and `final_grade_trend` and `table_data` are in `checked`.

### Implementation for User Story 2

- [X] T007 [P] [US2] In `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, extend `_row_identity` only. After the `date` check and before the `title` fallback, return `English_Date` when the first golden object has that key, else return `מחוז` when it has that key. Leave `name` first and `date` second so `service_targets` and sibling `data` stay on those keys. After the walk in `test_authorities_screen2_matches_golden`, if `final_grade_trend` or `table_data` is in the golden block and not in `checked`, raise `AssertionError` with the text `dashboard.screen_2_service_targets.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק`. Do not change `assert_value`, `_assert_rows`, `_assert_tree`, the `ui=` / `golden=` template, the fixture, the marker, or the apply order. Do not add locators. Do not import `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`.
- [X] T008 [US2] In `pages/authorities_status/page.py`, extend `screen_2_section_visible`. Keep the existing branches for `date`, `filters`, `sector_profile`, `protection_data`, `service_targets`, and `data`. Return true for `final_grade_trend` when that visual's heading is visible, or when a chart host can be marked that is not the `מגמת ציון מחוזי` host from `_trends_heading` and not the `יעדי השירות` visual. Return true for `table_data` when that visual's heading is visible, or when a visible grid or matrix has a `מחוז` column and a `ציון סופי` column. Copy a live heading into `_SCREEN_2_SECTION_LABELS` when the open report shows one. Return false for `title`, `grade_trends`, and any other section. A locator error returns false and does not raise. Do not embed a golden score, date, or authority name. Do not change `section_anchor_visible`.
- [X] T009 [US2] In `pages/authorities_status/page.py`, add a private reader and include `final_grade_trend` in `read_screen_2_metrics`. Keep the existing keys, including `grade_trends: None` and `data` from `_read_grade_trends`. Return `{"data": []}` when the host cannot be marked. Otherwise mark a host with `_chart_host` using a new attribute (do not reuse `data-authorities-s2-trend`), then call `VisualTable(self.page, self._report_frame(), timeout_ms=self.timeout).read_rows(host, name="final_grade_trend")`. Remove the attribute in a `finally` block. Map rows on the page: a `DD/MM/YYYY` column becomes `English_Date`; a header that folds to `ציון רשותי` or `ציון_רשותי` becomes `ציון_רשותי`. Leave `ללא ציון` as text. Do not hardcode category scores or dates. Before `read_rows`, if Show-as-a-table would clear selection, read `aria-selected` or the single emphasized point and remember its date. After mapping, set `selected: True` on at most that one row. Do not infer selection from the slicer date. Do not hardcode `23/06/2025`. Do not edit `core/components/visual_table.py`.
- [X] T010 [US2] In `pages/authorities_status/page.py`, add a private reader and include `table_data` in `read_screen_2_metrics`. Return `[]` when no host is visible. If a visible grid already has `מחוז` and `ציון סופי` headers, read that grid (compose `collect_virtualized_rows` from `core.components.virtual_grid` when the grid is virtualized; do not edit that module). Otherwise mark the matrix host and call `VisualTable.read_rows` the same way as T009, with a distinct attribute removed in `finally`. Map each header to the displayed string after bidi stripping, so a header `סניטצייה` stays `סניטצייה`. Row identity is `מחוז`. Do not hardcode `מחוז דרום` or any score. Do not treat `_chart_skip` as the anchor for this table. Do not change the `service_targets` reader.
- [X] T011 [US2] Add a tab or view toggle only if a live Screen 2 page hides `final_grade_trend` or `table_data` behind a control that `open_screen_2` does not already show. If both visuals are on that page, do not add a method: this task is done with no code change. If a control is required, add the smallest method on `pages/authorities_status/page.py` that clicks the visible `tab` or `button` and then calls `wait_for_screen_2_idle`. Call it from `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` after the filter loop and before `read_screen_2_metrics`. Do not use `sleep`, `wait_for_timeout`, or `networkidle`. Show-as-a-table stays inside `VisualTable.read_rows`.

**Checkpoint**: The page returns both new keys. The test matches final-grade rows on `English_Date` and district rows on `מחוז`, and it fails if either anchor was skipped.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Run the quickstart checks and confirm the diff stays inside the file list

- [ ] T012 Run `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v` from the repo root. The run must pass with `final_grade_trend` and `table_data` compared, not skipped. A value mismatch must keep the path `dashboard.screen_2_service_targets...`. Do not edit `data/reshuyot/db_sanity.yaml` to force a live number to match. If T011's anchor error is the failure, add the toggle from T011 and rerun this command.
- [ ] T013 Confirm the diff does not edit `core/`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/ui/authorities_status_dashboard/`, `tests/sanity/authorities_status_dashboard/conftest.py`, root `conftest.py`, `docs/COVERAGE_CATALOG.md`, `pages/hosen_status/`, `data/hosen/`, `db/`, `specs/054-authorities-screen2-sanity/`, `specs/055-reportportal-launch-enrichment/`, or `tests/helpers/`. Confirm `data/reshuyot/db_sanity.yaml` changed only by indentation of `final_grade_trend` and `table_data`. Fleet smoke is not required.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational. This is the MVP. The file must parse before the sanity module can load it.
- **User Story 2 (Phase 4)**: Depends on Foundational for writing code. Depends on US1 for the independent pytest, because `load_sanity_data()` calls `yaml.safe_load`.
- **Polish (Phase 5)**: Depends on US1 and US2

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. No dependency on US2. Delivers a loadable golden file on its own.
- **User Story 2 (P1)**: Page and test edits do not need the YAML to be saved first, but the story is not done until T006 has passed and T012 passes.

### Within User Story 1

1. T004 nests `final_grade_trend.data` before T005 indents `table_data` (same file).
2. T006 runs only after T004 and T005.

### Within User Story 2

1. T007 (test file) may run in parallel with T008 (page file).
2. T008 anchors, then T009 final-grade reader, then T010 district reader (same page file).
3. T011 is decided from the live page after T008–T010, or during T012 if the anchor error fires.

### Parallel Opportunities

- T002 [P] beside T001 after the feature directory is confirmed.
- T007 [P] beside T008 (test file vs page file). T009 and T010 stay sequential on `pages/authorities_status/page.py`.
- T004–T005 stay sequential on `data/reshuyot/db_sanity.yaml`. They may run beside T007–T010 because the YAML file and the page file are different, as long as T012 waits for both.

---

## Parallel Example: User Story 2

```bash
# Different files after Foundational:
Task: "Extend _row_identity and the not-skipped check in tests/sanity/authorities_status_dashboard/test_screen2_sanity.py"
Task: "Extend screen_2_section_visible in pages/authorities_status/page.py"
```

Then on the page, in order: `final_grade_trend` reader → `table_data` reader → optional toggle.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: the quickstart `yaml.safe_load` check
5. Then US2 and the Screen 2 pytest

### Incremental Delivery

1. Setup + Foundational → preserve range locked, no behavior change
2. User Story 1 → golden file parses, legacy `data` and the new blocks coexist (MVP)
3. User Story 2 → readers and row identity, then the sanity test covers both new blocks
4. Polish → pytest plus a diff check of the closed files

### Parallel Team Strategy

One implementer should own `data/reshuyot/db_sanity.yaml` (T004–T006). A second can own `pages/authorities_status/page.py` (T008–T011) and a third can edit `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` (T007). T012 starts only after T006 and T007–T011.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to US1 or US2
- Do not nest the legacy `{date, scores}` list under `grade_trends`
- `selected: true` is read from the visual, not from the YAML and not from the slicer
- A green pytest that skipped `final_grade_trend` or `table_data` does not meet US2
- Done when T006 and T012 pass and T013 shows no closed-file edits
- Avoid: editing `core/`, rewriting golden values, `sleep` / `networkidle`, hardcoded `23/06/2025`

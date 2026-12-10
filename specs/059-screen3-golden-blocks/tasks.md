---
description: "Task list for Screen 3 golden block validation"
---

# Tasks: Screen 3 Golden Block Validation

**Input**: Design documents from `specs/059-screen3-golden-blocks/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen3-golden-blocks.md, quickstart.md

**Tests**: No new test module. The spec's checks are `git diff`, the read-only parse in `specs/059-screen3-golden-blocks/quickstart.md`, and the existing Screen 3 sanity command only when the diff lists a Screen 3 path. Fleet smoke is not a task: this slice does not edit `core/portal`, `ReportShell`, Layer 2, or fleet navigation.

**Organization**: US1 lists the Screen 3 diff and stops the slice when that list is empty. US2 proves a Screen 3 file still parses and that any new key stays nested. US3 runs the existing sanity test once only for a non-empty list, fixes a reader only for a visible-column or multi-line defect, and copies values onto the diff paths. US4 runs that same test once more only after such an update, then reports the result. No test file is rewritten.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no unfinished dependency)
- **[Story]**: US1 (diff inventory), US2 (parse and nesting), US3 (live values), US4 (one confirmation run)
- Exact file paths are included in each description

## Path conventions

- Golden files: `data/reshuyot/db_sanity.yaml`, `data/hosen/db_sanity.yaml`, `data/hasbara/db_sanity.yaml`
- Hosen Screen 3 block: `hosen_dashboard.screen_3_geographic_investigation` in `data/hosen/db_sanity.yaml`
- Hosen loader and walk: `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` (do not edit)
- Hosen reader: `pages/hosen_status/page.py` (`read_screen_3_metrics`)
- Hasbara Screen 3 block: `hasbara_dashboard.screen_3_satisfaction_feedback` in `data/hasbara/db_sanity.yaml`
- Hasbara tests: `tests/sanity/public_inquiries_dashboard/test_data_validation.py` (do not edit)
- Hasbara reader, only if that block is in the diff: `pages/public_inquiries/page.py`
- Contract: `specs/059-screen3-golden-blocks/contracts/screen3-golden-blocks.md`
- Do not edit `core/`, `pages/authorities_status/page.py`, `data/reshuyot/db_sanity.yaml`, root `conftest.py`, `db/`, or specs `054`, `056`, `057`, `058`

## Scope rules (every story task)

- Validate only key paths `git diff` shows as added or value-edited under a Screen 3 block. A newline-only change on an existing scalar is not a value edit.
- Research on 2026-12-07 lists no Screen 3 path. The dirty keys `final_grade_trend` and `table_data` sit under `dashboard.screen_2_service_targets` in `data/reshuyot/db_sanity.yaml` and belong to feature 058. If the diff disagrees, follow the diff.
- An empty Screen 3 list stops the slice: no golden edit, no page edit, no test edit, and no pytest run.
- Do not add `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` or `read_screen_3_metrics` on `pages/authorities_status/page.py`.
- Do not change assertion helpers, `_row_key`, the `sanity` marker, the fixture, the filter order, or the `ui=` / `golden=` text in `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` or `tests/sanity/public_inquiries_dashboard/test_data_validation.py`.
- Do not hardcode a date, a filter label, a municipality name, a column whitelist, or an expected number to force a pass. The examples `יקל"ר` and `אמ"ל` show how to quote a string that contains a quotation mark. They are not values to insert.
- Apply only the filters already declared in the Screen 3 golden block. The existing test already does this. Do not add a slicer or a `view_mode` key.
- Edit a golden file in place. Do not round-trip it through a YAML dumper. Keep UTF-8 and Hebrew. Quote a string that contains a quote or a colon.
- No `sleep`, `wait_for_timeout`, or `networkidle`.
- Do not switch the git branch. Stay on `054-authorities-screen2-sanity`.
- One diagnostic pytest run (US3) and one confirmation run (US4), and only when the Screen 3 list is non-empty and the live read is usable. Do not start a third run.

---

## Phase 1: Setup (Shared Context)

**Purpose**: Pin this slice and leave the earlier specs alone.

- [X] T001 Confirm the git checkout is `054-authorities-screen2-sanity` and `.specify/feature.json` has `"feature_directory": "specs/059-screen3-golden-blocks"`. Do not checkout another branch. Do not edit `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/`, or `specs/058-extended-golden-blocks/`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Name the existing Screen 3 loader, assertion rules, and reader before any golden value changes.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T002 Read `load_sanity_data`, `_ROOT`, `_BLOCKS`, `_row_key`, `assert_value`, and `test_hosen_screen3_matches_golden` in `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`. Confirm the loader reads `data/hosen/db_sanity.yaml` and returns `hosen_dashboard`, `_ROOT` is `hosen_dashboard.screen_3_geographic_investigation`, the marker is `sanity`, `date_range` is applied when both ends are present, then each `filters` item whose value is not `None`, and `_row_key` returns `date` for a path ending in `.data` and `title` otherwise. Do not edit this file.
- [X] T003 [P] Read `open_geographic_screen`, `select_screen_3_date_range`, `select_screen_3_filter`, `wait_for_screen_3_idle`, `screen_3_section_visible`, and `read_screen_3_metrics` in `pages/hosen_status/page.py`. Confirm the returned dict includes `title`, `date_range`, `filters`, and `graphs` (`final_resilience_score`, `categories`), and that chart rows come from `VisualTable.read_rows`, which returns to the report after Show as a table. Do not edit the page in this task. Do not edit `core/`.
- [X] T004 [P] In `data/reshuyot/db_sanity.yaml` and `pages/authorities_status/page.py`, confirm there is no `screen_3` key and no `read_screen_3_metrics`. Confirm `data/hasbara/db_sanity.yaml` has `hasbara_dashboard.screen_3_satisfaction_feedback` and `tests/sanity/public_inquiries_dashboard/test_data_validation.py` already contains `test_hasbara_screen3_filters_match_golden`, `test_hasbara_screen3_surveys_match_golden`, and `test_hasbara_screen3_distributions_match_golden`. Do not edit any of these files.

**Checkpoint**: The Hosen Screen 3 test and reader are the comparator for a Hosen Screen 3 diff. Authorities Screen 3 is not created. Assertion helpers stay frozen.

---

## Phase 3: User Story 1 - Only a Screen 3 diff is in scope (Priority: P1) 🎯 MVP

**Goal**: Every added or value-edited Screen 3 key path is listed. An empty list is the stop flag for later tasks.

**Independent Test**: `git diff` of the three golden files and the written path list name the same Screen 3 keys. `final_grade_trend` and `table_data` are absent from that list unless the diff shows them under a Screen 3 block.

- [X] T005 [US1] From the repo root, run `git diff -- data/reshuyot/db_sanity.yaml data/hosen/db_sanity.yaml data/hasbara/db_sanity.yaml`. List every added or value-edited key path under `hosen_dashboard.screen_3_geographic_investigation` or `hasbara_dashboard.screen_3_satisfaction_feedback`, including filters, summary cards, main table rows, map states, and `view_mode` when the diff actually changes them. Treat a trailing-newline-only change as not a value edit. Exclude `dashboard.screen_2_service_targets` (`final_grade_trend`, `table_data`). Keep the list, including an empty list, for T007, T008, T009, and T010. Do not edit any golden file in this task. The research baseline is an empty Screen 3 list; replace that baseline when the diff shows Screen 3 paths.

**Checkpoint**: The path list is the only set of golden keys this slice may update. An empty list means later tasks do not edit files and do not start pytest.

---

## Phase 4: User Story 2 - A new Screen 3 key stays nested (Priority: P1)

**Goal**: `yaml.safe_load` succeeds. Any new key sits under the Screen 3 block the test already loads and does not replace a sibling of the same name.

**Independent Test**: The Hosen parse command in `specs/059-screen3-golden-blocks/quickstart.md` prints a line starting with `ok` and two counts, with no `ParserError`.

- [X] T006 [P] [US2] From the repo root, run the Hosen parse command in `specs/059-screen3-golden-blocks/quickstart.md` against `data/hosen/db_sanity.yaml`. Pass means `date_range` has `start` and `end`, `filters` has `level_selected`, `district`, `subdistrict`, and `authority`, `graphs.final_resilience_score.data[0]` has `date`, and `graphs.categories[0]` has `title`. Do not assert a date, a filter label, a municipality name, or a score. Do not edit the file when the command prints `ok`.
- [X] T007 [US2] Only when the T005 list is non-empty and the loaded document replaced a sibling key or the new sequence indent differs from the lists already in that block: edit the golden file named by that list (`data/hosen/db_sanity.yaml` or `data/hasbara/db_sanity.yaml`) in place. Nest the new key under the Screen 3 block the matching test already loads. Keep one field per line, UTF-8, Hebrew characters, and quotes around any string that contains a quote or a colon. Do not change scalars that are outside the T005 list. Do not dump the file. Re-run the T006 command when the edited file is `data/hosen/db_sanity.yaml`, until it prints `ok`. When the T005 list is empty, or T006 already printed `ok` and no new key is mis-nested, leave both golden files untouched.

**Checkpoint**: The Screen 3 file that this slice is allowed to touch still loads. An empty T005 list left every golden file untouched.

---

## Phase 5: User Story 3 - The live read supplies the new Screen 3 values (Priority: P1)

**Goal**: For a non-empty T005 list, one diagnostic sanity run. Added paths then contain only the columns and values the corrected reader returns for the filters already in that golden block. Empty data, `NaN`, `Error`, or a broken layout stops the slice.

**Independent Test**: When T005 is empty, pytest was not started and `git diff` of the three golden files still shows no Screen 3 value edit from this slice. When T005 is non-empty, failures are `<yaml path>: ui=... golden=...`, and after T010 the golden diff for this slice is limited to the T005 paths.

- [X] T008 [US3] If the T005 list is empty, do not run pytest and do not edit any file. Record the command as none. If the list names paths under `hosen_dashboard.screen_3_geographic_investigation`, run `pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v` once from the repo root. If the list names paths under `hasbara_dashboard.screen_3_satisfaction_feedback`, run `pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -v -k "hasbara_screen3"` once. Do not edit any file during the run. Record each failure path, the `ui` value, and the `golden` value. The test applies only the filters that same golden block already declares. If the block declares `view_mode` or a drill-down, confirm the reader already executes it and returns to the report; do not add that transition to the test. If the live UI for a T005 path is empty, `NaN`, `Error`, or a broken layout where that block expects data, stop this slice: do not continue to T009 or T010, and do not write that state into the golden file. Ignore failures whose path is not in the T005 list when deciding later edits.
- [X] T009 [US3] Using the T008 failure text, edit the reader only when a T005 block drops, shifts, or truncates a visible column or a multi-line text field. For a Hosen path, edit `pages/hosen_status/page.py` (`read_screen_3_metrics` and the chart reader it already calls). For a Hasbara path, edit `pages/public_inquiries/page.py`. If `ui='missing'` and the raw export header is present, keep that header in the mapper. If the visual shows the column or the full multi-line text and the export does not, or cells sit under the wrong header, or cell text is cut off, fix that extraction. If the reader raises before the walk, fix it so the visible columns are returned. If the identity key the test already uses (`date` or `title` on the Hosen test; the key `tests/sanity/public_inquiries_dashboard/test_data_validation.py` already uses for a Hasbara list) is missing from a visible table, fix the reader and do not delete that key. If the export and the visual both omit a non-identity field, do not edit the page for that field. If T008 did not run, stopped for a product bug, or shows no such defect, leave both pages unchanged. Do not add a date, filter label, municipality name, column whitelist, or expected number. Do not edit `core/` or either test module.
- [X] T010 [US3] Only after a usable T008 read, update in place the T005 paths in the golden file that contains them (`data/hosen/db_sanity.yaml` or `data/hasbara/db_sanity.yaml`) from the corrected reader value for the filters that block already declares. Keep the row identity key the test already uses on every row. Write only columns that read returned. Store a fractional numeric display as a YAML float, a whole number as an int, and other text, including multi-line Hebrew, as a quoted string when it contains a quote or a colon. Drop a non-identity golden field the export does not return. Do not add `view_mode` unless that corrected read returns it. Do not change keys outside the T005 list. Do not dump the file. If T005 is empty or T008 stopped for a product bug, leave every golden file untouched.
- [X] T011 [US3] If T010 edited `data/hosen/db_sanity.yaml`, re-run the parse command from T006. It must print `ok`, and `graphs.final_resilience_score.data[0]` must still contain `date`. If T010 edited `data/hasbara/db_sanity.yaml`, `yaml.safe_load` of that file must succeed and `screen_3_satisfaction_feedback` must still be the block the Hasbara tests load. If T010 edited nothing, do not rewrite a file to satisfy this task. Do not start the sanity test again in this task.

**Checkpoint**: Either the slice stopped with an empty inventory or a product bug, or the extended Screen 3 paths match the corrected read. The test modules are unchanged.

---

## Phase 6: User Story 4 - One re-run is the report (Priority: P2)

**Goal**: When US3 updated the golden file or the reader, the same sanity command runs once. The outcome is reported without a follow-up edit. An empty inventory reports that no command ran.

**Independent Test**: Pytest in this phase runs at most once, with the same file, marker, and verbosity as T008. The report names the command or `none`, pass or fail when a command ran, and every YAML path whose columns or values changed. No third invocation exists.

- [X] T012 [US4] If T008 did not run, or T008 stopped for a product bug, do not run pytest. If T010 edited a golden file or T009 edited a reader, run the same command T008 used, once, from the repo root. Do not edit `data/hosen/db_sanity.yaml`, `data/hasbara/db_sanity.yaml`, `pages/hosen_status/page.py`, `pages/public_inquiries/page.py`, `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`, or `tests/sanity/public_inquiries_dashboard/test_data_validation.py` before or after this run. If a path outside the T005 list fails, leave it failed.
- [X] T013 [US4] Report the T012 command or `none`, pass or fail when a command ran, and the YAML paths updated by this slice. Compare `git diff` of `data/hosen/db_sanity.yaml` and `data/hasbara/db_sanity.yaml` with the T005 list. A product-bug stop from T008 reports the YAML path and the live state (`empty`, `NaN`, `Error`, or broken layout) and an empty update list. Do not write a new document under `specs/`. Do not run pytest again.

**Checkpoint**: The confirmation result is final for this slice, including an empty inventory and a failure on a path T005 did not list.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Prove the slice did not rewrite the suite or the closed files.

- [X] T014 Confirm this slice's edits do not include `core/`, `pages/authorities_status/page.py`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, root `conftest.py`, `db/`, `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/`, or `specs/058-extended-golden-blocks/`. Confirm `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` and `tests/sanity/public_inquiries_dashboard/test_data_validation.py` gained no assertion-helper edit. Confirm a page edit happened only in T009 for a visible-column or multi-line defect. Confirm golden value changes from this slice are limited to the T005 paths. Do not run `pytest tests/ui/fleet_dashboard/`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational. This is the MVP. No golden values change.
- **User Story 2 (Phase 4)**: Depends on Foundational. The read-only parse may run beside US1. A nesting repair waits until the US1 list exists.
- **User Story 3 (Phase 5)**: Depends on US1 (which paths) and US2 (file parses). One diagnostic pytest only when the list is non-empty, then the reader fix if needed, then the golden edit.
- **User Story 4 (Phase 6)**: Depends on US3. One confirmation pytest only after a golden or reader update. No third run.
- **Polish (Phase 7)**: Depends on US4.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. No dependency on US2, US3, or US4. Delivers the path list, which may be empty, on its own.
- **User Story 2 (P1)**: Starts after Foundational. Independently testable by the parse command. Does not need the live portal.
- **User Story 3 (P1)**: Starts after US1 and US2. Does not need US4. An empty T005 list completes US3 without pytest.
- **User Story 4 (P2)**: Starts after US3. Independently testable as the report. Does not authorize more edits.

### Within User Story 3

1. T008 runs before T009 and T010.
2. A product-bug stop in T008 skips T009 and T010.
3. T009 finishes before T010 so golden values come from the corrected read.
4. T011 runs after T010 and does not launch pytest.

### Within User Story 4

1. T012 runs at most once, and only after a T009 or T010 edit.
2. T013 reports T012 and does not run pytest again.

### Parallel Opportunities

- T003 [P] and T004 [P] beside T002 after T001 (page file, authorities files, and the Hosen test file; all read-only).
- T006 [P] beside T005 after Foundational (parse vs `git diff`, both read-only until a nesting defect is proven).
- T007 waits for T005 and T006, and edits a golden file only when the Screen 3 list is non-empty and nesting is wrong.
- T008, T009, T010, T011, T012, and T013 stay sequential.

---

## Parallel Example: User Story 1 and User Story 2

```bash
# Read-only, different commands, after Foundational:
Task: "List Screen 3 paths from git diff of data/reshuyot/db_sanity.yaml, data/hosen/db_sanity.yaml, and data/hasbara/db_sanity.yaml"
Task: "Run the quickstart yaml.safe_load check against data/hosen/db_sanity.yaml"
```

Do not start a nesting repair, a pytest run, or a golden value edit until both of those have finished. An empty Screen 3 list ends the slice before pytest.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: the path list matches `git diff` and contains only Screen 3 keys
5. When the list is empty, US2 confirms the Hosen file still parses, and US3 and US4 report that no sanity command ran
6. When the list is non-empty, US3 performs one diagnostic run and the golden update, and US4 performs one confirmation run

### Incremental Delivery

1. Setup + Foundational → the Hosen loader, reader, and frozen assertion rules are named
2. User Story 1 → the Screen 3 path list is the scope (MVP)
3. User Story 2 → the Screen 3 file parses and new keys stay nested
4. User Story 3 → golden values for those paths come from the corrected live read, or the slice stops on a product bug
5. User Story 4 → one confirmation run is reported, or the report says no command ran
6. Polish → this slice's diff stays inside the allowed files

### Parallel Team Strategy

One implementer owns the golden file named by T005 (T007 and T010). A second may read `pages/hosen_status/page.py` during T003 and may edit it only in T009, after T008. Nobody edits `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` or `tests/sanity/public_inquiries_dashboard/test_data_validation.py`. T012 starts only after T011, and only when T009 or T010 changed a file.

---

## Notes

- [P] tasks are read-only pairs. A golden file and a page are never edited in parallel.
- User story tasks use [US1] through [US4]. Setup, Foundational, and Polish do not.
- Do not change assertion rules so a confirmation run passes.
- Do not commit unless the user asks.
- Stop after T013 even when the confirmation run fails on a path outside the T005 list, and stop earlier when T008 reports a product bug.

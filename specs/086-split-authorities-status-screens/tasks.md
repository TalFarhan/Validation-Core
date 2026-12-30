# Tasks: Split Authorities Status Dashboard by Screen

**Input**: Design documents from `/specs/086-split-authorities-status-screens/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [method-mapping.md](method-mapping.md), [contracts/authorities-page.md](contracts/authorities-page.md), [quickstart.md](quickstart.md)

**Tests**: Run existing tests only. Do not add new tests or validation checks, and do not change dashboard behavior.

**Organization**: Tasks are grouped by user story. Shared behavior (US3) is extracted first because every screen depends on it. Each screen migration is followed immediately by its existing tests.

## Migration rules

- Use `specs/086-split-authorities-status-screens/method-mapping.md` as the single source for assigning definitions and JavaScript files.
- Move definitions with their comments and nested functions, retain currently unused definitions, and remove each moved definition from its previous location in the same step.
- Preserve method names, signatures, defaults, error-message text, waits, retries, and cleanup behavior.
- Keep all dashboard-specific code under `pages/authorities_status/`, keep each shared definition in one place, and import only public module-level names across modules.
- Save a rollback snapshot of `pages/authorities_status/`, `tests/unit/test_page_reader_errors.py`, and `tests/unit/test_shared_powerbi_actions.py` outside the repository before each migration. If a step regresses, restore only that step's files and remove only files created by that step.
- Compare individual test results with `specs/086-split-authorities-status-screens/baseline.json` and record them in `specs/086-split-authorities-status-screens/verification.md`. List and explain every pass/fail/skip change. Do not begin the next migration until the current verification passes. If live tests cannot run, mark the step unverified.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the pre-move mapping and preserve the current working state.

- [X] T001 Confirm the SHA-256 of `pages/authorities_status/page.py` matches `specs/086-split-authorities-status-screens/method-mapping.md` and that all 365 methods and 41 other definitions have exactly one target; update the mapping before moving any code if the source has changed.
- [X] T002 Save the current working-tree copies of `pages/authorities_status/page.py`, `tests/unit/test_page_reader_errors.py`, and `tests/unit/test_shared_powerbi_actions.py` to `$env:TEMP/authorities-split-baseline/`, preserving existing uncommitted work.
- [X] T003 Create `specs/086-split-authorities-status-screens/verification.md` to record each delivery step, its test results, and any differences from the baseline.

**Checkpoint**: The mapping is confirmed and the original working state is saved.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Record baseline results before any code moves.

**⚠️ CRITICAL**: No migration can begin until this phase is complete.

- [X] T004 Run `python -m pytest tests/unit tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard tests/ui/fleet_dashboard --junitxml="$env:TEMP/authorities-split-baseline/baseline.xml"` and record each test's pass, fail, or skip result in `specs/086-split-authorities-status-screens/baseline.json`.
- [X] T005 Record the existing public and private method signatures of `AuthoritiesStatusPage` from `pages/authorities_status/page.py` in `specs/086-split-authorities-status-screens/baseline.json`, including `DASHBOARD_SEARCH_TERM`, for later comparison with `specs/086-split-authorities-status-screens/contracts/authorities-page.md`.

**Checkpoint**: Baseline is recorded; migration can begin.

---

## Phase 3: User Story 3 - Maintain Shared Behavior Once (Priority: P2)

**Goal**: Keep behavior shared by the Authorities Status screens in one common module.

**Independent Test**: Review `pages/authorities_status/common.py` and run all existing Authorities Status tests to confirm shared navigation, filtering, reading, and table-view behavior remain unchanged.

### Implementation for User Story 3

- [X] T006 [US3] Save a rollback snapshot, then move every definition mapped to common from `pages/authorities_status/page.py` into `pages/authorities_status/common.py` as `AuthoritiesStatusCommon(ReportShell)`, including `__init__`, `DASHBOARD_SEARCH_TERM`, and `_report_ready_locator`; make the remaining `AuthoritiesStatusPage` inherit from `AuthoritiesStatusCommon`.
- [X] T007 [US3] Rename the cross-module definitions listed in `specs/086-split-authorities-status-screens/method-mapping.md` to their public names in `pages/authorities_status/common.py` (`HEBREW`, `FILTER_ROLES`, `SKIP_CELL`, `DATE_CELL`, `plain`, `measure_text`, `summary_mapping`, `fold_quotes`, `quote_spellings`, `canon_date`), update Python references in `pages/authorities_status/page.py`, and leave strings and unrelated local variables unchanged.
- [X] T008 [US3] Add cached public `load_script(relative_path)` to `pages/authorities_status/common.py`, reading UTF-8 files relative to `pages/authorities_status/js/` and allowing missing-file and decoding errors to propagate.
- [X] T009 [US3] Extract the 27 common JavaScript occurrences listed in `specs/086-split-authorities-status-screens/method-mapping.md` into `pages/authorities_status/js/common/`, load them into module-level constants in `pages/authorities_status/common.py`, and preserve the dynamic `_back_control_script` output using unique placeholders for `found` and `missing`.
- [X] T010 [US3] Redirect existing patches affected by the common extraction in `tests/unit/test_page_reader_errors.py` and `tests/unit/test_shared_powerbi_actions.py` to `pages/authorities_status/common.py`, preserving all assertions and scenarios.
- [X] T011 [US3] Run `python -m pytest tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard tests/ui/fleet_dashboard`, confirm failed reads still fail and fleet smoke tests pass at 100%, and record the comparison in `specs/086-split-authorities-status-screens/verification.md`.

**Checkpoint**: Shared behavior is in one module, and all seven screens still work.

---

## Phase 4: User Story 1 - Understand and Maintain One Screen Independently (Priority: P1)

**Goal**: Give each of the seven screens its own module and class while retaining the existing facade.

**Independent Test**: After each screen moves, locate that screen's filters, readers, and supporting definitions in its module and run that screen's existing tests. Other screens continue to work through the facade.

### Implementation for User Story 1

#### Screen 1

- [X] T012 [US1] Save a rollback snapshot, move the 34 methods and all supporting definitions mapped to Screen 1 in `specs/086-split-authorities-status-screens/method-mapping.md` from `pages/authorities_status/page.py` to `pages/authorities_status/screen1.py`, define `AuthoritiesStatusScreen1(AuthoritiesStatusCommon)`, and add it to the bases of `AuthoritiesStatusPage` in `pages/authorities_status/page.py`.
- [X] T013 [US1] Extract the 8 long JavaScript occurrences from `pages/authorities_status/screen1.py` into `pages/authorities_status/js/screen1/` using the filenames in `specs/086-split-authorities-status-screens/method-mapping.md`, and replace each literal with a module-level constant loaded through `load_script`.
- [X] T014 [US1] Redirect only the unit-test patches affected by Screen 1 in `tests/unit/test_page_reader_errors.py` and `tests/unit/test_shared_powerbi_actions.py`, then run `python -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`; confirm fleet smoke tests pass at 100% and record the baseline comparison in `specs/086-split-authorities-status-screens/verification.md` before moving the next screen. Also rerun `python -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/sanity/authorities_status_dashboard/test_screen6_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` because shared filter helpers retain the default Screen 1 readiness callback.

**Checkpoint**: Screen 1 is independently maintained and verified; this is the first complete screen increment.

#### Screen 2

- [X] T015 [US1] Save a rollback snapshot, move the 74 methods and all supporting definitions mapped to Screen 2 in `specs/086-split-authorities-status-screens/method-mapping.md` from `pages/authorities_status/page.py` to `pages/authorities_status/screen2.py`, define `AuthoritiesStatusScreen2(AuthoritiesStatusCommon)`, and add it to the bases of `AuthoritiesStatusPage` in `pages/authorities_status/page.py`.
- [X] T016 [US1] Extract the 22 long JavaScript occurrences from `pages/authorities_status/screen2.py` into `pages/authorities_status/js/screen2/` using the filenames in `specs/086-split-authorities-status-screens/method-mapping.md`, and replace each literal with a module-level constant loaded through `load_script`.
- [X] T017 [US1] Redirect only the unit-test patches affected by Screen 2 in `tests/unit/test_page_reader_errors.py` and `tests/unit/test_shared_powerbi_actions.py`, then run `python -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`; confirm fleet smoke tests pass at 100% and record the baseline comparison in `specs/086-split-authorities-status-screens/verification.md` before moving the next screen.

- [X] T018 [US1] Review `pages/authorities_status/common.py`, `pages/authorities_status/screen1.py`, and `pages/authorities_status/screen2.py` to confirm shared capabilities have one implementation and both screens reuse it; record the result in `specs/086-split-authorities-status-screens/verification.md`.

#### Screen 3

- [X] T019 [US1] Save a rollback snapshot, move the 15 methods and all supporting definitions mapped to Screen 3 in `specs/086-split-authorities-status-screens/method-mapping.md` from `pages/authorities_status/page.py` to `pages/authorities_status/screen3.py`, define `AuthoritiesStatusScreen3(AuthoritiesStatusCommon)`, and add it to the bases of `AuthoritiesStatusPage` in `pages/authorities_status/page.py`.
- [X] T020 [US1] Extract Screen 3's JavaScript from `pages/authorities_status/screen3.py` according to `specs/086-split-authorities-status-screens/method-mapping.md`, creating the Screen 3 script under `pages/authorities_status/js/screen3/` and the shared identical cleanup script `pages/authorities_status/js/common/clear_attribute_marks.js`; load both through `load_script`.
- [X] T021 [US1] Redirect only the unit-test patches affected by Screen 3 in `tests/unit/test_page_reader_errors.py` and `tests/unit/test_shared_powerbi_actions.py`, then run `python -m pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`; confirm fleet smoke tests pass at 100% and record the baseline comparison in `specs/086-split-authorities-status-screens/verification.md` before moving the next screen.

#### Screen 4

- [X] T022 [US1] Save a rollback snapshot, move the 5 methods and all supporting definitions mapped to Screen 4 in `specs/086-split-authorities-status-screens/method-mapping.md` from `pages/authorities_status/page.py` to `pages/authorities_status/screen4.py`, define `AuthoritiesStatusScreen4(AuthoritiesStatusCommon)`, and add it to the bases of `AuthoritiesStatusPage` in `pages/authorities_status/page.py`.
- [X] T023 [US1] Redirect only the unit-test patches affected by Screen 4 in `tests/unit/test_page_reader_errors.py` and `tests/unit/test_shared_powerbi_actions.py`, then run `python -m pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`; confirm fleet smoke tests pass at 100% and record the baseline comparison in `specs/086-split-authorities-status-screens/verification.md` before moving the next screen. If the moved screen affects other Screens 4–7 through the shared dispatcher, rerun those screens' existing sanity tests as well.

#### Screen 5

- [X] T024 [US1] Save a rollback snapshot, move the 5 methods and all supporting definitions mapped to Screen 5 in `specs/086-split-authorities-status-screens/method-mapping.md` from `pages/authorities_status/page.py` to `pages/authorities_status/screen5.py`, define `AuthoritiesStatusScreen5(AuthoritiesStatusCommon)`, and add it to the bases of `AuthoritiesStatusPage` in `pages/authorities_status/page.py`.
- [X] T025 [US1] Extract the 1 long JavaScript occurrence from `pages/authorities_status/screen5.py` into `pages/authorities_status/js/screen5/` using the filenames in `specs/086-split-authorities-status-screens/method-mapping.md`, and replace each literal with a module-level constant loaded through `load_script`.
- [X] T026 [US1] Redirect only the unit-test patches affected by Screen 5 in `tests/unit/test_page_reader_errors.py` and `tests/unit/test_shared_powerbi_actions.py`, then run `python -m pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`; confirm fleet smoke tests pass at 100% and record the baseline comparison in `specs/086-split-authorities-status-screens/verification.md` before moving the next screen. If the moved screen affects other Screens 4–7 through the shared dispatcher, rerun those screens' existing sanity tests as well.

#### Screen 6

- [X] T027 [US1] Save a rollback snapshot, move the 8 methods and all supporting definitions mapped to Screen 6 in `specs/086-split-authorities-status-screens/method-mapping.md` from `pages/authorities_status/page.py` to `pages/authorities_status/screen6.py`, define `AuthoritiesStatusScreen6(AuthoritiesStatusCommon)`, and add it to the bases of `AuthoritiesStatusPage` in `pages/authorities_status/page.py`.
- [X] T028 [US1] Extract Screen 6's JavaScript from `pages/authorities_status/screen6.py` according to `specs/086-split-authorities-status-screens/method-mapping.md` into `pages/authorities_status/js/screen6/`, reuse `pages/authorities_status/js/common/clear_attribute_marks.js` for `_clear_role_card`, and load the scripts through `load_script`.
- [X] T029 [US1] Redirect only the unit-test patches affected by Screen 6 in `tests/unit/test_page_reader_errors.py` and `tests/unit/test_shared_powerbi_actions.py`, then run `python -m pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`; confirm fleet smoke tests pass at 100% and record the baseline comparison in `specs/086-split-authorities-status-screens/verification.md` before moving the next screen. If the moved screen affects other Screens 4–7 through the shared dispatcher, rerun those screens' existing sanity tests as well.

#### Screen 7

- [X] T030 [US1] Save a rollback snapshot, move the 57 methods and all supporting definitions mapped to Screen 7 in `specs/086-split-authorities-status-screens/method-mapping.md` from `pages/authorities_status/page.py` to `pages/authorities_status/screen7.py`, define `AuthoritiesStatusScreen7(AuthoritiesStatusCommon)`, and add it to the bases of `AuthoritiesStatusPage` in `pages/authorities_status/page.py`.
- [X] T031 [US1] Extract the 9 long JavaScript occurrences from `pages/authorities_status/screen7.py` into `pages/authorities_status/js/screen7/` using the filenames in `specs/086-split-authorities-status-screens/method-mapping.md`, and replace each literal with a module-level constant loaded through `load_script`.
- [X] T032 [US1] Redirect only the unit-test patches affected by Screen 7 in `tests/unit/test_page_reader_errors.py` and `tests/unit/test_shared_powerbi_actions.py`, then run `python -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`; confirm fleet smoke tests pass at 100% and record the baseline comparison in `specs/086-split-authorities-status-screens/verification.md` before moving the next screen. If the moved screen affects other Screens 4–7 through the shared dispatcher, rerun those screens' existing sanity tests as well.

- [X] T033 [US1] Remove unused imports and the direct `AuthoritiesStatusCommon` base from `pages/authorities_status/page.py`, leaving `AuthoritiesStatusPage` as the thin facade over `AuthoritiesStatusScreen1` through `AuthoritiesStatusScreen7` defined in `specs/086-split-authorities-status-screens/contracts/authorities-page.md`.

**Checkpoint**: All seven screens are separated behind the existing facade.

---

## Phase 5: User Story 2 - Existing Tests Keep Their Results (Priority: P1)

**Goal**: Confirm that the completed split preserves the existing interface, validation, and test results.

**Independent Test**: Run the existing test suites and compare every individual result with the recorded baseline.

### Verification for User Story 2

- [X] T034 [P] [US2] Compare `pages/authorities_status/page.py` and the extracted modules with `specs/086-split-authorities-status-screens/baseline.json` and `specs/086-split-authorities-status-screens/contracts/authorities-page.md`, confirming the original import path, `ReportShell` inheritance, method signatures, and single shared instance state.
- [X] T035 [P] [US2] Compare all modules in `pages/authorities_status/` with `$env:TEMP/authorities-split-baseline/page.py` and `specs/086-split-authorities-status-screens/method-mapping.md`, confirming every original definition exists once, only documented renames and JavaScript replacements changed method bodies, and no JavaScript of five or more lines remains embedded.
- [X] T036 [US2] Compare each loaded asset under `pages/authorities_status/js/` with its original decoded string in `$env:TEMP/authorities-split-baseline/page.py`, including all combinations of `present` and `point` for `_back_control_script`, and record the result in `specs/086-split-authorities-status-screens/verification.md`.
- [X] T037 [P] [US2] Review changes to `tests/unit/test_page_reader_errors.py` and `tests/unit/test_shared_powerbi_actions.py`, and confirm `tests/sanity/authorities_status_dashboard/`, `tests/ui/authorities_status_dashboard/`, and `data/reshuyot/db_sanity.yaml` are unchanged from the baseline; confirm no new tests or validation checks were added.
- [X] T038 [US2] Run `python -m pytest tests/unit tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard --junitxml="$env:TEMP/authorities-split-baseline/final.xml"`, compare individual results with `specs/086-split-authorities-status-screens/baseline.json`, and list and explain every difference in `specs/086-split-authorities-status-screens/verification.md`.
- [X] T039 [US2] Run `python -m pytest tests/ui/fleet_dashboard/` and require 100% passing results; record the outcome in `specs/086-split-authorities-status-screens/verification.md` as a completion gate.
- [X] T040 [US2] Confirm through the existing tests in `tests/unit/test_page_reader_errors.py` that failed reads in `pages/authorities_status/` still fail the test and never become an empty value or a skip; record the result in `specs/086-split-authorities-status-screens/verification.md`.

**Checkpoint**: Existing tests and interfaces preserve their baseline behavior.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Update maintainer documentation and complete the final review.

- [X] T041 [P] Update the Authorities Status description in `docs/HANDOVER.md` to identify `pages/authorities_status/page.py` as the facade and show where common behavior and each screen are maintained.
- [X] T042 [P] Update the Authorities Status entry in `docs/PROJECT_GUIDE.md` to describe `pages/authorities_status/common.py`, `pages/authorities_status/screen1.py` through `pages/authorities_status/screen7.py`, and the facade in `pages/authorities_status/page.py`.
- [X] T043 [P] Update the Authorities Status mapping in `docs/COVERAGE_CATALOG.md` to identify the facade `pages/authorities_status/page.py` and the module responsible for each screen.
- [X] T044 Review `pages/authorities_status/` for acyclic imports, public cross-module imports, duplicated logic, and undocumented cross-screen dependencies; confirm this feature changed nothing in `core/` or other dashboards, and record the result in `specs/086-split-authorities-status-screens/verification.md`.
- [X] T045 Review one representative screen-specific change for each of `pages/authorities_status/screen1.py` through `pages/authorities_status/screen7.py`, confirming each can be located within five minutes and affects only its own screen module; record the result in `specs/086-split-authorities-status-screens/verification.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup and blocks all migrations.
- **User Story 3 (Phase 3)**: Depends on the baseline. It runs before User Story 1 because the screen classes inherit from the common class.
- **User Story 1 (Phase 4)**: Depends on User Story 3. Screens move sequentially from Screen 1 to Screen 7.
- **User Story 2 (Phase 5)**: Final compatibility review depends on all screen migrations. Compatibility is also checked after every individual migration.
- **Polish (Phase 6)**: Depends on completion of all user stories.

### User Story Dependencies

```text
Setup → Baseline → US3 (common) → US1 (Screen 1 → Screen 2 → … → Screen 7 → facade) → US2 (final compatibility) → Polish
```

### Within Each Migration

- Save a rollback snapshot before moving code.
- Move the mapped definitions, extract that module's JavaScript, and redirect affected unit-test patches as one delivery step.
- Run the existing tests and record results before starting the next screen.
- Screen 6 reuses the shared cleanup script created during Screen 3.

## Parallel Opportunities

- T034, T035, and T037 are independent read-only reviews and can run in parallel.
- T041, T042, and T043 update different documentation files and can run in parallel.
- Screen migrations are sequential because they edit the same facade and unit-test files and must be verified one at a time.
- Live browser test suites should run sequentially to avoid sharing or conflicting over the authenticated browser session.

## Parallel Example: User Story 2

```text
T034: Review the facade API
T035: Review moved definitions
T037: Review existing tests and golden data
```

## Parallel Example: Documentation

```text
T041: docs/HANDOVER.md
T042: docs/PROJECT_GUIDE.md
T043: docs/COVERAGE_CATALOG.md
```

## Implementation Strategy

### MVP First

1. Complete Setup and record the baseline.
2. Extract and verify the common module (User Story 3).
3. Move and verify Screen 1 (T012–T014).
4. Stop and validate this first screen increment. The remaining screens are still available through the original facade.

### Incremental Delivery

1. Continue with Screens 2 through 7, one screen per verified step.
2. Finish the thin facade.
3. Complete final compatibility and regression checks.
4. Update documentation and complete the final review.

## Notes

- [P] tasks use different files and have no dependencies on other incomplete tasks.
- [US1], [US2], and [US3] map tasks to the user stories in `spec.md`.
- Do not add new validation checks or change existing behavior.
- Commit only when requested by the user.

# Tasks: Improve Project Navigation

**Input**: Design documents from `specs/087-improve-project-navigation/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [name-mapping.md](name-mapping.md), [quickstart.md](quickstart.md), [project layout contract](contracts/project-layout.md), [pytest plugin contract](contracts/pytest-plugins.md)

**Tests**: Existing tests and collection comparisons verify this refactoring. No new dashboard validation checks are required.

**Organization**: Tasks are grouped by user story. Phases follow the delivery sequence in `plan.md`, so the shared test configuration is split before dashboard files move and the README is finalized after all moves.

## Common Rules

- Obtain explicit user approval of `specs/087-improve-project-navigation/name-mapping.md` before any rename or move.
- Use `git mv -- <old> <new>` for every tracked move. Create destination directories first, and never use `git mv -f`.
- In the same task as each move, update all active references: dotted imports, mock targets, slash and backslash paths, pathlib segments, `README.md`, current documents under `docs/`, and container configuration. Recompute paths based on `__file__` when directory depth changes.
- Preserve class names, fixture names, test names, markers, assertions, skip conditions, and reference data. Leave historical `specs/` records and archived `result/` outputs unchanged.
- Every verification task runs the full collection and comparison from `specs/087-improve-project-navigation/quickstart.md`, requiring exit code 0, equal counts, and a one-to-one match of node IDs, markers, and fixtures. Run the affected existing tests and record results in `specs/087-improve-project-navigation/verification.md`.
- Before each implementation step, save a snapshot of the files it will change under `result/087-navigation/`. If verification fails, restore only that step and preserve unrelated work.
- Do not commit unless the user requests it. The user requested separate commits for the file moves, the 12 split tests, and the `conftest.py` split, in that order.
- Acceptance criterion: no new failures compared with the 087 baseline.

---

## Phase 1: Setup

**Purpose**: Obtain approval and prepare the baseline and collection tools.

- [x] T001 Present `specs/087-improve-project-navigation/name-mapping.md` to the user, including the three redundant-file removals and the constitution amendment, and stop until the user explicitly approves; record the date and response in its approval record. If the mapping changes, synchronize `specs/087-improve-project-navigation/name-mapping.json` and request approval again.
- [x] T002 Compare the current working tree with `specs/087-improve-project-navigation/name-mapping.md`, including any changes from `specs/086-split-authorities-status-screens/`, and check sources, destination collisions, and Git tracking status; refresh both mapping files and obtain renewed approval if entries change.
- [x] T003 Save a snapshot of the current working tree, including modified and untracked source files, to `result/087-navigation/original/`, excluding `.env`, `auth_state.json`, `venv/`, and generated results; separately save the ignored local probe `result/_probe_credit_titles.py` within that ignored snapshot, and create `specs/087-improve-project-navigation/verification.md` with the initial Git status and root `conftest.py` line count.
- [x] T004 Create the collection recorder and comparison script in `result/087-navigation/nav_collect.py` and `result/087-navigation/compare_collection.py` as described in `specs/087-improve-project-navigation/quickstart.md`.
- [x] T005 Run the unmodified full collection with `.\venv\Scripts\python.exe -m pytest --collect-only -q tests`, save its output and exit code under `result/087-navigation/`, and record the result in `specs/087-improve-project-navigation/verification.md`; planning observed 652 collected tests and one error from the nested rescue plugin registration.
- [x] T006 Record baseline offline results for `tests/unit/`, `tests/helpers/sanity_yaml/test_engine.py`, and `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py`, plus available live dashboard and fleet smoke results, in `result/087-navigation/` and `specs/087-improve-project-navigation/verification.md`; record any suite that cannot run and the reason.

---

## Phase 2: Foundational

**Purpose**: Establish a complete collection baseline and align project governance with the approved layout.

**⚠️ CRITICAL**: Complete this phase before starting the user story phases.

- [x] T007 Move the `tests.helpers.sanity_yaml.plugin` registration from `tests/sanity/rescue_capabilities_dashboard/conftest.py` to `pytest_plugins` in root `conftest.py`, removing the nested declaration.
- [x] T008 Run full collection and save the successful result as `result/087-navigation/before.json`; confirm previously collected tests remain and rescue tests are included, check collection with and without `--sanity-tag`, and record the complete baseline count in `specs/087-improve-project-navigation/verification.md`.
- [x] T009 Amend `.specify/memory/constitution.md` from 1.4.0 to 1.5.0 to use `pages/fleet/page.py`, `tests/ui/fleet/`, `tests/e2e/fleet/`, and the approved dashboard naming and plugin layout, preserving all behavioral principles; propagate the location changes to `.specify/templates/plan-template.md`, `.specify/templates/spec-template.md`, and `.specify/templates/tasks-template.md`.
- [x] T010 Verify that `.specify/memory/constitution.md` and `.specify/templates/` agree with `specs/087-improve-project-navigation/name-mapping.md`, and record the constitution check in `specs/087-improve-project-navigation/verification.md`.

**Checkpoint**: Mapping approved, complete baseline recorded, and governance aligned.

---

## Phase 3: User Story 5 - Understand and Maintain Shared Test Setup (Priority: P2)

**Goal**: Split root `conftest.py` into pytest plugins and reduce it by at least half.

**Independent Test**: Collect and run offline tests, confirm each plugin loads once, and verify browser, reporting, and diagnostic behavior.

- [ ] T011 [US5] Create `tests/plugins/__init__.py` and `tests/plugins/reporting.py`, move the reporting definitions listed in `specs/087-improve-project-navigation/contracts/pytest-plugins.md` out of `conftest.py`, and register the plugin in root `conftest.py`; preserve the ReportPortal logger name `conftest`, keep mutable run paths in reporting, expose public functions for cross-plugin use, and update the definitions remaining in root `conftest.py` to use those public functions.
- [ ] T012 [US5] Verify the reporting extraction in `tests/plugins/reporting.py` using full collection and `tests/unit/`; confirm one run directory and one `result/runs/<stamp>/manifest.json`, and confirm reporting configuration runs before ReportPortal, HTML, and JUnit setup, using `tryfirst=True` only if needed to preserve that order.
- [ ] T013 [US5] Create `tests/plugins/diagnostics.py`, move the diagnostics definitions listed in `specs/087-improve-project-navigation/contracts/pytest-plugins.md` from `conftest.py`, register it, update the remaining browser fixtures in root `conftest.py` to use its public functions, and redirect `tests/unit/test_failure_screenshot.py` to the new owner while preserving its assertions.
- [ ] T014 [US5] Verify `tests/plugins/diagnostics.py` using full collection and `tests/unit/test_failure_screenshot.py`; confirm the `pytest_runtest_makereport` wrapper and single screenshot capture are preserved, and compare results with the baseline.
- [ ] T015 [US5] Create `tests/plugins/browser.py`, move the browser, authentication, video, and `--video` definitions listed in `specs/087-improve-project-navigation/contracts/pytest-plugins.md` from `conftest.py`, and register it; leave root `conftest.py` containing only plugin registration and a short ownership description, and redirect `tests/unit/test_load_budget.py` to the browser plugin.
- [ ] T016 [US5] Verify `conftest.py` and `tests/plugins/` with full collection, `tests/unit/`, and `pytest --help`; confirm `--video` and `--sanity-tag` remain available, each plugin loads once, root `conftest.py` is at most half its baseline length, and collecting one dashboard does not cause global setup to import unrelated dashboards; record results in `specs/087-improve-project-navigation/verification.md`.

---

## Phase 4: User Story 1 - Find Everything Related to a Dashboard (Priority: P1) 🎯 MVP

**Goal**: Use one identifier per dashboard across pages, data, database access, and tests, with `page.py` as every main page.

**Independent Test**: For each dashboard, locate its main page, screens, data, database client, and tests using only its canonical identifier.

- [x] T017 [US1] Add one public dashboard-path parser to `reports/rp_bundle.py` and use it from both `reports/rp_bundle.py` and `tests/plugins/reporting.py`; recognize `tests/<ui|sanity|e2e>/<id>/...` and temporarily recognize legacy directories listed in the approved mapping, preserving behavior for files directly under a test category.
- [x] T018 [US1] Verify `reports/rp_bundle.py` and `tests/plugins/reporting.py` against old and new Windows and absolute or relative test paths, including single-dashboard and mixed runs, and run full collection and `tests/unit/test_run_report_timing.py`.
- [x] T019 [US1] Use `git mv` to move `pages/fleet_dashboard/main_dashboard_page.py` to `pages/fleet/page.py`, move `tests/ui/fleet_dashboard/` and `tests/sanity/fleet_dashboard/` to `tests/ui/fleet/` and `tests/sanity/fleet/`, rename the golden test to `tests/sanity/fleet/test_golden_validation.py`, and move all files directly under `tests/e2e/` into `tests/e2e/fleet/`; add `tests/e2e/fleet/__init__.py`, change repository-root references in moved end-to-end files from `parents[2]` to `parents[3]`, and update all callers.
- [ ] T020 [US1] Verify Fleet migration using full collection, related tests in `tests/unit/`, data-path checks for `data/fleet/`, and `pytest tests/ui/fleet/`, which must have no new failures compared with the 087 baseline.
- [x] T021 [US1] Use `git mv` to move `data/alerts/` to `data/alerts_analysis/`, `db/clients/alerts.py` to `db/clients/alerts_analysis.py`, `pages/status_picture/status_picture_page.py` to `pages/alerts_analysis/status_picture_page.py`, and Alerts Analysis and Status Picture tests into `tests/ui/alerts_analysis/` and `tests/sanity/alerts_analysis/`; keep the Alerts database test temporarily at `tests/ui/alerts_analysis/test_db_parity.py` until reclassification, remove the two empty Status Picture `__init__.py` files with `git rm` after confirming they are empty, and update callers including `tests/unit/test_db_parity_engine.py`.
- [x] T022 [US1] Verify Alerts Analysis migration using full collection and related tests in `tests/unit/`; confirm Status Picture and Population fixtures remain available and files in `data/alerts_analysis/` match the original snapshot.
- [x] T023 [US1] Confirm `pages/credit_consumption/page.py` is still only a re-export, remove it with `git rm`, then use `git mv` to move `pages/credit_consumption/credit_consumption_page.py` to `pages/credit_consumption/page.py`; move `data/credit/` to `data/credit_consumption/` and both Credit Consumption test directories to `tests/ui/credit_consumption/` and `tests/sanity/credit_consumption/`, updating callers and the local probe `result/_probe_credit_titles.py`.
- [x] T024 [US1] Verify Credit Consumption migration using full collection, related tests in `tests/unit/`, and a byte comparison of `data/credit_consumption/` with the original snapshot.
- [x] T025 [US1] Use `git mv` to move `data/reshuyot/` to `data/authorities_status/`, `tests/ui/authorities_status_dashboard/` to `tests/ui/authorities_status/`, and `tests/sanity/authorities_status_dashboard/` to `tests/sanity/authorities_status/`, and update all active references.
- [x] T026 [US1] Verify Authorities Status migration using full collection and related tests in `tests/unit/`; confirm `data/authorities_status/` is byte-for-byte unchanged.
- [x] T027 [US1] Use `git mv` to move `data/hosen/` to `data/hosen_status/`, `tests/ui/hosen_status_dashboard/` to `tests/ui/hosen_status/`, and `tests/sanity/hosen_status_dashboard/` to `tests/sanity/hosen_status/`, and update all active references.
- [x] T028 [US1] Verify Hosen Status migration using full collection and related tests in `tests/unit/`; confirm `data/hosen_status/` is byte-for-byte unchanged.
- [x] T029 [US1] Use `git mv` to move `data/marsel/` to `data/marsal/`, `tests/ui/marsal_dashboard/` to `tests/ui/marsal/`, and `tests/sanity/marsal_dashboard/` to `tests/sanity/marsal/`, and update all active references.
- [x] T030 [US1] Verify Marsal migration using full collection and related tests in `tests/unit/`; confirm `data/marsal/` is byte-for-byte unchanged.
- [x] T031 [US1] Use `git mv` to move `data/hasbara/` to `data/public_inquiries/`, `tests/ui/public_inquiries_dashboard/` to `tests/ui/public_inquiries/`, and `tests/sanity/public_inquiries_dashboard/` to `tests/sanity/public_inquiries/`, and update all active references.
- [x] T032 [US1] Verify Public Inquiries migration using full collection and related tests in `tests/unit/`; confirm `data/public_inquiries/` is byte-for-byte unchanged.
- [x] T033 [US1] Use `git mv` to move `data/rescue/` to `data/rescue_capabilities/`, `tests/ui/rescue_capabilities_dashboard/` to `tests/ui/rescue_capabilities/`, and `tests/sanity/rescue_capabilities_dashboard/` to `tests/sanity/rescue_capabilities/`, and update all active references.
- [x] T034 [US1] Verify Rescue Capabilities migration using full collection and related tests in `tests/unit/`; confirm `data/rescue_capabilities/` is byte-for-byte unchanged and check `--sanity-tag` collection.
- [x] T035 [US1] Use `git mv` to move `tests/ui/power_outages_dashboard/` to `tests/ui/power_outages/`, and update the commands in `Dockerfile` and `docker-compose.yml` and all other active references.
- [x] T036 [US1] Verify Power Outages migration using full collection and confirm the test paths in `Dockerfile` and `docker-compose.yml` exist.
- [x] T037 [US1] Use `git mv` to move `tests/ui/life_saving_guidelines_dashboard/` to `tests/ui/life_saving_guidelines/`, and update all active references.
- [x] T038 [US1] Verify Life Saving Guidelines migration using full collection and confirm `pages/life_saving_guidelines/page.py` and `tests/ui/life_saving_guidelines/` use the same identifier.
- [x] T039 [US1] Use `git mv` to move `tests/ui/mass_events_dashboard/` to `tests/ui/mass_events/`, and update all active references.
- [x] T040 [US1] Verify Mass Events migration using full collection and confirm `pages/mass_events/page.py` and `tests/ui/mass_events/` use the same identifier.
- [x] T041 [US1] Use `git mv` to move `tests/ui/maya_system_dashboard/` to `tests/ui/maya_system/`, and update all active references.
- [x] T042 [US1] Verify Maya System migration using full collection and confirm `pages/maya_system/page.py` and `tests/ui/maya_system/` use the same identifier.
- [x] T043 [US1] Use `git mv` to move `tests/ui/public_shelters_dashboard/` to `tests/ui/public_shelters/`, and update all active references.
- [x] T044 [US1] Verify Public Shelters migration using full collection and confirm `pages/public_shelters/page.py` and `tests/ui/public_shelters/` use the same identifier.
- [x] T045 [US1] Use `git mv` to move `pages/portal/portal_page.py` to `pages/portal/page.py` and `tests/sanity/test_portal_navigation.py` to `tests/ui/portal/test_portal_navigation.py`; add `tests/ui/portal/__init__.py`, update `pages/portal/__init__.py` and other callers, and adjust the portal test's repository-root path from `parents[2]` to `parents[3]`.
- [x] T046 [US1] Verify the portal migration using full collection and an import of `pages/portal/page.py`; then audit all 13 dashboards against `specs/087-improve-project-navigation/name-mapping.md` for consistent identifiers and main page names.

**Checkpoint**: All dashboards and the portal follow the approved naming convention.

---

## Phase 5: User Story 3 - Know Where to Find and Add Tests (Priority: P2)

**Goal**: Give each test folder one purpose and place every test in the corresponding folder.

**Independent Test**: Review every test under `tests/` against the folder definitions in `tests/README.md`.

- [ ] T047 [US3] Transfer the seven UI-only fleet test functions listed in `specs/087-improve-project-navigation/name-mapping.md` from `tests/e2e/fleet/test_chart_tooltips.py`, `tests/e2e/fleet/test_chart_validation.py`, `tests/e2e/fleet/test_data_invariants.py`, and `tests/e2e/fleet/test_table_validation.py` into `tests/ui/fleet/test_chart_tooltips_ui.py`, `tests/ui/fleet/test_chart_ui.py`, `tests/ui/fleet/test_data_invariants_ui.py`, and `tests/ui/fleet/test_table_ui.py`; preserve decorators and markers, and retain database-backed drilldown and database invariant tests in `tests/e2e/fleet/`.
- [ ] T048 [US3] Verify the fleet UI test transfers using full collection, compare transferred functions with the original snapshot, and run `pytest tests/ui/fleet/`, requiring no new failures compared with the 087 baseline.
- [ ] T049 [US3] Transfer `test_summary_balances`, `test_breakdowns_integrity`, `test_vehicle_category_rates`, and `test_credited_vehicles_ledger` from `tests/sanity/fleet/test_golden_validation.py` to `tests/unit/test_fleet_golden_integrity.py`, importing shared checks from `tests/sanity/fleet/contract.py` and preserving markers.
- [ ] T050 [US3] Verify `tests/unit/test_fleet_golden_integrity.py` using full collection and an offline run of that file, comparing results with the baseline.
- [x] T051 [US3] Use `git mv` to move `tests/ui/alerts_analysis/test_db_parity.py` to `tests/e2e/alerts_analysis/test_db_parity.py`; add `tests/e2e/alerts_analysis/__init__.py`, create `tests/e2e/alerts_analysis/conftest.py`, move the `alerts_db` fixture there from `tests/ui/alerts_analysis/conftest.py`, import the existing `dashboard` fixture from that UI conftest, remove unused database imports, and preserve the existing skip marker.
- [x] T052 [US3] Verify `tests/e2e/alerts_analysis/test_db_parity.py` using full collection and `tests/unit/test_db_parity_engine.py`; confirm its fixtures resolve and its original skip condition remains unchanged.
- [ ] T053 [US3] Transfer `test_export_page_opens` from `tests/sanity/credit_consumption/test_data_validation.py` to `tests/ui/credit_consumption/test_export_navigation.py`, importing `credit_consumption_dashboard` from `tests/sanity/credit_consumption/conftest.py` and preserving the test's markers and body.
- [ ] T054 [US3] Verify `tests/ui/credit_consumption/test_export_navigation.py` and `tests/sanity/credit_consumption/test_data_validation.py` using full collection and related tests in `tests/unit/`.
- [x] T055 [US3] Use `git mv` to move `tests/sanity/rescue_capabilities/test_yaml_schema.py` to `tests/unit/test_rescue_capabilities_yaml_schema.py` and change its repository-root path from `parents[3]` to `parents[2]`.
- [x] T056 [US3] Verify `tests/unit/test_rescue_capabilities_yaml_schema.py` using full collection and an offline run, and check `--sanity-tag` filtering for `tests/sanity/rescue_capabilities/`.
- [x] T057 [US3] Use `git mv` to move `tests/helpers/sanity_yaml/test_engine.py` to `tests/unit/test_sanity_yaml_engine.py`, and update all active references.
- [x] T058 [US3] Verify `tests/unit/test_sanity_yaml_engine.py` using full collection and an offline run; confirm `tests/helpers/` contains no collected tests.
- [ ] T059 [US3] Create `tests/README.md` documenting the purpose, required resources, and placement rules for `tests/unit/`, `tests/ui/`, `tests/sanity/`, `tests/e2e/`, `tests/helpers/`, and `tests/plugins/`, including mixed-test priority rules and the distinction between folder names and existing pytest markers in `pytest.ini`.
- [ ] T060 [US3] Review every test file under `tests/` against `tests/README.md`, correct any misplaced test only within the approved mapping, and record the classification review in `specs/087-improve-project-navigation/verification.md`.

---

## Phase 6: User Story 4 - Find Scripts and Diagnostic Probes (Priority: P2)

**Goal**: Store standalone maintenance scripts and diagnostic probes under `scripts/`.

**Independent Test**: Locate all standalone scripts and probes and verify their imports and resolved paths without changing the database or opening the live portal.

- [x] T061 [US4] Use `git mv` to move `db.py` to `scripts/import_excel_to_sql.py`; set its repository root to the parent of `scripts/`, add that root to `sys.path` before project imports, and update references in `README.md`, `.env.example`, and `docs/HANDOVER.md`.
- [x] T062 [US4] Verify `scripts/import_excel_to_sql.py` by importing it and checking direct-script and module execution setup with database operations mocked; confirm the default input remains `data/raw/` and do not execute a database import.
- [x] T063 [US4] Rescan the working tree for standalone scripts and probes, excluding specification tooling and archived results; if additional files are found, add them to `specs/087-improve-project-navigation/name-mapping.md` and obtain approval before moving them. Add exact ignore entries for `scripts/probes/_probe_credit_titles.py` to `.gitignore` and `.dockerignore`, then move the ignored `result/_probe_credit_titles.py` there with a filesystem move and configure its repository-root import path, keeping its output at `result/_probe_credit_titles.json`.
- [x] T064 [US4] Verify `scripts/probes/_probe_credit_titles.py` by checking its syntax, imports, and output path without launching a browser; confirm with `git check-ignore` that it remains ignored and untracked, and run full collection.
- [x] T065 [US4] Create `scripts/README.md` describing `scripts/import_excel_to_sql.py` and the local diagnostic probe, their commands, and the fact that the import utility replaces database tables.
- [x] T066 [US4] Verify the commands and file references in `scripts/README.md`, and confirm that no standalone maintenance scripts or diagnostic probes remain outside `scripts/` in the active project.

---

## Phase 7: User Story 6 - Preserve Existing Validation During Reorganization (Priority: P1)

**Goal**: Complete reporting cleanup and confirm that the reorganization preserved every test and its behavior.

**Independent Test**: Compare the final collection, reference data, and test results with the recorded baseline.

- [ ] T067 [US6] Remove transitional legacy directory recognition from the shared parser in `reports/rp_bundle.py`, retaining positional recognition of `tests/<ui|sanity|e2e>/<id>/`, and update the naming comments in `pytest.ini`.
- [ ] T068 [US6] Verify reporting through `reports/rp_bundle.py` and `tests/plugins/reporting.py` for single-dashboard, mixed, unit, and portal runs; record the expected attribution of portal tests to `portal` in `specs/087-improve-project-navigation/verification.md` and run full collection.
- [ ] T069 [US6] Run the final full collection and `result/087-navigation/compare_collection.py --final`; require the same number of tests as `result/087-navigation/before.json`, zero collection errors, and an exact one-to-one mapping, and save the result in `specs/087-improve-project-navigation/verification.md`.
- [ ] T070 [US6] Run `pytest tests/unit/` and the available live dashboard suites under conditions comparable to the baseline; save results in `result/087-navigation/` and list and explain every pass, fail, or skip change in `specs/087-improve-project-navigation/verification.md`.
- [ ] T071 [US6] Run `pytest tests/ui/fleet/` and require no new failures compared with the 087 baseline; record the result in `specs/087-improve-project-navigation/verification.md`, including any environmental blocker if the suite cannot run.
- [ ] T072 [P] [US6] Compare moved files under `data/` with `result/087-navigation/original/`, review test diffs for unchanged assertions and skip conditions, and confirm failed reads still fail tests; check `git status --short` and `git diff --cached --name-status -M` for approved moves and removals, and confirm no compatibility aliases, exposed secrets, or lost uncommitted work remain.
- [ ] T073 [P] [US6] Review changes in `core/`, `tests/plugins/`, `reports/`, and `scripts/` for dashboard-specific knowledge in shared core code, duplicated shared logic, and cross-module imports of private functions; run `tests/unit/test_core_public_imports.py` and record findings in `specs/087-improve-project-navigation/verification.md`.

---

## Phase 8: User Story 2 - Understand the Project and Its Validation Coverage (Priority: P1)

**Goal**: Make the README an accurate entry point for the entire reorganized project.

**Independent Test**: Use only `README.md` to identify each dashboard's validation sources, open its related files, and find the command to run its tests.

- [ ] T074 [US2] Audit the actual validation sources of all 13 dashboards in `tests/ui/`, `tests/sanity/`, and `tests/e2e/`, using display names from `data/portal/catalog.yaml`, and record the audit in `specs/087-improve-project-navigation/verification.md`; distinguish golden YAML values from YAML files that contain database queries, and distinguish active checks from disabled checks.
- [ ] T075 [US2] Rewrite the introduction in `README.md`, retaining Hebrew, to describe the whole multi-dashboard project, and add one table with each dashboard's display name, canonical identifier, database validation status, golden YAML validation status, and links to existing pages, data, and tests.
- [ ] T076 [US2] Update the prerequisites, setup, login, test commands, markers, report locations, project structure, and troubleshooting sections in `README.md`; link to `tests/README.md`, `scripts/README.md`, and `specs/087-improve-project-navigation/name-mapping.md`, and add instructions for adding a dashboard or test and a requirement to update the README when dashboards, validation sources, files, or commands change.
- [ ] T077 [US2] Check every local link and documented project path in `README.md`, compare all 13 dashboard rows with the validation audit, and confirm Fleet shows both sources, Alerts Analysis shows its disabled database check, and the five smoke-only dashboards show neither source.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Finish documentation consistency and record completion.

- [ ] T078 Review and update remaining current-location references in `docs/PROJECT_GUIDE.md`, `docs/HANDOVER.md`, `docs/COVERAGE_CATALOG.md`, `docs/TEST_SUITE_SUMMARY.md`, and `docs/presentation_manager.html`, preserving historical records.
- [ ] T079 Search active source, configuration, and current documentation for obsolete paths from `specs/087-improve-project-navigation/name-mapping.md`; remove only empty directories left by approved moves, and confirm no unapproved files were deleted.
- [ ] T080 Complete `specs/087-improve-project-navigation/verification.md` with the final collection counts, root `conftest.py` line count, documentation checks, and all explained test-result differences; confirm `specs/087-improve-project-navigation/name-mapping.md` still matches the completed layout.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: Starts with user approval. No implementation or renaming occurs before approval.
- **Phase 2**: Depends on Phase 1.
- **Phases 3–9**: Follow the order above, matching the delivery sequence in `plan.md`.
- Each verification task must pass before the next dependent step begins.

### User Story Dependencies

- **US5 (P2)**: Shared test setup; starts after foundational work.
- **US1 (P1)**: Dashboard naming; follows US5 in the planned sequence. If performed earlier, update reporting in whichever file currently owns it.
- **US3 (P2)**: Test classification; uses the dashboard paths created by US1.
- **US4 (P2)**: Scripts and probes; follows US1 so moved scripts use the final page and test imports.
- **US6 (P1)**: Preservation is checked throughout implementation and completed after all moves.
- **US2 (P1)**: The README is updated during each move and finalized after the other changes.

```mermaid
flowchart LR
    Setup --> Foundation
    Foundation --> US5
    US5 --> US1
    US1 --> US3
    US3 --> US4
    US4 --> US6
    US6 --> US2
    US2 --> Polish
```

### Within Each Phase

- Perform each move and its reference updates together.
- Run the immediately following verification task before continuing.
- Shared files such as `README.md` and the Git index make most migration tasks sequential.

## Parallel Opportunities

Most migration tasks update shared documentation and the Git index, so the default execution is sequential. Independent dashboards can be migrated in separate worktrees and then integrated one at a time.

## Parallel Examples

### User Story 1

After reporting supports both old and new paths, the following dashboard migrations can be prepared in separate worktrees:

- T025: Authorities Status
- T027: Hosen Status
- T029: Marsal

### User Stories 2–6

- US5 plugin extractions remain sequential because each changes root `conftest.py`.
- US3 test transfers can be prepared separately and integrated with a collection check after each integration.
- During Phase 9, T078 updates remaining documentation. T079 should finish after that documentation update so its search covers the final files.

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational phases, including explicit approval of the mapping.
2. Complete US5 and US1 in the planned order.
3. Stop and validate that every dashboard can be located through one identifier.
4. Continue with the remaining stories.

### Incremental Delivery

1. Split shared test setup into plugins, verifying each extraction.
2. Migrate one dashboard at a time.
3. Reclassify tests and move scripts.
4. Complete preservation checks and finalize documentation.

## Notes

- `[P]` marks tasks that can run in parallel on different files.
- `[US1]` through `[US6]` map tasks to the user stories in `spec.md`.
- The approval recorded for this feature must come directly from the user.

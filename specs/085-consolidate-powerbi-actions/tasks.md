# Tasks: Consolidate Generic Power BI Actions

**Input**: Design documents from `/specs/085-consolidate-powerbi-actions/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [comparison.md](comparison.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/shared-actions.md](contracts/shared-actions.md), [quickstart.md](quickstart.md)

**Tests**: Characterization and regression tests are included because the specification requires identical test results and the constitution requires verification of shared changes.

**Organization**: Tasks are grouped by user story. Follow the execution order under Dependencies, which delivers one helper per step.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks on different files when dependencies are satisfied.
- **[Story]**: User story from the specification.
- Every task includes the relevant file or directory path.

---

## Phase 1: Setup

**Purpose**: Prepare the inventory and verification records.

- [X] T001 Reconcile specs/085-consolidate-powerbi-actions/comparison.md with the current working tree, including uncommitted changes; scan pages/ and core/ for additional named and inline implementations of the five actions, and record a disposition for each inline lookup, Escape press, and input fill.
- [X] T002 [P] Create specs/085-consolidate-powerbi-actions/verification.md with a section for each delivery step in specs/085-consolidate-powerbi-actions/plan.md, including columns for test identifier, baseline result, current result, explanation, and resolution.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Record the baseline required before any migration.

**⚠️ CRITICAL**: Complete this phase before changing shared code or dashboard pages.

- [ ] T003 Run the main test suite excluding tests/sanity/rescue_capabilities_dashboard/ and save results to result/085-baseline-main.xml, following specs/085-consolidate-powerbi-actions/quickstart.md.
- [ ] T004 Run tests/sanity/rescue_capabilities_dashboard/ separately and save results to result/085-baseline-rescue.xml.
- [ ] T005 Merge both baseline runs into specs/085-consolidate-powerbi-actions/baseline.json with branch, commit, and working-tree notes; rerun any missing tests and mark the baseline complete only when every collected test has a result.

---

## Phase 3: User Story 3 - Use Only Public Shared Actions from Pages (Priority: P1)

**Goal**: Replace every page dependency on private core functions with a public interface.

**Independent Test**: Run the private-import check and the authorities and virtual grid tests.

This phase is delivery step 2 and runs immediately after the foundational phase.

- [X] T006 [US3] Add characterization tests to tests/unit/test_virtual_grid_public_api.py for scrolling modes top, down, page, x-start, and x, for waiting on two animation frames, and for ReadError propagation when scrolling or waiting fails; run them against the existing functions in core/components/virtual_grid.py.
- [X] T007 [US3] Rename _scroll to scroll_grid and _wait_for_paint to wait_for_grid_paint in core/components/virtual_grid.py, update collect_virtualized_rows, and update tests/unit/test_virtual_grid_public_api.py; complete T008 immediately afterward before running verification.
- [X] T008 [US3] Replace the private imports and all corresponding calls in pages/authorities_status/page.py with scroll_grid and wait_for_grid_paint from core/components/virtual_grid.py.
- [X] T009 [US3] Create tests/unit/test_core_public_imports.py to scan pages/ with ast for private core functions accessed directly, through aliases, re-exports, module attributes, getattr, import_module, or __import__; allow inherited extension points and include self-tests for each prohibited access form.
- [X] T010 [US3] Verify delivery step 2 by running tests/unit/test_virtual_grid_public_api.py, tests/unit/test_core_public_imports.py, tests/unit/, tests/sanity/authorities_status_dashboard/, tests/ui/authorities_status_dashboard/, and tests/ui/fleet_dashboard/; record results in specs/085-consolidate-powerbi-actions/verification.md and mark P01 verified in specs/085-consolidate-powerbi-actions/comparison.md.

---

## Phase 4: User Story 1 - Maintain Each Common Dashboard Action in One Place (Priority: P1) 🎯 MVP

**Goal**: Give each of the five actions one shared implementation and migrate all callers, one helper per delivery step.

**Independent Test**: Migrate one action across all callers, confirm that one implementation remains, and compare affected tests with the baseline.

Execute the independent User Story 3 phase before this phase, as specified by delivery step 2 in the plan.

- [X] T011 [US1] Add characterization tests for overlay variations O01–O10 from specs/085-consolidate-powerbi-actions/comparison.md to tests/unit/test_shared_powerbi_actions.py, and run them against the existing implementation before changing overlay dismissal.
- [X] T012 [US1] Implement OverlayOptions, ReportShell.dismiss_overlay_for, and ReportShell.dismiss_overlay in core/portal/page.py according to specs/085-consolidate-powerbi-actions/contracts/shared-actions.md.
- [X] T013 [US1] Migrate overlay dismissal in pages/alerts_analysis/population_page.py, pages/status_picture/status_picture_page.py, and pages/credit_consumption/credit_consumption_page.py to ReportShell.dismiss_overlay, preserving backdrop-only behavior and credit consumption's separate Escape and backdrop error handling.
- [X] T014 [US1] Migrate context-menu dismissal in pages/authorities_status/page.py and pages/public_inquiries/page.py, and generic inline Escape presses in pages/authorities_status/page.py, pages/hosen_status/page.py, pages/marsal/page.py, pages/portal/portal_page.py, and pages/rescue_capabilities/page.py, to ReportShell.dismiss_overlay.
- [X] T015 [US1] Migrate core/components/visual_table.py and core/components/slicer.py to ReportShell.dismiss_overlay_for through a call-time import, and migrate only the Escape presses of pages/fleet_dashboard/main_dashboard_page.py dismiss_tooltip while retaining fleet-specific tooltip behavior.
- [X] T016 [US1] Update tests/unit/test_page_reader_errors.py and any other tests that replace or call removed overlay methods, preserving their assertions; remove duplicate overlay implementations from pages/ and core/.
- [X] T017 [US1] Verify delivery step 3 by running tests/unit/, tests/ui/fleet_dashboard/, and affected suites under tests/sanity/, tests/ui/, and tests/e2e/; record the baseline comparison in specs/085-consolidate-powerbi-actions/verification.md and update O01–O11 in specs/085-consolidate-powerbi-actions/comparison.md before starting input filling.
- [X] T018 [US1] Add characterization tests for input variations I01–I10 from specs/085-consolidate-powerbi-actions/comparison.md to tests/unit/test_shared_powerbi_actions.py, and run them against the existing implementation before changing input filling.
- [X] T019 [US1] Create core/components/input.py with InputOptions, find_input, and fill_input according to specs/085-consolidate-powerbi-actions/contracts/shared-actions.md, supporting direct fill, keyboard replacement, sequential typing, and the existing commit and recovery rules.
- [X] T020 [US1] Migrate input lookup and filling in pages/alerts_analysis/population_page.py, pages/status_picture/status_picture_page.py, and pages/credit_consumption/credit_consumption_page.py to core/components/input.py, preserving credit consumption's hidden-field return and 40 ms sequential typing.
- [X] T021 [US1] Migrate pages/public_inquiries/page.py to core/components/input.py with Tab submission and field re-resolution, and migrate pages/hosen_status/page.py with its two-attempt recovery and value verification.
- [X] T022 [US1] Migrate keyboard-based input in pages/marsal/page.py and pages/authorities_status/page.py, inline filter inputs in pages/authorities_status/page.py, pages/hosen_status/page.py, and pages/rescue_capabilities/page.py, and search input in core/components/slicer.py to core/components/input.py; remove duplicate input implementations.
- [X] T023 [US1] Verify delivery step 4 by running tests/unit/, tests/ui/fleet_dashboard/, and affected suites under tests/sanity/ and tests/ui/; record the baseline comparison in specs/085-consolidate-powerbi-actions/verification.md and update I01–I11 in specs/085-consolidate-powerbi-actions/comparison.md before starting visual containers.
- [X] T024 [US1] Add characterization tests for visual container variations V01–V15 from specs/085-consolidate-powerbi-actions/comparison.md to tests/unit/test_shared_powerbi_actions.py, and run them against the existing implementation before changing visual lookup.
- [X] T025 [US1] Implement VisualContainerOptions and find_visual_container in core/components/visual.py according to specs/085-consolidate-powerbi-actions/contracts/shared-actions.md, preserving selection order, limits, retries, tie behavior, and missing-result behavior.
- [X] T026 [US1] Migrate visual container lookup in pages/alerts_analysis/population_page.py, pages/credit_consumption/credit_consumption_page.py, pages/marsal/page.py, and pages/status_picture/status_picture_page.py to core/components/visual.py, supplying dashboard-specific anchors and titles from each page.
- [X] T027 [US1] Migrate generic visual lookup in pages/public_inquiries/page.py, pages/fleet_dashboard/main_dashboard_page.py, pages/hosen_status/page.py, and pages/authorities_status/page.py to core/components/visual.py, retaining dashboard-specific chart and diagnostic behavior on those pages.
- [X] T028 [US1] Migrate Chart._container in core/components/chart.py and the generic inline lookups classified as V15 in specs/085-consolidate-powerbi-actions/comparison.md to find_visual_container; remove duplicate visual lookup implementations from pages/ and core/.
- [X] T029 [US1] Verify delivery step 5 by running tests/unit/, tests/ui/fleet_dashboard/, and affected suites under tests/sanity/, tests/ui/, and tests/e2e/; record the baseline comparison in specs/085-consolidate-powerbi-actions/verification.md and update V01–V15 in specs/085-consolidate-powerbi-actions/comparison.md before starting KPI reading.
- [X] T030 [US1] Add characterization tests for KPI variations K01–K10 from specs/085-consolidate-powerbi-actions/comparison.md to tests/unit/test_shared_powerbi_actions.py, including zero values and required read failures, and run them against the existing implementation before changing KPI reading.
- [X] T031 [US1] Extend core/components/kpi.py with KPIReadOptions, KPI.read, and read_kpi_locator according to specs/085-consolidate-powerbi-actions/contracts/shared-actions.md, keeping existing KPI method contracts unchanged.
- [X] T032 [US1] Migrate BasePage._read_kpi_value in core/base_page.py to the public KPI reader through a call-time import, preserving strict integer conversion, fleet logging in pages/fleet_dashboard/main_dashboard_page.py, and KPI update waiting.
- [X] T033 [US1] Migrate generic KPI reading in pages/credit_consumption/credit_consumption_page.py and pages/public_inquiries/page.py to core/components/kpi.py, retaining dashboard-specific metric dictionaries on those pages.
- [X] T034 [US1] Migrate generic KPI reading in pages/hosen_status/page.py, pages/marsal/page.py, pages/authorities_status/page.py, pages/status_picture/status_picture_page.py, and pages/rescue_capabilities/page.py to core/components/kpi.py; confirm existing shared KPI calls in pages/alerts_analysis/population_page.py and remove duplicate KPI implementations.
- [X] T035 [US1] Verify delivery step 6 by running tests/unit/, tests/ui/fleet_dashboard/, and affected suites under tests/sanity/, tests/ui/, and tests/e2e/; confirm required read failures still fail tests, record the baseline comparison in specs/085-consolidate-powerbi-actions/verification.md, and update K01–K10 in specs/085-consolidate-powerbi-actions/comparison.md.
- [X] T036 [US1] Add offline tests to tests/unit/test_shared_powerbi_actions.py for secondary authentication on the four gated dashboards and for the default no-op on other dashboards, including authentication failure, and run them against the existing implementation.
- [X] T037 [US1] Add the default secondary_auth_handler class attribute to ReportShell in core/portal/page.py and dispatch it from _bypass_secondary_auth, keeping the authentication flow in pages/secondary_auth.py and preserving the navigation call order.
- [X] T038 [US1] Replace the repeated _bypass_secondary_auth overrides in pages/mass_events/page.py, pages/life_saving_guidelines/page.py, pages/maya_system/page.py, and pages/public_shelters/page.py with secondary_auth_handler = staticmethod(bypass_secondary_auth).
- [X] T039 [US1] Verify delivery step 7 by running tests/unit/, tests/ui/mass_events_dashboard/, tests/ui/life_saving_guidelines_dashboard/, tests/ui/maya_system_dashboard/, tests/ui/public_shelters_dashboard/, tests/ui/power_outages_dashboard/, existing portal tests under tests/, and tests/ui/fleet_dashboard/; record results in specs/085-consolidate-powerbi-actions/verification.md and update A01–A05 in specs/085-consolidate-powerbi-actions/comparison.md.

---

## Phase 5: User Story 2 - Preserve Each Dashboard's Existing Behavior (Priority: P1)

**Goal**: Confirm that the completed consolidation preserves validation behavior and test results.

**Independent Test**: Compare the full final test run and representative behavior cases with the recorded baseline.

Each migration step in User Story 1 already includes its own verification. This phase performs the final cross-dashboard verification.

- [X] T040 [US2] Run all characterization tests in tests/unit/test_shared_powerbi_actions.py and confirm that every variation in specs/085-consolidate-powerbi-actions/comparison.md has coverage for its returned values, interaction sequence, and errors.
- [X] T041 [US2] Run tests/unit/test_page_reader_errors.py and tests/unit/test_shared_powerbi_actions.py to confirm that required read failures fail tests and that documented optional elements retain their behavior.
- [X] T042 [US2] Run the full main suite and the separate tests/sanity/rescue_capabilities_dashboard/ suite as described in specs/085-consolidate-powerbi-actions/quickstart.md, saving result/085-final-main.xml and result/085-final-rescue.xml.
- [X] T043 [US2] Compare final results with specs/085-consolidate-powerbi-actions/baseline.json test by test in specs/085-consolidate-powerbi-actions/verification.md; list and explain every difference, fix regressions, and rerun until all existing tests match, reporting newly added tests separately.
- [X] T044 [US2] Review the changes to tests/ and confirm in specs/085-consolidate-powerbi-actions/verification.md that existing assertions, expected data, and validation coverage are unchanged and that HTML reports, CSV logs, screenshots, and traces are still produced.

---

## Phase 6: User Story 4 - Deliver the Consolidation in Small Verified Steps (Priority: P2)

**Goal**: Confirm that every delivery step was independently verified and left the project working.

**Independent Test**: Review the verification record for each delivery step and confirm that no step began before its predecessor passed.

- [ ] T045 [US4] Review specs/085-consolidate-powerbi-actions/verification.md and confirm that each of the six helper delivery steps has its own passing verification, with fleet smoke tests at 100%, before the following dependent step started.
- [X] T046 [US4] Audit specs/085-consolidate-powerbi-actions/comparison.md and mark every entry verified or retained with a reason; confirm that each of the five actions has exactly one implementation across pages/ and core/ and that any retained wrapper only delegates.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final checks and documentation.

- [X] T047 Review changes under core/ and pages/ for dashboard-specific knowledge in core/, circular imports, duplicate shared logic, and cross-module private imports; run tests/unit/test_core_public_imports.py and record the review in specs/085-consolidate-powerbi-actions/verification.md.
- [X] T048 Run the mandatory fleet smoke suite with pytest tests/ui/fleet_dashboard/ and save result/085-final-fleet-smoke.xml; completion requires 100% of these tests to pass.
- [X] T049 [P] Document the shared page-level and widget actions and the public virtual grid API in docs/PROJECT_GUIDE.md.
- [X] T050 Run git diff --check and review git status --short for core/, pages/, and tests/ to confirm that only intended changes remain and that pre-existing unrelated working-tree changes are preserved.

---

## Dependencies & Execution Order

### Phase Dependencies

1. Setup: T001–T002.
2. Foundational: T003–T005, after Setup.
3. User Story 3: T006–T010, immediately after Foundational. This is the independent public virtual grid change.
4. User Story 1: T011–T039, after User Story 3. Deliver overlay dismissal, input filling, visual containers, KPI reading, and secondary authentication in that order.
5. User Story 2: T040–T044, after User Story 1.
6. User Story 4: T045–T046, after User Story 2.
7. Polish: after all user stories.

### User Story Dependencies

- **User Story 3 (P1)**: Depends only on the baseline.
- **User Story 1 (P1)**: Can technically start after the baseline; the planned order completes User Story 3 first.
- **User Story 2 (P1)**: Final verification depends on completed migrations. Per-step preservation checks occur during User Stories 1 and 3.
- **User Story 4 (P2)**: Final audit depends on all delivery steps.

### Within Each Delivery Step

- Capture characterization results before changing the helper.
- Implement the shared helper, migrate all of its callers, and remove duplicates in the same step.
- Run the step's verification and resolve differences before starting the next dependent step.
- Run live browser test suites sequentially.

```text
Setup → Baseline → Virtual grid (US3) → Overlay → Input → Visual containers → KPI → Secondary authentication (US1)
      → Final regression (US2) → Delivery audit (US4) → Polish
```

## Parallel Opportunities

- T002 can run in parallel with T001 because they create different documentation files.
- The documentation update in `docs/PROJECT_GUIDE.md` can run in parallel with the final fleet smoke suite after migrations are complete.
- Migration tasks are sequential because several dashboards and shared modules are touched by the same helper, and each helper must be verified before the next one begins.

## Parallel Example: Setup

```text
Task: "T001 Reconcile specs/085-consolidate-powerbi-actions/comparison.md"
Task: "T002 Create specs/085-consolidate-powerbi-actions/verification.md"
```

## Parallel Example: User Story 3

```text
# After T006–T008, the private-import check can be written while reviewing the grid changes.
# T009 creates tests/unit/test_core_public_imports.py and does not modify the grid implementation.
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and the baseline.
2. Complete User Story 3 as a small independent change.
3. Complete the overlay dismissal step of User Story 1 and verify it. This is the first usable consolidation increment.
4. Continue with the remaining User Story 1 helpers, one per step.

### Incremental Delivery

- Each helper step leaves both migrated and unmigrated actions working.
- If a step changes test results, fix or revert only that step and preserve unrelated working-tree changes.
- The feature is complete only when all five actions are consolidated, no page imports private core functions, and all existing test results match the baseline.

## Notes

- Keep dashboard-specific labels, titles, and business rules in `pages/`.
- Keep the secondary authentication flow in `pages/secondary_auth.py`.
- Do not weaken tests or change expected data to preserve test results.

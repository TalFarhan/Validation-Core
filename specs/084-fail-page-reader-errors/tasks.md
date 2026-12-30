# Tasks: Explicit Failures in Page Object Readers

**Input**: Design documents from `/specs/084-fail-page-reader-errors/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [inventory.md](inventory.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/reader-errors.md](contracts/reader-errors.md), [quickstart.md](quickstart.md)

**Tests**: Offline and regression tests are included because the specification and plan require verification of failed reads, successful reads, optional UI, and caller behavior. Write each increment's tests before changing its readers and confirm that the tests for previously hidden failures fail against the original behavior.

**Organization**: Tasks are labeled by user story. US2 changes for optional UI and cleanup are interleaved with the corresponding US1 increments so that each dashboard is completed before the next one begins. Delivery order starts with `authorities_status`, then `hosen_status`, then `fleet_dashboard`.

## Implementation Rules

- Follow [contracts/reader-errors.md](contracts/reader-errors.md). Import `Error as PlaywrightError` and `TimeoutError as PlaywrightTimeoutError` from `playwright.sync_api`. Use `BasePage.retry_with_backoff` for transient, repeatable reads. Parsing errors and nonrepeatable failed interactions raise contextual `AssertionError` chained to the original error.
- Failure messages identify the page object, reader, step, target, and original cause, without credentials or tokens. Preserve successful values, including zero, false, and genuinely empty results. Never return a partial collection after a failed item.
- Use one retry boundary per read, reset accumulated collections on each attempt, and propagate inner `LoadTimeoutError` without retrying it again. Preserve `return`, `continue`, and `break` behavior when moving code into local callbacks.
- In each increment, also inspect narrower exception handlers and callers in the same scope. Update callers that turn a failed read into fallback data, an omitted assertion, or a skip. Retain an alternative reading strategy only if documented and it returns the same complete value.
- Optional UI: tolerate only absence confirmed by a successful presence check, and document the optional element and reason beside the reader. A present but unreadable element, a spinner that remains visible, or a closed browser fails.
- Cleanup: catch only expected errors and document the cleanup. Preserve the primary error and attach cleanup details with `add_note()`. If required restoration fails after a successful read, raise a contextual failure.
- Before each increment, reconcile its inventory IDs with current source line numbers. After verification, record the outcome of each ID in `specs/084-fail-page-reader-errors/verification.md`.
- Keep existing files and page-object structure. Do not add dashboard-specific knowledge to `core/`, duplicate shared logic, or import `_private` functions across modules. Preserve assertions, expected values, and reference data.
- Run commands with `.\venv\Scripts\python.exe -m pytest`. Save each run with `--junitxml=result/084-<step>.xml`.
- For every verification task, compare per-test results with `specs/084-fail-page-reader-errors/baseline.json` and record all pass/fail/skip/error changes in `specs/084-fail-page-reader-errors/verification.md`. Add newly failing tests, including skipped-to-failed tests, to `specs/084-fail-page-reader-errors/findings.md` with test ID, step, previous and current results, reader, target, original error, classification, evidence, and status. Leave exposed failures failing. Fix migration regressions before continuing. A failed fleet smoke gate must be recorded and prevents final completion.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the starting inventory and preserve existing work.

- [X] T001 Review `specs/084-fail-page-reader-errors/spec.md`, `specs/084-fail-page-reader-errors/plan.md`, and `specs/084-fail-page-reader-errors/contracts/reader-errors.md`, and record the current branch and pre-existing working-tree changes in `specs/084-fail-page-reader-errors/verification.md` without modifying unrelated files.
- [X] T002 Parse `pages/` and `core/` with Python's `ast` module and reconcile every `except Exception` handler against the 833 entries in `specs/084-fail-page-reader-errors/inventory.md`; also reconcile B001–B009 in `browser_session.py`, classifying any new entry as feeds an assertion, optional UI, or cleanup.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Record the baseline before changing reader behavior.

**⚠️ CRITICAL**: Complete this phase before starting user story implementation.

- [ ] T003 Run `.\venv\Scripts\python.exe -m pytest tests --junitxml=result/084-baseline.xml` and save every test's node ID and passed, failed, error, or skipped result, together with the printed manifest path, to `specs/084-fail-page-reader-errors/baseline.json`; mark an interrupted run incomplete and rerun missing suites.
- [X] T004 Create `specs/084-fail-page-reader-errors/findings.md` with the finding fields defined in `specs/084-fail-page-reader-errors/data-model.md`, and add the baseline summary and inventory reconciliation result to `specs/084-fail-page-reader-errors/verification.md`.

**Checkpoint**: Baseline recorded; implementation can begin with authorities status.

---

## Phase 3: User Story 1 - Failed reads fail validation tests (Priority: P1) 🎯 MVP

**Goal**: Every failed read that feeds an assertion fails the validation test with context.

**Independent Test**: Simulate browser and parsing failures in readers and confirm that dependent tests fail with context, while successful reads return their original values.

The US2 tasks included in these increments preserve and document optional UI and cleanup before each increment is verified.

### Delivery Step 2: Authorities status filters and Screen 1

- [X] T005 [US1] Add offline tests in `tests/unit/test_page_reader_errors.py` for `BasePage.retry_with_backoff`: opt-in `retry_on`, successful false and empty results, immediate failure for nonretryable errors and closed pages, recovery-error diagnostics, and unchanged behavior for existing callers.
- [X] T006 [US1] Extend `BasePage.retry_with_backoff` in `core/base_page.py` with optional keyword-only `retry_on=None`, keeping existing callers compatible; stop immediately for nonretryable errors or a closed page, preserve the original cause in `LoadTimeoutError`, and retain recovery-callback errors as diagnostic context.
- [X] T007 [US1] Update `collect_virtualized_rows` in `core/components/virtual_grid.py` so errors from `read_visible` propagate with context instead of discarding the viewport; also address its scrolling and paint-wait handlers that can truncate collection, and add offline tests in `tests/unit/test_page_reader_errors.py`.
- [X] T008 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Authorities status filters and Screen 1 (`pages/authorities_status/page.py`, E002–E009, E011, E013–E030, E033–E069, E071–E092): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include `_current_filter_labels` and `section_anchor_visible`, and verify that an unreadable section is not omitted by the Screen 1 test.
- [X] T009 [US1] Migrate assertion-feeding handlers E002–E009, E011, E013–E030, E033–E069, E071–E092 in `pages/authorities_status/page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Update `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` so only a successfully observed absent section can retain its existing behavior.
- [X] T010 [US2] Update and document optional UI E001; cleanup E010, E012, E031–E032, E070 in `pages/authorities_status/page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`. For E001, allow an absent spinner but fail if a visible spinner does not disappear.
- [X] T011 [US1] Verify delivery step 2: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/ui/authorities_status_dashboard/`, and `tests/ui/fleet_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E001–E092, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 3: Authorities status Screen 2

- [X] T012 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Authorities status Screen 2 (`pages/authorities_status/page.py`, E095–E096, E099–E123, E125–E134, E136–E143, E145–E152, E154–E163, E165–E169, E171–E184, E197–E201, E203–E208, E211–E220, E222–E235): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include partial table reads and failures from `VisualTable.read_rows`.
- [X] T013 [US1] Migrate assertion-feeding handlers E095–E096, E099–E123, E125–E134, E136–E143, E145–E152, E154–E163, E165–E169, E171–E184, E197–E201, E203–E208, E211–E220, E222–E235 in `pages/authorities_status/page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Check `_read_marked_table`, `extract_visual_as_table`, and `_read_final_grade_trend`, including callers catching `AssertionError`; update `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` to propagate visibility-read failures.
- [X] T014 [US2] Update and document optional UI E093–E094; cleanup E097–E098, E124, E135, E144, E153, E164, E170, E185–E196, E202, E209–E210, E221 in `pages/authorities_status/page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T015 [US1] Verify delivery step 3: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, `tests/ui/fleet_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E093–E235, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 4: Authorities status Screen 3 and block filters

- [X] T016 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Authorities status Screen 3 and block filters (`pages/authorities_status/page.py`, E236–E238, E240–E251, E253–E259, E262–E263, E265–E270, E272–E273, E275–E278, E280–E298): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include unreadable cells and selected-filter values.
- [X] T017 [US1] Migrate assertion-feeding handlers E236–E238, E240–E251, E253–E259, E262–E263, E265–E270, E272–E273, E275–E278, E280–E298 in `pages/authorities_status/page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Update `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`, `tests/sanity/authorities_status_dashboard/yaml_screen.py` where they omit sections or suppress read failures.
- [X] T018 [US2] Update and document optional UI E271; cleanup E239, E252, E260–E261, E264, E274, E279 in `pages/authorities_status/page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T019 [US1] Verify delivery step 4: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py`, and `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`; confirm failed reads fail tests and successful reads are unchanged, reconcile E236–E298, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 5: Authorities status remaining screens

- [X] T020 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Authorities status remaining screens (`pages/authorities_status/page.py`, E299–E302, E304–E307, E309–E378, E380–E381, E386–E396): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include typed visuals, name lists, and grid rows.
- [X] T021 [US1] Migrate assertion-feeding handlers E299–E302, E304–E307, E309–E378, E380–E381, E386–E396 in `pages/authorities_status/page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Check callers in `tests/sanity/authorities_status_dashboard/` for screens 4–7.
- [X] T022 [US2] Update and document cleanup E303, E308, E379, E382–E385, E397–E399 in `pages/authorities_status/page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T023 [US1] Verify delivery step 5: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/authorities_status_dashboard/`, `tests/ui/authorities_status_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E299–E399, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 6: Hosen status initial screens and filters

- [X] T024 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Hosen status initial screens and filters (`pages/hosen_status/page.py`, E400, E402–E425, E427–E450): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include date, filter, card, and section-visibility reads.
- [X] T025 [US1] Migrate assertion-feeding handlers E400, E402–E425, E427–E450 in `pages/hosen_status/page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Update callers in `tests/sanity/hosen_status_dashboard/` so failed visibility reads cannot omit sections or skip the test.
- [X] T026 [US2] Update and document optional UI E401; cleanup E426 in `pages/hosen_status/page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T027 [US1] Verify delivery step 6: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/hosen_status_dashboard/test_screen1_sanity.py`, `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py`; confirm failed reads fail tests and successful reads are unchanged, reconcile E400–E450, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 7: Hosen status charts and export tables

- [X] T028 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Hosen status charts and export tables (`pages/hosen_status/page.py`, E451–E452, E454–E482, E484–E498, E500–E504): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include `_sandbox_text` with the main frame and a nested frame.
- [X] T029 [US1] Migrate assertion-feeding handlers E451–E452, E454–E482, E484–E498, E500–E504 in `pages/hosen_status/page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. In `_sandbox_text`, skip `self.page.main_frame` before calling `frame_element()`; fail if a nested frame cannot be read.
- [X] T030 [US2] Update and document cleanup E453, E483, E499 in `pages/hosen_status/page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T031 [US1] Verify delivery step 7: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/hosen_status_dashboard/`, `tests/ui/hosen_status_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E451–E504, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 8: Fleet charts and tooltips

- [X] T032 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Fleet charts and tooltips (`pages/fleet_dashboard/main_dashboard_page.py`, E506–E529, E531–E541): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include chart labels and tooltip visibility, ensuring an error cannot make `assert_tooltip_hidden` pass.
- [X] T033 [US1] Migrate assertion-feeding handlers E506–E529, E531–E541 in `pages/fleet_dashboard/main_dashboard_page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Update `tests/ui/fleet_dashboard/dashboard_validation.py` so tooltip and title-read errors are not ignored or converted into skips.
- [X] T034 [US2] Update and document cleanup E505, E530 in `pages/fleet_dashboard/main_dashboard_page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T035 [US1] Verify delivery step 8: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/fleet_dashboard/`, `tests/e2e/test_chart_tooltips.py`, and `tests/ui/fleet_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E505–E541, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 9: Fleet hierarchy and drilldown

- [X] T036 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Fleet hierarchy and drilldown (`pages/fleet_dashboard/main_dashboard_page.py`, E547–E577, E579–E584, E587–E593): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include drilldown failures and `LoadTimeoutError`, which subclasses `AssertionError`.
- [X] T037 [US1] Migrate assertion-feeding handlers E547–E577, E579–E584, E587–E593 in `pages/fleet_dashboard/main_dashboard_page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Update `tests/e2e/test_chart_drilldown.py` so failed reads or failed expansion attempts do not become skips; preserve skips only for a successfully confirmed, documented absence.
- [X] T038 [US2] Update and document cleanup E542–E546, E578, E585–E586 in `pages/fleet_dashboard/main_dashboard_page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T039 [US1] Verify delivery step 9: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/fleet_dashboard/`, `tests/ui/fleet_dashboard/`, and `tests/e2e/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E542–E593, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 10: Credit consumption overlay

- [X] T040 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Credit consumption in `pages/credit_consumption/credit_consumption_page.py`, checking that narrower handlers and callers propagate failed reads and that successful reads remain unchanged.
- [X] T041 [US1] Inspect `pages/credit_consumption/credit_consumption_page.py` and its callers in `tests/sanity/credit_consumption_dashboard/`, `tests/ui/credit_consumption_dashboard/` for narrower handlers that suppress read failures, and correct any such handlers; E594–E604 themselves are optional UI or cleanup and are handled by the following US2 task.
- [X] T042 [US2] Update and document optional UI E595–E596; cleanup E594, E597–E604 in `pages/credit_consumption/credit_consumption_page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`. Verify that an absent information overlay is a no-op and that a present overlay which cannot be dismissed fails.
- [X] T043 [US1] Verify delivery step 10: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/credit_consumption_dashboard/`, `tests/ui/credit_consumption_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E594–E604, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 11: Marsal readers

- [X] T044 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Marsal readers (`pages/marsal/page.py`, E606–E675): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include chart, date, filter, and logo reads.
- [X] T045 [US1] Migrate assertion-feeding handlers E606–E675 in `pages/marsal/page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Preserve the original cause for E638, E649, and E650; update `_read_date_values`, `_read_filter_values`, and chart fallbacks that currently return empty data.
- [X] T046 [US2] Update and document optional UI E605 in `pages/marsal/page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T047 [US1] Verify delivery step 11: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/marsal_dashboard/`, `tests/ui/marsal_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E605–E675, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 12: Portal page

- [X] T048 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Portal page (`pages/portal/portal_page.py`, E676–E692, E699–E700, E702–E712): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include environment-filter options and dashboard loading.
- [X] T049 [US1] Migrate assertion-feeding handlers E676–E692, E699–E700, E702–E712 in `pages/portal/portal_page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Check `tests/sanity/test_portal_navigation.py` and ensure a dashboard that did not load is not reported as loaded; do not blindly repeat login or navigation actions.
- [X] T050 [US2] Update and document cleanup E693–E698, E701 in `pages/portal/portal_page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T051 [US1] Verify delivery step 12: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/test_portal_navigation.py`, `tests/ui/fleet_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E676–E712, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 13: Public inquiries readers

- [X] T052 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Public inquiries readers (`pages/public_inquiries/page.py`, E713, E715–E716): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include `_read_grid` receiving a failure from `_read_via_show_as_table`.
- [X] T053 [US1] Migrate assertion-feeding handlers E713, E715–E716 in `pages/public_inquiries/page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Remove the conversion of `_read_via_show_as_table` assertion failures into an empty list in `_read_grid`.
- [X] T054 [US2] Update and document cleanup E714 in `pages/public_inquiries/page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T055 [US1] Verify delivery step 13: run `tests/unit/test_page_reader_errors.py`, `tests/unit/test_public_inquiries_chart_host.py`, `tests/unit/test_public_inquiries_grid_binding.py`, `tests/unit/test_public_inquiries_grid_wait.py`, `tests/sanity/public_inquiries_dashboard/`, and `tests/ui/public_inquiries_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E713–E716, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 14: Rescue capabilities readers

- [X] T056 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Rescue capabilities readers (`pages/rescue_capabilities/page.py`, E718–E730, E732–E745): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include filter and graph reads.
- [X] T057 [US1] Migrate assertion-feeding handlers E718–E730, E732–E745 in `pages/rescue_capabilities/page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Preserve original causes in E718, E720, and E721, and ensure `_read_graph` does not substitute an expected label when the actual label could not be read.
- [X] T058 [US2] Update and document optional UI E717, E731 in `pages/rescue_capabilities/page.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`.
- [X] T059 [US1] Verify delivery step 14: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/rescue_capabilities_dashboard/`, `tests/ui/rescue_capabilities_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E717–E745, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 15: Secondary authentication

- [X] T060 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Secondary authentication (`pages/secondary_auth.py`, E750–E752, E754–E757): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include secondary-auth dialogs that are present but unreadable.
- [X] T061 [US1] Migrate assertion-feeding handlers E750–E752, E754–E757 in `pages/secondary_auth.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Add an optional keyword-only `retry_page` to affected helpers and pass the owning page from callers; use a lazy `BasePage` for existing callers. Do not repeat authentication submissions or include secrets in errors.
- [X] T062 [US2] Update and document optional UI E746–E749; cleanup E753 in `pages/secondary_auth.py`, and add offline checks for these behaviors to `tests/unit/test_page_reader_errors.py`. Tolerate only confirmed absence of secondary-auth screens or confirmed detached frames and closed tabs.
- [X] T063 [US1] Verify delivery step 15: run `tests/unit/test_page_reader_errors.py`, `tests/ui/life_saving_guidelines_dashboard/`, `tests/ui/mass_events_dashboard/`, `tests/ui/maya_system_dashboard/`, and `tests/ui/public_shelters_dashboard/`; confirm failed reads fail tests and successful reads are unchanged, reconcile E746–E757, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 16: Status picture readers

- [X] T064 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for Status picture readers (`pages/status_picture/status_picture_page.py`, E758–E786): successful reads, transient Playwright failure followed by success, exhausted retries, and propagation through callers. Include category alerts, rankings, and gauge values.
- [X] T065 [US1] Migrate assertion-feeding handlers E758–E786 in `pages/status_picture/status_picture_page.py` according to `specs/084-fail-page-reader-errors/inventory.md` and the implementation rules, and update callers that suppress these failures. Update `tests/sanity/status_picture_dashboard/test_status_picture_validation.py` so failed card, category, or ranking reads fail instead of skipping.
- [X] T066 [US1] Verify delivery step 16: run `tests/unit/test_page_reader_errors.py`, `tests/sanity/status_picture_dashboard/test_status_picture_validation.py`; confirm failed reads fail tests and successful reads are unchanged, reconcile E758–E786, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 17: Shared components

- [X] T067 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for shared chart, slicer, visual, and visual-table readers, covering both an explicitly passed `retry_page` and existing constructors without it.
- [X] T068 [US1] Add optional keyword-only `retry_page` to `Chart` in `core/components/chart.py`, `Slicer` in `core/components/slicer.py`, `VisualTable` in `core/components/visual_table.py`, and affected helpers in `core/components/visual.py`; forward the owner to nested helpers and lazily use `BasePage` with the existing timeout when no owner is supplied.
- [X] T069 [US1] Migrate assertion-feeding handlers E789–E794 in `core/components/chart.py` and E795–E796 in `core/components/slicer.py` to specific Playwright exceptions and `BasePage.retry_with_backoff`, keeping both components dashboard-agnostic.
- [X] T070 [US1] Migrate E797–E801 in `core/components/visual.py` so failed mark counts and title reads fail with context, while a successfully detected absent text node still returns empty text.
- [X] T071 [US1] Migrate E802–E803 and E805–E808 in `core/components/visual_table.py`, preserving existing contextual failures, and inspect narrower handlers in `core/components/visual_table.py` and `core/components/virtual_grid.py` for suppressed read errors.
- [X] T072 [US1] Pass the owning page as `retry_page` when constructing shared components in `pages/authorities_status/page.py`, `pages/hosen_status/page.py`, `pages/fleet_dashboard/main_dashboard_page.py`, and the other domain pages under `pages/`, using public constructor arguments only.
- [X] T073 [US2] Update and document cleanup handler E804 in `core/components/visual_table.py`, preserving the original read error and failing if returning to the report fails after a successful read.
- [X] T074 [US1] Verify delivery step 17: run `tests/unit/`, `tests/sanity/`, and `tests/ui/`, including `tests/ui/fleet_dashboard/`; reconcile E789–E808 and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

### Delivery Step 18: Shared portal, base page, and browser session

- [X] T075 [US1] Add offline tests to `tests/unit/test_page_reader_errors.py` for shared portal reads, retry compatibility, and browser-session handling, including preservation of Microsoft SSO popups.
- [X] T076 [US1] Migrate assertion-feeding handlers E809–E816, E818–E822, E824–E833 in `core/portal/page.py`; narrow existing explicit failures and avoid repeating SSO clicks or other nonrepeatable navigation actions.
- [X] T077 [US1] Complete E787–E788 in `core/base_page.py`: retain explicit failure when retries are exhausted, ensure recovery errors are recorded, and verify compatibility with existing `wait_for_visible` callers.
- [X] T078 [US1] Update browser-session handlers B001–B009 in `browser_session.py` according to the appendix in `specs/084-fail-page-reader-errors/inventory.md`, preserving Microsoft SSO popup behavior and documenting retained cleanup and optional conditions.
- [X] T079 [US2] Update and document cleanup handler E817 and optional empty-catalog check E823 in `core/portal/page.py`; tolerate only the confirmed absence of the empty-catalog message.
- [X] T080 [US1] Verify delivery step 18: run `tests/unit/`, `tests/sanity/test_portal_navigation.py`, and `tests/ui/fleet_dashboard/`; reconcile E787–E788, E809–E833, and B001–B009, and record comparisons and findings in `specs/084-fail-page-reader-errors/verification.md` and `specs/084-fail-page-reader-errors/findings.md`.

**Checkpoint**: All assertion-feeding readers fail explicitly, and each completed dashboard increment has been verified.

---

## Phase 4: User Story 2 - Optional interface elements remain tolerated (Priority: P2)

**Goal**: Legitimate optional UI remains tolerated and documented without hiding unexpected errors.

**Independent Test**: Check each optional element when absent, when present and readable, and when an unexpected browser error occurs. Only the unexpected error should fail.

The implementation tasks for this story are the [US2] tasks interleaved in Phase 3.

- [X] T081 [US2] Review all 15 optional UI entries in `specs/084-fail-page-reader-errors/inventory.md` and their source locations under `pages/` and `core/`, confirming that each has a local explanation of the optional element, tolerated condition, and reason.
- [X] T082 [US2] Run the optional UI and cleanup cases in `tests/unit/test_page_reader_errors.py`, including absent overlays and spinners, visible spinners that never disappear, unreadable content in present optional elements, closed browsers, and cleanup failures that must preserve the original error; record results in `specs/084-fail-page-reader-errors/verification.md`.

**Checkpoint**: Optional UI behavior is independently verified.

---

## Phase 5: User Story 3 - Reviewers can verify complete coverage (Priority: P3)

**Goal**: Every reader error handler is accounted for and every changed test result is explained.

**Independent Test**: Compare the final source and inventory, and confirm that every handler has a recorded disposition and every changed test outcome has a finding or explanation.

- [X] T083 [US3] Rescan `pages/`, `core/`, and `browser_session.py` for broad and narrower exception handlers, and reconcile the results with `specs/084-fail-page-reader-errors/inventory.md`; record the final disposition of every entry in `specs/084-fail-page-reader-errors/verification.md`.
- [X] T084 [US3] Audit callers in `tests/`, `pages/`, and `core/` for handlers that still convert covered read failures into empty values, omitted assertions, or skips; record any remaining issue in `specs/084-fail-page-reader-errors/findings.md` and correct covered callers before completing the audit.
- [X] T085 [US3] Run `.\venv\Scripts\python.exe -m pytest tests --junitxml=result/084-final.xml` and compare every test with `specs/084-fail-page-reader-errors/baseline.json`, recording all result changes in `specs/084-fail-page-reader-errors/verification.md` and new failures in `specs/084-fail-page-reader-errors/findings.md`.
- [X] T086 [US3] Review `specs/084-fail-page-reader-errors/findings.md` against the final run reports, screenshots, and traces under `result/`, and present the complete list of newly failing tests to the user without changing assertions, reference data, or skip conditions to hide them.

**Checkpoint**: Review inventory and test-result changes are complete.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T087 [P] Document the reader failure, retry, optional UI, and cleanup rules in `docs/PROJECT_GUIDE.md`.
- [X] T088 Run `tests/ui/fleet_dashboard/` with `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard --junitxml=result/084-final-fleet-smoke.xml`; this suite must pass at 100% before the feature is declared complete, and any failure must be recorded in `specs/084-fail-page-reader-errors/findings.md`.
- [X] T089 Review the diff in `core/`, `pages/`, and `tests/` to confirm that assertions and reference data are unchanged, `core/` contains no dashboard-specific knowledge, shared logic is not duplicated, and no cross-module `_private` imports were added.
- [X] T090 Run `git diff --check` and `git status --short` in the repository root to confirm that no existing file was split, moved, or renamed and that unrelated changes remain intact; confirm in `result/` that the final run retained HTML, CSV, screenshot, and trace evidence.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: Starts immediately.
- **Phase 2 (Foundational)**: Depends on Phase 1 and blocks implementation.
- **Phase 3 (US1 with interleaved US2)**: Depends on the baseline. Execute delivery steps 2–18 in order.
- **Phase 4 (US2 verification)**: Depends on all interleaved US2 implementation tasks.
- **Phase 5 (US3)**: Depends on Phases 3 and 4.
- **Phase 6 (Polish)**: Depends on Phase 5.

### Delivery Step Mapping

| Step | Increment | Tasks |
| --- | --- | --- |
| 2 | Authorities status filters and Screen 1 | T005–T011 |
| 3 | Authorities status Screen 2 | T012–T015 |
| 4 | Authorities status Screen 3 and block filters | T016–T019 |
| 5 | Authorities status remaining screens | T020–T023 |
| 6 | Hosen status initial screens and filters | T024–T027 |
| 7 | Hosen status charts and export tables | T028–T031 |
| 8 | Fleet charts and tooltips | T032–T035 |
| 9 | Fleet hierarchy and drilldown | T036–T039 |
| 10 | Credit consumption overlay | T040–T043 |
| 11 | Marsal readers | T044–T047 |
| 12 | Portal page | T048–T051 |
| 13 | Public inquiries readers | T052–T055 |
| 14 | Rescue capabilities readers | T056–T059 |
| 15 | Secondary authentication | T060–T063 |
| 16 | Status picture readers | T064–T066 |
| 17 | Shared components | T067–T074 |
| 18 | Shared portal, base page, and browser session | T075–T080 |

### User Story Dependencies

- **US1 (P1)**: Starts after the baseline. Each increment writes tests, changes readers and callers, completes its corresponding US2 changes, and ends with verification.
- **US2 (P2)**: Each optional UI or cleanup task depends only on the reader changes in the same increment. Optional behavior can be tested independently with fake browser objects.
- **US3 (P3)**: The initial inventory already exists. Final auditing depends on completing the migrations.

### Within Each Increment

- Reconcile inventory entries, write offline tests, implement reader and caller changes, implement optional UI and cleanup changes, then verify.
- Do not start the next increment until the current verification is recorded.
- Newly exposed failures documented as findings do not prevent later increments from proceeding. Migration regressions must be fixed first.
- If fleet smoke tests fail, record the blocked completion gate and continue only with later work that helps collect findings.

```mermaid
graph TD
    A[Setup and baseline] --> B[Authorities status]
    B --> C[Hosen status]
    C --> D[Fleet]
    D --> E[Remaining dashboards]
    E --> F[Shared core]
    F --> G[Optional UI verification]
    G --> H[Final audit and regression]
```

---

## Parallel Opportunities

- Most implementation tasks edit the same dashboard files or the shared test file `tests/unit/test_page_reader_errors.py`, so they are sequential.
- The documentation task in Phase 6 can run in parallel with the final fleet smoke test.
- After the foundational phase, reviewers can inspect a later dashboard's inventory entries while an earlier dashboard is being implemented, but source changes should follow the requested delivery order.
- Run live browser test suites sequentially to avoid interference between shared browser sessions and result artifacts.

### Parallel Example: User Story 1

No US1 implementation tasks are marked parallel because the requested dashboard order and shared test file create dependencies. Read-only review of the next increment in `specs/084-fail-page-reader-errors/inventory.md` can occur while the current increment's tests run.

### Parallel Example: User Story 2

The optional UI review and the cleanup review can be divided between reviewers as read-only checks of `specs/084-fail-page-reader-errors/inventory.md`; edits to the same source or verification files remain sequential.

### Parallel Example: User Story 3

After the final regression run, one reviewer can inspect remaining handlers in `pages/` while another compares test results in `specs/084-fail-page-reader-errors/verification.md`; combine any edits to shared documents sequentially.

---

## Implementation Strategy

### MVP First

1. Complete setup and record the baseline.
2. Complete delivery step 2, the first authorities status increment, including its optional UI and cleanup behavior.
3. Validate that increment independently and report its findings.
4. Continue through the remaining authorities status increments, then Hosen status and fleet.

### Incremental Delivery

1. Complete each delivery step and its verification before moving to the next.
2. Finish all dashboard page objects before migrating the remaining shared core readers.
3. Complete the optional UI review, final audit, and full regression run.
4. Report all newly failing tests as findings. Declare completion only when the required gates, including fleet smoke tests, pass.

### Rollback

If an increment introduces a migration regression, revert only that increment and preserve unrelated working-tree changes. Keep the baseline and recorded findings.

## Notes

- [P] = different files with no incomplete dependencies.
- [US1], [US2], and [US3] refer to the user stories in `spec.md`.
- Commit only when the user requests a commit.

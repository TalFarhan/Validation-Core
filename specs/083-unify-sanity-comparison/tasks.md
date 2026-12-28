# Tasks: Unify Text Normalization and YAML Sanity Comparison

**Input**: Design documents from `/specs/083-unify-sanity-comparison/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [behavioral-differences.md](behavioral-differences.md), [quickstart.md](quickstart.md)

**Tests**: Verification tests are required by the specification and plan. Capture original offline behavior before replacing helpers, and compare every migration step with the recorded baseline.

**Organization**: Tasks are grouped by user story. Stories are split across phases where necessary to preserve the required order: baseline, difference analysis, Hosen pilot, mandatory review stop, then one dashboard at a time.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[US1]**: Compare every YAML sanity test with one engine
- **[US2]**: Normalize text in one place
- **[US3]**: Verify unchanged results across incremental delivery

## Constraints for Every Task

- Use `.\venv\Scripts\python.exe -m pytest` from the repository root.
- Preserve test names, existing public names, YAML reference data, error handling, and skip conditions. Preserve the current page-object structure, including the authorities status split already delivered by feature 086. Do not split page objects further or rename retained interfaces.
- Continue on the current branch `087-improve-project-navigation`. Run all test suites sequentially and do not edit code while tests run. Mark a task complete only after verifying it.
- Keep `specs/083-unify-sanity-comparison/baseline.json` unchanged. Where its result is an error, use results from `result/083-original/`. Distinguish differences already introduced by features 084–086 and their fixes from differences introduced by this feature, and record both.
- Use only public imports across modules. Keep `core/` free of dashboard-specific knowledge and independent of `tests/` and `pages/`.
- Delete replaced duplicate helpers. Retain only dashboard-specific business logic, navigation, and reader-specific processing.
- For every verification task, compare each existing pytest node ID with `specs/083-unify-sanity-comparison/baseline.json` and record commands, run directories, and results in `specs/083-unify-sanity-comparison/verification.md`. List and explain every pass/fail/skip/error change. Do not proceed while a difference remains unresolved. List new unit tests separately.
- Live pytest runs share the browser and result artifacts; run them sequentially.
- Preserve unrelated working-tree changes in `pages/mass_events/page.py` and `pages/maya_system/page.py`.

---

## Phase 1: Setup

**Purpose**: Establish the execution context without changing code or tests.

- [X] T001 Confirm the current branch is `083-unify-sanity-comparison`, record existing uncommitted files, and read `specs/083-unify-sanity-comparison/plan.md`, `specs/083-unify-sanity-comparison/contracts/normalization.md`, and `specs/083-unify-sanity-comparison/contracts/comparison-and-loading.md`. Do not change code or tests before the baseline is recorded.
- [X] T002 Collect the full test suite with `.\venv\Scripts\python.exe -m pytest --collect-only -q` and save the collected node IDs to `result/083-baseline/collected.txt`. If collection fails, record the failure and report it before changing any code or tests.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Record the baseline and document behavioral differences before any implementation change.

**⚠️ CRITICAL**: No normalization, comparison, loader, test, or page-object code may change until this phase is complete.

- [X] T003 Run the full suite `.\venv\Scripts\python.exe -m pytest` as the first implementation action after collection, before any code or test change. Read the run directory from `result/latest.txt` and save each `nodeid` and `status` from its `manifest.json` into `specs/083-unify-sanity-comparison/baseline.json`, with timestamp, Git commit, uncommitted paths, command, run directory, and counts, following `specs/083-unify-sanity-comparison/data-model.md`.
- [X] T004 Validate `specs/083-unify-sanity-comparison/baseline.json` against `result/083-baseline/collected.txt`. Keep failed and error results distinct. If the run was interrupted or tests are missing, rerun only the missing tests before any code change and merge those results. Preserve existing failures and skips; never overwrite this baseline later.
- [X] T005 Preserve the original Python source, including uncommitted changes, from `core/`, `pages/`, `tests/`, `db/`, and `reports/` in `result/083-original/`, retaining relative paths and excluding `__pycache__`. Record the snapshot location in `specs/083-unify-sanity-comparison/verification.md`.
- [X] T006 Recheck every dashboard and reader entry in `specs/083-unify-sanity-comparison/behavioral-differences.md` against the current source in `tests/sanity/`, `tests/helpers/`, `core/`, and `pages/`. Add any missing difference in loading, normalization, numeric comparison, null handling, ignored fields, row matching, or browser-side BiDi removal. Do not replace a helper until its differences are documented.
- [X] T007 Capture original offline outcomes from `result/083-original/` into `tests/unit/data/sanity_comparison_cases.json` for all nine YAML-based dashboard suites. Include matching golden data and mutations for changed values, missing keys, nulls, empty collections, duplicate and extra rows, BiDi characters, quotes, whitespace, percentages, decimals, Booleans, and zero. Record normalized outputs, success or failure, and exception types.
- [X] T008 Create `tests/unit/test_sanity_comparison_unification.py` to replay `tests/unit/data/sanity_comparison_cases.json`. Initially verify the captured cases against the original shared functions in `tests/helpers/sanity_yaml/normalize.py` and `tests/helpers/sanity_yaml/compare.py`; structure each case so later steps can map it to the migrated public call. Run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py` and record the result in `specs/083-unify-sanity-comparison/verification.md`.

**Checkpoint**: Baseline, original source, difference inventory, and offline cases are saved.

---

## Phase 3: User Story 2 - Normalize Text in One Place (Priority: P1)

**Goal**: Move normalization to `core/text.py` and provide the variants needed by the Hosen pilot.

**Independent Test**: Existing and moved normalization functions return identical results for the captured inputs, and existing shared-engine tests retain their baseline results.

- [X] T009 [US2] Add offline cases to `tests/unit/data/sanity_comparison_cases.json` and tests to `tests/unit/test_sanity_comparison_unification.py` for the existing functions `plain`, `numeric_text`, `parse_number`, and `numbers_equal`, covering `None`, numbers, Hebrew quotes, BiDi marks, and whitespace, before moving `tests/helpers/sanity_yaml/normalize.py`.
- [X] T010 [US2] Move the implementation of `tests/helpers/sanity_yaml/normalize.py` to `core/text.py`. Replace the old implementation with a re-export of the same public objects `plain`, `numeric_text`, `parse_number`, and `numbers_equal`. Update `tests/helpers/sanity_yaml/compare.py` to import from `core.text`. Keep `core/text.py` limited to standard-library imports.
- [X] T011 [US2] Verify the move with `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard`; confirm the old and new modules export identical objects, and record comparison with `specs/083-unify-sanity-comparison/baseline.json` in `specs/083-unify-sanity-comparison/verification.md`.
- [X] T012 [US2] Add public `BIDI_MARKS`, `RLM`, `strip_bidi`, frozen `TextRules`, and `normalize_text` to `core/text.py` according to `specs/083-unify-sanity-comparison/contracts/normalization.md`. Support trim-only normalization and independent folding of Hebrew double quotes, Hebrew single quotes, and curly quotes, preserving existing default behavior.
- [X] T013 [US2] Add and run unit tests in `tests/unit/test_sanity_comparison_unification.py` for the new `core/text.py` functions, including Hosen's trim-only and quote-folding variants and preservation of existing defaults. Record results in `specs/083-unify-sanity-comparison/verification.md`.

**Checkpoint**: Shared normalization is available and verified.

---

## Phase 4: User Story 1 - Compare Every YAML Sanity Test with One Engine: Hosen Pilot (Priority: P1)

**Goal**: Migrate all four Hosen sanity screens to the single comparison engine and shared normalization.

**Independent Test**: Hosen offline cases and live tests match the baseline, and Hosen contains no duplicate loading, normalization, or comparison helpers.

- [X] T014 [US1] Add Hosen pilot tests to `tests/unit/test_sanity_comparison_unification.py` that call `tests/helpers/sanity_yaml/compare.py` and `tests/helpers/sanity_yaml/loader.py` with the proposed optional rules and expect the original outcomes stored in `tests/unit/data/sanity_comparison_cases.json`. Include cases showing that Hosen still checks `title`, treats expected null as an empty cell, and uses the last duplicate row.
- [X] T015 [US1] Add public `load_yaml(path)` to `tests/helpers/sanity_yaml/loader.py`, returning UTF-8 `yaml.safe_load` output and propagating original exceptions unchanged. Preserve the signature and validation behavior of `load_dashboard(path)`. Add tests to `tests/unit/test_sanity_comparison_unification.py` for alternate roots and for missing or invalid YAML files raising errors.
- [X] T016 [US1] Add frozen `ComparisonRules` and `RowRules` and optional keyword-only `rules` to `assert_matches` in `tests/helpers/sanity_yaml/compare.py`, following `specs/083-unify-sanity-comparison/contracts/comparison-and-loading.md`. Implement only the generic options Hosen needs: initial path, text and field-specific normalization, ignored keys, null handling, value modes, missing fields, empty mappings, and row matching. Keep the default three-argument behavior unchanged.
- [X] T017 [US1] Add public `lookup`, `has_data`, and `is_empty` to `tests/helpers/sanity_yaml/compare.py`, preserving the behavior of the duplicate helpers in `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py`, `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`, and `tests/sanity/hosen_status_dashboard/test_screen4_sanity.py`.
- [X] T018 [US1] Migrate `tests/sanity/hosen_status_dashboard/test_screen1_sanity.py` to `load_yaml`, `core.text`, and `assert_matches`, passing the original path through the rules. Use trim-only text, compare every key, extract the first integer, and use strict exact float conversion. Match rows by `title`, or by `authority` when the path ends in `resilience_scores`; use the last duplicate and compare row fields as scalars. Delete replaced local helpers and preserve navigation, visibility checks, and skip conditions.
- [X] T019 [US1] Migrate `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py` to `load_yaml`, `core.text`, and `assert_matches`, passing the original path through the rules. Compare display text, require an empty actual value for expected null, and fold quotes only for `title` subtrees. Match rows by `authority`, `creation_date`, or `title` according to the table path; do not fold quotes in row fields. Replace local `_lookup`, `_has_data`, and `_empty` with the shared public functions. Delete replaced local helpers and preserve navigation, visibility checks, and skip conditions.
- [X] T020 [US1] Migrate `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` to `load_yaml`, `core.text`, and `assert_matches`, passing the original path through the rules. Compare display text, require an empty actual value for expected null, and fold quotes for `title` and `authority`. Match rows by `date` under `.data`, otherwise by `title` with folded quotes; recurse into row fields. Replace local `_lookup`, `_has_data`, and `_empty` with the shared public functions. Delete replaced local helpers and preserve navigation, visibility checks, and skip conditions.
- [X] T021 [US1] Migrate `tests/sanity/hosen_status_dashboard/test_screen4_sanity.py` to `load_yaml`, `core.text`, and `assert_matches`, passing the original path through the rules. Compare display text, require an empty actual value for expected null, and match rows by `authority` with folded quotes. Fold quotes only for the `authority` row field and compare row fields as scalars. Replace local `_lookup`, `_has_data`, and `_empty` with the shared public functions. Delete replaced local helpers and preserve navigation, visibility checks, and skip conditions.
- [X] T022 [US2] Replace `_BIDI`, `_plain`, and the common operations in `_fold_quotes` in `pages/hosen_status/page.py` with public functions from `core/text.py`. Preserve Hosen page folding of Hebrew quotes and curly double quotes, and update all callers within that file without splitting or renaming public methods.
- [X] T023 [US1] Run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py` and fix any mismatch in the Hosen migration or shared engine. Confirm in `tests/unit/test_sanity_comparison_unification.py` that default `assert_matches` behavior remains unchanged, and record results in `specs/083-unify-sanity-comparison/verification.md`.

**Checkpoint**: Hosen is migrated and offline checks pass.

---

## Phase 5: User Story 3 - Verify the Hosen Pilot and Stop for Review (Priority: P1)

**Goal**: Confirm the pilot against the baseline and obtain user approval before any further migration.

**Independent Test**: The pilot verification report shows matching per-test results and the user has reviewed the pilot.

- [X] T024 [US3] Run `.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard tests/ui/hosen_status_dashboard`, then `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard`, and compare every result with `specs/083-unify-sanity-comparison/baseline.json` in `specs/083-unify-sanity-comparison/verification.md`.
- [X] T025 [US3] Run `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/` because the Hosen page object changed. Require 100% passing fleet smoke tests and record results in `specs/083-unify-sanity-comparison/verification.md`. If a pre-existing baseline failure prevents this, report it to the user.
- [X] T026 [US3] Review the pilot changes in `core/text.py`, `tests/helpers/sanity_yaml/`, `tests/sanity/hosen_status_dashboard/`, and `pages/hosen_status/page.py`. Confirm duplicate helpers were removed, imports are public, `core/` remains generic, and no new fallback or skip hides a failed read. Record findings in `specs/083-unify-sanity-comparison/verification.md`.
- [X] T027 [US3] **STOP FOR REVIEW**: Present the Hosen pilot diff, removed helpers, preserved behavioral differences, and baseline comparison from `specs/083-unify-sanity-comparison/verification.md` to the user. End execution here until the user explicitly approves continuation. If the user requests changes, apply them and repeat the affected pilot verification. Record approval in `specs/083-unify-sanity-comparison/verification.md`; do not start any later dashboard before approval.

**Checkpoint**: The user has approved the Hosen pilot. This is the MVP.

---

## Phase 6: User Story 1 (continued) - Migrate Remaining Dashboards One at a Time (Priority: P1)

**Goal**: Migrate each remaining dashboard after pilot approval, including normalization in that dashboard's page object.

**Independent Test**: Each dashboard's offline cases, sanity tests, and UI tests match the baseline before the next dashboard begins.

Before starting this phase, confirm that approval is recorded for the pilot. Each dashboard below depends on completion and verification of the preceding dashboard.

### Authorities Status

- [ ] T028 [US3] Before changing authorities status, recheck `pages/authorities_status/common.py`, `pages/authorities_status/screen1.py`–`screen7.py`, and `pages/authorities_status/js/` against `specs/083-unify-sanity-comparison/behavioral-differences.md` and confirm that `tests/unit/data/sanity_comparison_cases.json` contains original outcomes for `tests/sanity/authorities_status_dashboard/`. Add any missing original cases from `result/083-original/` and add the corresponding migrated-call tests to `tests/unit/test_sanity_comparison_unification.py`.
- [ ] T029 [US1] Extend `tests/helpers/sanity_yaml/compare.py` with the generic options required by authorities: caller-supplied ordered candidate identity fields, fixed composite identity fields, and recursive or scalar row-field comparison. Keep Hebrew identity field names in the authorities tests.
- [ ] T030 [US1] Migrate `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, and `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` to `tests/helpers/sanity_yaml/loader.py`, `core/text.py`, and `tests/helpers/sanity_yaml/compare.py`. Preserve trim-only text, exact numbers, screen-specific row identities, scalar row fields on screen 1, and recursive row fields on screens 2–3; delete replaced helpers.
- [ ] T031 [US3] Run `.\venv\Scripts\python.exe -m pytest tests/unit/test_sanity_comparison_unification.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`; record comparison with `specs/083-unify-sanity-comparison/baseline.json` in `specs/083-unify-sanity-comparison/verification.md`.
- [ ] T032 [US1] Migrate `tests/sanity/authorities_status_dashboard/yaml_screen.py` for screens 4–7 to `tests/helpers/sanity_yaml/loader.py`, `core/text.py`, and `tests/helpers/sanity_yaml/compare.py`. Supply its ignored metadata keys and composite identity fields from this file, preserve block loading and navigation, and delete duplicate comparison and normalization helpers.
- [ ] T033 [US2] Add the additional BiDi character sets and public `bidi_pattern` and `render_bidi_patterns` functions to `core/text.py` per `specs/083-unify-sanity-comparison/contracts/normalization.md`. Add tests to `tests/unit/test_sanity_comparison_unification.py` proving each generated JavaScript character class removes exactly the same characters as the original authorities scripts.
- [ ] T034 [US2] Migrate `pages/authorities_status/common.py` to `core/text.py`, including `_BIDI`, `plain`, `fold_quotes`, and `_FORMAT_CHARS`. Migrate BiDi definitions in `pages/authorities_status/js/**/*.js` by replacing them with placeholders rendered from `core/text.py` by the public `load_script` in `common.py`; also check `pages/authorities_status/screen1.py` through `screen7.py` for remaining definitions. Preserve each script's distinct character set, including extra zero-width and formatting characters, and preserve Playwright arguments. Keep the existing facade `pages/authorities_status/page.py`, screen modules, public helper names, and current error handling. Use only public imports.
- [ ] T035 [US3] Verify authorities status: run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py tests/unit/test_authorities_fallback_readers.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard`. Compare results with `specs/083-unify-sanity-comparison/baseline.json`, record them in `specs/083-unify-sanity-comparison/verification.md`, and confirm removed duplicates and public imports before starting the next dashboard.

### Marsal

- [ ] T036 [US3] Before changing Marsal, recheck its differences in `specs/083-unify-sanity-comparison/behavioral-differences.md` and confirm that `tests/unit/data/sanity_comparison_cases.json` contains original outcomes for `tests/sanity/marsal_dashboard/yaml_screen.py`. Add any missing original cases from `result/083-original/` and add the corresponding migrated-call tests to `tests/unit/test_sanity_comparison_unification.py`.
- [ ] T037 [US1] Extend `tests/helpers/sanity_yaml/compare.py` as needed for Marsal's numeric row identities, caller-supplied measure fields, double-quote-only folding, exact numeric comparison, and strict mapping and list type checks.
- [ ] T038 [US1] Migrate `tests/sanity/marsal_dashboard/yaml_screen.py` and, if needed, `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` to `tests/helpers/sanity_yaml/loader.py`, `core/text.py`, and `tests/helpers/sanity_yaml/compare.py`. Preserve loading errors and the expected-dictionary check, and delete duplicate helpers.
- [ ] T039 [US2] Migrate `_BIDI`, `_plain`, `_fold`, and BiDi definitions in `_ROW_JS` and `_ROW_PAIR_JS` in `pages/marsal/page.py` to `core/text.py`, preserving Marsal's double-quote-only folding.
- [ ] T040 [US3] Verify Marsal: run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard tests/ui/marsal_dashboard`. Compare results with `specs/083-unify-sanity-comparison/baseline.json`, record them in `specs/083-unify-sanity-comparison/verification.md`, and confirm removed duplicates and public imports before starting the next dashboard.

### Credit Consumption

- [ ] T041 [US3] Before changing credit consumption, recheck its differences in `specs/083-unify-sanity-comparison/behavioral-differences.md` and confirm that `tests/unit/data/sanity_comparison_cases.json` contains original outcomes for `tests/sanity/credit_consumption_dashboard/test_data_validation.py`. Add any missing original cases from `result/083-original/` and add the corresponding migrated-call tests to `tests/unit/test_sanity_comparison_unification.py`.
- [ ] T042 [US1] Add generic exact-equality and composite-key row options to `tests/helpers/sanity_yaml/compare.py`, and add credit's whitespace-only folding to `core/text.py`, preserving the distinction between string and non-string values.
- [ ] T043 [US1] Migrate `tests/sanity/credit_consumption_dashboard/test_data_validation.py` to `tests/helpers/sanity_yaml/loader.py`, `core/text.py`, and `tests/helpers/sanity_yaml/compare.py`. Preserve exact nested KPI comparison, composite export-row keys, existing read-failure assertions, and skip conditions; delete replaced helpers.
- [ ] T044 [US2] Migrate `_BIDI_MARKS`, `_plain_cell`, and `_fold_label` in `pages/credit_consumption/credit_consumption_page.py` to `core/text.py`. Preserve trimming before BiDi removal in `_plain_cell`, falsy-input handling, and doubled-label collapsing.
- [ ] T045 [US3] Verify credit consumption: run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/credit_consumption_dashboard tests/ui/credit_consumption_dashboard`. Compare results with `specs/083-unify-sanity-comparison/baseline.json`, record them in `specs/083-unify-sanity-comparison/verification.md`, and confirm removed duplicates and public imports before starting the next dashboard.

### Public Inquiries

- [ ] T046 [US3] Before changing public inquiries, recheck its differences in `specs/083-unify-sanity-comparison/behavioral-differences.md` and confirm that `tests/unit/data/sanity_comparison_cases.json` contains original outcomes for `tests/sanity/public_inquiries_dashboard/test_data_validation.py`. Add any missing original cases from `result/083-original/` and add the corresponding migrated-call tests to `tests/unit/test_sanity_comparison_unification.py`.
- [ ] T047 [US1] Extend `tests/helpers/sanity_yaml/compare.py` with generic options for dictionary-only traversal, caller-supplied row keys, fallback row matching, prefix matching for selected fields, and aggregated failures. Preserve separate integer and float character removal for public inquiries.
- [ ] T048 [US1] Migrate `tests/sanity/public_inquiries_dashboard/test_data_validation.py` to `tests/helpers/sanity_yaml/loader.py`, `core/text.py`, and `tests/helpers/sanity_yaml/compare.py`, including feedback rows and inline comparisons against YAML values. Preserve visibility checks, date and filter behavior, and skip conditions; delete replaced helpers.
- [ ] T049 [US2] Migrate `_BIDI_MARKS`, common normalization in `_plain`, `_normalize_cell`, and `_normalize_feedback_row`, and all browser-script BiDi definitions in `pages/public_inquiries/page.py` to `core/text.py`. Preserve falsy-input handling, doubled-label collapsing, and comment-specific processing.
- [ ] T050 [US3] Verify public inquiries: run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard tests/ui/public_inquiries_dashboard`. Compare results with `specs/083-unify-sanity-comparison/baseline.json`, record them in `specs/083-unify-sanity-comparison/verification.md`, and confirm removed duplicates and public imports before starting the next dashboard.

### Fleet

- [ ] T051 [US3] Before changing fleet, recheck its differences in `specs/083-unify-sanity-comparison/behavioral-differences.md` and confirm that `tests/unit/data/sanity_comparison_cases.json` contains original outcomes for `tests/sanity/fleet_dashboard/test_db_sanity.py` and `tests/sanity/fleet_dashboard/contract.py`. Add any missing original cases from `result/083-original/` and add the corresponding migrated-call tests to `tests/unit/test_sanity_comparison_unification.py`.
- [ ] T052 [US1] Add fleet-required generic label normalization to `core/text.py` and normalized mapping-key, exact-value, and substring comparison options to `tests/helpers/sanity_yaml/compare.py`. Preserve fleet's folding of curly double quotes and its retention of BiDi characters during label normalization.
- [ ] T053 [US1] Migrate `tests/sanity/fleet_dashboard/contract.py` to load the YAML document root through `load_yaml` in `tests/helpers/sanity_yaml/loader.py`. Retain fleet-specific required-section checks and integrity calculations in the fleet suite.
- [ ] T054 [US1] Migrate `tests/sanity/fleet_dashboard/test_db_sanity.py` to `core/text.py` and `tests/helpers/sanity_yaml/compare.py` for KPI, chart, and ledger comparisons. Preserve the existing skip when no chart label matches, last-duplicate chart labels, and ledger search behavior.
- [ ] T055 [US2] Migrate BiDi removal in `pages/fleet_dashboard/main_dashboard_page.py` and `tests/ui/fleet_dashboard/dashboard_validation.py` to `core/text.py`. Where existing code removes only U+200F, continue removing only U+200F.
- [ ] T056 [US3] Verify fleet: run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/fleet_dashboard tests/ui/fleet_dashboard tests/e2e`. Compare results with `specs/083-unify-sanity-comparison/baseline.json`, record them in `specs/083-unify-sanity-comparison/verification.md`, and confirm removed duplicates and public imports before starting the next dashboard. Fleet smoke tests in `tests/ui/fleet_dashboard/` must pass at 100%.

### Alerts Analysis

- [ ] T057 [US3] Before changing alerts analysis, recheck its differences in `specs/083-unify-sanity-comparison/behavioral-differences.md` and confirm that `tests/unit/data/sanity_comparison_cases.json` contains original outcomes for `tests/sanity/alerts_analysis_dashboard/test_data_validation.py`. Add any missing original cases from `result/083-original/` and add the corresponding migrated-call tests to `tests/unit/test_sanity_comparison_unification.py`.
- [ ] T058 [US2] Add public `to_page_date`, hierarchy-key normalization, and date-key normalization to `core/text.py`, preserving the behavior in `tests/sanity/alerts_analysis_dashboard/test_data_validation.py`. Extend mapping-key comparison in `tests/helpers/sanity_yaml/compare.py` to support these normalizers with exact values.
- [ ] T059 [US1] Migrate `tests/sanity/alerts_analysis_dashboard/test_data_validation.py` to `tests/helpers/sanity_yaml/loader.py`, `core/text.py`, and `tests/helpers/sanity_yaml/compare.py`, including inline scalar comparisons with YAML values. Preserve hierarchy checks and existing skip conditions; delete replaced helpers.
- [ ] T060 [US2] Consolidate duplicate text normalization in `pages/alerts_analysis/population_page.py`, including common operations in `_plain_cell`, into `core/text.py` while preserving doubled-label collapsing. If this requires sharing doubled-label behavior with other pages, define that behavior once in `core/text.py`.
- [ ] T061 [US3] Verify alerts analysis: run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/alerts_analysis_dashboard tests/ui/alerts_analysis_dashboard`. Compare results with `specs/083-unify-sanity-comparison/baseline.json`, record them in `specs/083-unify-sanity-comparison/verification.md`, and confirm removed duplicates and public imports before starting the next dashboard.

### Status Picture

- [ ] T062 [US3] Before changing status picture, recheck its differences in `specs/083-unify-sanity-comparison/behavioral-differences.md` and confirm that `tests/unit/data/sanity_comparison_cases.json` contains original outcomes for `tests/sanity/status_picture_dashboard/test_status_picture_validation.py`. Add any missing original cases from `result/083-original/` and add the corresponding migrated-call tests to `tests/unit/test_sanity_comparison_unification.py`.
- [ ] T063 [US1] Migrate `tests/sanity/status_picture_dashboard/test_status_picture_validation.py` to `tests/helpers/sanity_yaml/loader.py`, `core/text.py`, and `tests/helpers/sanity_yaml/compare.py`. Use exact comparison for golden entries and inline values; retain ranking and tie-specific logic and existing skip conditions.
- [ ] T064 [US2] Migrate common normalization in `_plain_cell` in `pages/status_picture/status_picture_page.py` to the shared implementation in `core/text.py`, preserving doubled-label behavior.
- [ ] T065 [US3] Verify status picture: run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/status_picture_dashboard tests/ui/status_picture_dashboard`. Compare results with `specs/083-unify-sanity-comparison/baseline.json`, record them in `specs/083-unify-sanity-comparison/verification.md`, and confirm removed duplicates and public imports before starting the next dashboard.

### Rescue Capabilities

- [ ] T066 [US3] Before changing rescue capabilities, recheck its differences in `specs/083-unify-sanity-comparison/behavioral-differences.md` and confirm that `tests/unit/data/sanity_comparison_cases.json` contains original outcomes for `tests/sanity/rescue_capabilities_dashboard/` and `pages/rescue_capabilities/page.py`. Add any missing original cases from `result/083-original/` and add the corresponding migrated-call tests to `tests/unit/test_sanity_comparison_unification.py`.
- [ ] T067 [US1] Confirm `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` and `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py` continue to use `tests/helpers/sanity_yaml/compare.py` and `tests/helpers/sanity_yaml/loader.py` with default behavior. Switch any direct normalization imports in these files to `core/text.py`.
- [ ] T068 [US2] Migrate `_plain`, common quote handling in `_canonicalize_quotes` and `_fold_quotes`, and browser-script BiDi removal in `pages/rescue_capabilities/page.py` to `core/text.py`. Preserve the browser script's limited whitespace collapsing.
- [ ] T069 [US3] Verify rescue capabilities: run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard tests/ui/rescue_capabilities_dashboard`. Compare results with `specs/083-unify-sanity-comparison/baseline.json`, record them in `specs/083-unify-sanity-comparison/verification.md`, and confirm removed duplicates and public imports before starting the next dashboard.

**Checkpoint**: All nine YAML-based dashboard suites use the shared comparison engine and normalization module.

---

## Phase 7: User Story 2 (continued) - Migrate Shared Readers and Remaining Consumers (Priority: P1)

**Goal**: Remove remaining duplicate BiDi definitions and normalization from shared readers and other consumers.

**Independent Test**: Unit, parity, and fleet smoke tests match the baseline, and shared readers use only `core/text.py` for common normalization.

- [ ] T070 [US2] Run `.\venv\Scripts\python.exe -m pytest tests/unit tests/helpers/sanity_yaml` and confirm the original behavior of BiDi handling in `core/components/chart.py`, `core/components/kpi.py`, `core/components/slicer.py`, `core/components/visual.py`, `core/components/visual_table.py`, and `tests/helpers/db_parity_engine.py`. Add any missing characterization cases to `tests/unit/test_sanity_comparison_unification.py` before editing these readers.
- [ ] T071 [US2] Migrate BiDi definitions and common text normalization in `core/components/visual.py`, `core/components/kpi.py`, `core/components/chart.py`, `core/components/visual_table.py`, and `core/components/slicer.py` to `core/text.py`. Preserve reader-specific numeric parsing and the slicer's removal of only U+200F.
- [ ] T072 [US2] Migrate `_BIDI_MARKS` and common normalization in `tests/helpers/db_parity_engine.py` to `core/text.py`, preserving database parity comparison behavior.
- [ ] T073 [US2] Search `core/`, `pages/`, `tests/`, `db/`, `reports/`, and `conftest.py` for any remaining duplicate BiDi definitions or normalization helpers, including literal and escaped Unicode characters. Migrate each remaining in-scope consumer to `core/text.py`; if a consumer duplicates YAML loading or comparison in a sanity test, migrate it to `tests/helpers/sanity_yaml/loader.py` or `tests/helpers/sanity_yaml/compare.py`. Leave character literals that are only test input data unchanged.
- [ ] T074 [US3] Run `.\venv\Scripts\python.exe -m pytest tests/unit tests/helpers/sanity_yaml tests/ui/fleet_dashboard` and compare with `specs/083-unify-sanity-comparison/baseline.json` in `specs/083-unify-sanity-comparison/verification.md`. Require fleet smoke tests to pass at 100%. Verify that changed readers introduce no new empty-value fallback or skip for failed reads.

---

## Phase 8: Polish & Final Verification

**Purpose**: Confirm complete consolidation and unchanged results across the project.

- [ ] T075 Perform a final AST and text audit of `core/`, `pages/`, `tests/`, `db/`, and `reports/`. Confirm every YAML-based sanity test uses `tests/helpers/sanity_yaml/compare.py` and `core/text.py`, no duplicate helpers or BiDi definitions remain, and migrated modules do not import private functions across modules. Record the audit in `specs/083-unify-sanity-comparison/verification.md`.
- [ ] T076 Run the full suite `.\venv\Scripts\python.exe -m pytest` and compare all original node IDs with `specs/083-unify-sanity-comparison/baseline.json`. Record every changed result and its explanation in `specs/083-unify-sanity-comparison/verification.md`, list new tests separately, and resolve any remaining difference before completion.
- [ ] T077 [P] Run `git diff --check` and `git status --short`, and inspect changes to `data/`, `pages/`, and `tests/sanity/`. Confirm YAML reference data is unchanged, page objects retain the structure present before this feature's migration, including the existing authorities status split, existing tests retain their names, and HTML and CSV artifacts remain under `result/runs/`.
- [ ] T078 [P] Update `README.md` and `docs/PROJECT_GUIDE.md` to document `core/text.py` as the shared normalization module and `tests/helpers/sanity_yaml/compare.py` as the shared YAML sanity comparison engine.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 — Setup**: Starts immediately.
- **Phase 2 — Foundational**: Depends on Setup. The baseline must be recorded before any code or test change.
- **Phase 3 — US2**: Depends on Phase 2.
- **Phase 4 — US1 Hosen pilot**: Depends on Phase 3.
- **Phase 5 — US3 pilot verification and review**: Depends on Phase 4. T027 blocks all subsequent migration until explicit user approval.
- **Phase 6 — Remaining dashboards**: Depends on approval at T027. Order: authorities status → Marsal → credit consumption → public inquiries → fleet → alerts analysis → status picture → rescue capabilities.
- **Phase 7 — Shared readers**: Depends on Phase 6.
- **Phase 8 — Final verification**: Depends on Phase 7.

### User Story Dependencies

- **US1 (P1)**: Uses the shared normalization delivered by the initial part of US2.
- **US2 (P1)**: Initial normalization can be completed independently after the foundational phase. Later normalization changes follow the dashboard migration order.
- **US3 (P1)**: Verification depends on the corresponding implementation step. Its foundational baseline is recorded in Phase 2.

### Within Each Step

- Recheck behavioral differences and capture original outcomes before replacing helpers.
- Extend shared code before migrating its callers.
- Run offline verification before live verification.
- Verify each step and record results before starting the next dependent step.

## Parallel Opportunities

- The four Hosen screen files are separate, but migrate them sequentially because they share the newly extended engine; this keeps pilot failures easy to isolate.
- Live test runs must be sequential because they share browser sessions and test-result artifacts.
- The final scope inspection and documentation update in Phase 8 can run in parallel.
- Read-only review of different dashboard files can be done in parallel, provided no file is edited ahead of its migration step.

## Parallel Example: Phase 8

```text
Task: "T077 Inspect the final diff and preserved artifacts"
Task: "T078 Update README.md and docs/PROJECT_GUIDE.md"
```

## Implementation Strategy

### MVP First

1. Complete Setup and record the baseline.
2. Document behavioral differences and capture original offline outcomes.
3. Move normalization to `core/text.py`.
4. Migrate and verify the Hosen pilot.
5. **Stop for user review.**

### Incremental Delivery

1. After explicit approval, migrate one remaining dashboard at a time and commit each verified dashboard separately, as requested by the user.
2. Verify each dashboard against the same baseline.
3. Migrate shared readers and remaining consumers.
4. Run the final audit and full regression suite.

## Notes

- Do not change YAML reference data or the recorded baseline to accommodate a migration.
- If a step fails, correct that step or restore only its changes, preserving unrelated work.
- Commit only when the user requests a commit.


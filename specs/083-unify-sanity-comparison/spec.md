# Feature Specification: Unify Text Normalization and YAML Sanity Comparison

**Feature Branch**: `083-unify-sanity-comparison`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Unify text normalization and YAML sanity comparison. Today many sanity test files reimplement the helpers already in tests/helpers/sanity_yaml, and BiDi character lists are redefined across many files. Every YAML-based sanity test should use one comparison engine and one normalization module. Success: no duplicated helpers, and the same test results as the recorded baseline. Out of scope: page object splitting, error handling, renames."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Compare Every YAML Sanity Test with One Engine (Priority: P1)

As a maintainer of dashboard validation tests, I want every sanity test that checks dashboard data against a YAML reference to use one shared comparison engine, so that I can maintain comparison behavior in one place and continue to trust existing test results.

**Why this priority**: Many sanity test files and dashboard-specific helper files repeat loading, value comparison, row matching, and nested comparison logic that already exists in the shared YAML sanity helpers.

**Independent Test**: Migrate one dashboard's YAML sanity tests to the shared engine, verify that its duplicate helpers are removed, and compare its results with the recorded baseline.

**Acceptance Scenarios**:

1. **Given** a YAML-based sanity test with its own comparison helpers, **When** the test is migrated, **Then** it compares observed dashboard data with YAML reference data through the single shared comparison engine.
2. **Given** a sanity test that already uses the shared comparison engine, **When** the other tests are migrated, **Then** the existing test continues to use that engine and produces its baseline results.
3. **Given** two dashboards whose current comparisons differ in numeric tolerance, text matching, or row matching, **When** both use the shared engine, **Then** each dashboard retains the comparison behavior it had before migration.
4. **Given** a dashboard-specific business assertion, such as a calculated rate or a hierarchy total, **When** the dashboard is migrated, **Then** that assertion remains in effect and uses shared comparison and normalization wherever those operations overlap.

---

### User Story 2 - Normalize Text in One Place (Priority: P1)

As a maintainer, I want one normalization module to own text normalization and the definitions of bidirectional (BiDi) control characters, so that Hebrew and mixed-direction text is handled consistently and a change does not require editing many files.

**Why this priority**: BiDi character lists and text-cleaning helpers are redefined in sanity tests, shared readers, and dashboard page objects.

**Independent Test**: Replace the duplicate normalization helpers and BiDi definitions used by one group of tests and readers, then verify that representative Hebrew, numeric, whitespace, and directional-character inputs produce the same normalized output as before.

**Acceptance Scenarios**:

1. **Given** a YAML-based sanity test that normalizes text locally, **When** it is migrated, **Then** it uses the single shared normalization module.
2. **Given** a test, shared reader, or page object that defines its own list of BiDi characters, **When** normalization is unified, **Then** it obtains those characters or the corresponding normalization from the single shared module.
3. **Given** two existing consumers that remove different sets of BiDi characters or apply different whitespace or quote rules, **When** they use the shared module, **Then** each consumer continues to apply its previous rules.
4. **Given** a text value containing directional characters, Hebrew quotes, or nonbreaking spaces, **When** it is normalized after migration, **Then** the result is identical to the result for that consumer before migration.

---

### User Story 3 - Verify Unchanged Results Across Incremental Delivery (Priority: P1)

As a validation engineer, I want to compare each migrated group of tests with the recorded baseline, so that I can confirm the consolidation has not changed what any test validates.

**Why this priority**: The value of this consolidation depends on preserving existing validation outcomes, including existing failures and skips.

**Independent Test**: Run the tests for one completed migration step and compare each test's outcome with the corresponding baseline outcome.

**Acceptance Scenarios**:

1. **Given** the recorded baseline, **When** a migration step is completed, **Then** every affected test has the same identifier and the same pass, fail, error, or skip result as in the baseline.
2. **Given** a difference between a test result and the baseline, **When** the difference is detected, **Then** the test, its previous and new results, and the explanation are recorded, and the migration step is not accepted until the baseline result is restored.
3. **Given** a completed migration step, **When** other dashboards have not yet been migrated, **Then** both migrated and unmigrated tests remain runnable and preserve their baseline results.

---

### Edge Cases

- Existing helpers perform similar but nonidentical transformations: some only trim text and remove directional characters, while others also collapse internal whitespace or convert Hebrew quotation marks.
- Some comparisons use exact numeric equality, some allow a tolerance, and some require exact equality between values of different types.
- Row matching differs by dashboard, including matching by name, title, identifier, composite fields, or position. Some comparisons ignore extra observed rows.
- YAML reference files use different top-level structures. Each test must continue to read the same reference data.
- Empty values, missing fields, null values, zero, and Boolean values must retain their existing comparison outcomes.
- Some BiDi handling occurs inside scripts executed in the browser. These uses must not introduce independently maintained copies of the character definitions.
- Different existing BiDi definitions contain different character sets. Consolidating definitions must preserve which characters each consumer removes.
- A helper is unique to one dashboard and expresses a business rule. It may remain with that dashboard as long as it does not duplicate shared loading, normalization, or comparison logic.
- The recorded baseline contains failures, errors, or skips. Matching those outcomes is required; making every test pass is not the success criterion.
- Live dashboard data or the environment changes between runs and causes a different result. The difference must still be listed and explained, and the affected tests must be rerun under comparable conditions.
- Existing shared helpers are private. Consumers must use public interfaces without creating duplicate implementations.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every YAML-based sanity test MUST use a single shared comparison engine to compare observed dashboard data against YAML reference data. This includes tests that currently use helpers local to a test file or to a dashboard-specific support file.
- **FR-002**: Every YAML-based sanity test MUST use a single shared normalization module for text and value normalization.
- **FR-003**: The existing shared YAML sanity helpers in `tests/helpers/sanity_yaml` MUST be the starting point for consolidation, and tests already using them MUST remain supported.
- **FR-004**: Duplicate YAML loading helpers in YAML-based sanity tests MUST be replaced by the shared loading behavior, while preserving the reference data selected from each existing YAML structure.
- **FR-005**: All duplicated definitions of BiDi character lists across sanity tests, test helpers, shared readers, and page objects MUST be consolidated into the single normalization module. Each distinct existing character set MUST be defined only once.
- **FR-006**: Duplicate normalization helpers in shared readers and page objects that perform the same normalization MUST use the single normalization module.
- **FR-007**: After migration, duplicate local helpers MUST be removed. Retained compatibility wrappers MUST NOT contain a second implementation of shared logic.
- **FR-008**: Where existing tests have different comparison or normalization rules, the shared engine and shared normalization module MUST preserve those rules. Unification MUST NOT silently apply one dashboard's rules to another.
- **FR-009**: Each test MUST continue to validate the same fields, values, rows, tolerances, and business rules. YAML reference data MUST remain unchanged.
- **FR-010**: Before the first migration, the recorded baseline MUST be identified and must cover every YAML-based sanity test and every other test affected by changes to shared readers or page objects. If no recorded baseline covers an affected test, that test's result MUST be recorded before any change affects it.
- **FR-011**: Final results MUST match the recorded baseline test by test, including pass, fail, error, and skip outcomes. No existing test may be removed, disabled, or renamed to achieve this match.
- **FR-012**: Any change in test results observed during the work MUST be listed per test and explained. The feature MUST NOT be considered complete while a difference from the baseline remains.
- **FR-013**: Existing error handling, failure reporting, and skip behavior MUST remain unchanged, because error handling is outside the scope of this feature.
- **FR-014**: Page objects MUST remain in their current files and structure. Only changes needed to replace duplicated normalization or BiDi definitions are permitted in page objects.
- **FR-015**: Existing tests, files, and retained public interfaces MUST keep their current names, because renaming is outside the scope of this feature.
- **FR-016**: Shared comparison and normalization MUST remain independent of any particular dashboard. Shared readers and page objects MUST NOT depend on test files to obtain shared normalization.
- **FR-017**: Modules MUST use public interfaces when consuming shared helpers from another module and MUST NOT import private functions across modules.
- **FR-018**: The feature MUST be delivered in small steps, each verified independently against the baseline before a dependent step begins.
- **FR-019**: Changes to shared readers MUST preserve the behavior of all other dashboards and callers, and the required fleet smoke tests MUST pass.

### Key Entities

- **YAML Reference Data**: The stored expected values for a dashboard, screen, or scenario, including filters, metrics, lists, and table rows.
- **Normalization Rules**: The transformations applied to text and values before comparison, including removal of BiDi characters, whitespace handling, quotation-mark handling, and numeric parsing.
- **Comparison Rules**: The rules that determine whether observed data matches reference data, including numeric tolerances, row identity, nested data, and extra rows.
- **Baseline Result**: The recorded outcome of an individual test before migration, identified by the test's existing name.
- **Migration Step**: A small, independently verifiable group of tests or readers moved to the shared implementation.

## Validation and Delivery Constraints *(mandatory)*

- **VC-001**: Refactoring MUST NOT change what a test validates. Any change in pass/fail/skip results MUST be listed and explained.
- **VC-002**: A failed read MUST cause a test failure, never an empty value or a skip. This feature MUST NOT introduce new behavior that hides failed reads. Existing error handling remains unchanged because changing it is explicitly out of scope.
- **VC-003**: `core/` MUST contain no dashboard-specific knowledge.
- **VC-004**: Shared logic MUST exist in one place. Modules MUST NOT import `_private` functions across modules.
- **VC-005**: Each feature MUST be delivered in small, independently verifiable steps.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic. It MUST NOT contain vehicles, district, fleet KPI/chart titles, or other report-specific labels. Generic last-refresh chrome (`הדשבורד עודכן לאחרונה ב:`) MAY live in Layer 0 and MUST be located by regex or text inside the report iframe, never by dashboard-specific CSS or visual ids.
- **AC-002**: Domain page objects MUST inherit or compose `ReportShell` rather than re-implement login, catalog search, iframe wait, visual-load timeout, or last-refresh verification.
- **AC-003**: Report-ready state MUST be supplied by the domain page (locator, predicate, or override), never hardcoded in `ReportShell`.
- **AC-004**: Public test-facing page-object APIs MUST keep their contracts unless tests are updated in the same change.
- **AC-005**: Layer 2 (`core/components/`) MUST remain report-agnostic when present. Domain pages compose `Slicer` and supply definitions plus settle; `core/` MUST NOT load `data/<report>/` or hardcode fleet filter names.
- **AC-006**: Report pages MUST live in `pages/<report>/`. Report SQL MUST live in `db/clients/<report>.py`.

## Scope Boundaries

**In scope**:

- All sanity tests that compare dashboard observations with YAML reference data, across every dashboard, including their dashboard-specific support files.
- Duplicate YAML loading, normalization, and comparison helpers used by those tests.
- Duplicate BiDi character definitions and duplicate normalization throughout the project, including shared readers and page objects.

**Out of scope**:

- Splitting page objects into smaller files or classes.
- Changing error handling, including existing failures and skips caused by failed reads.
- Renaming existing tests, files, or retained interfaces.
- Changing YAML reference data or adding new dashboard validation coverage.
- Rewriting tests that compare live database queries with the UI, except where those tests reuse duplicated normalization or BiDi definitions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of YAML-based sanity tests use the same single comparison engine and the same single normalization module.
- **SC-002**: A review of the completed project finds zero duplicated implementations of the consolidated YAML loading, normalization, and comparison helpers, and zero duplicate definitions of BiDi character sets.
- **SC-003**: 100% of affected tests produce the same individual results as the recorded baseline, with zero added, removed, or renamed existing sanity tests.
- **SC-004**: For representative inputs covering each existing normalization and comparison variant, 100% of outputs and match/mismatch decisions are identical before and after migration.
- **SC-005**: 100% of delivery steps have a recorded verification result, and each step preserves the baseline results of the tests it affects.
- **SC-006**: A maintainer can locate the single definition of each shared normalization or comparison rule without searching individual dashboard test files.

## Assumptions

- The existing shared YAML sanity helpers are the foundation for the unified implementation. Planning will determine the final location of normalization if shared readers and page objects need to consume it without depending on tests.
- "Every YAML-based sanity test" means sanity tests that validate dashboard data against YAML reference data. The portal navigation test, which reads a YAML catalog to select navigation cases, is not required to adopt dashboard data comparison; it still uses shared normalization if it duplicates that behavior.
- BiDi consolidation covers all project code where these character lists are defined, because the user described these lists as redefined across many files. Character literals used only as test input data are not duplicate definitions.
- Existing differences between similar helpers are intentional for the purpose of this refactoring and are preserved within the shared implementation.
- The recorded baseline is the set of per-test results captured before this refactoring. No separately named baseline artifact was identified during specification; planning must identify the artifact or record a baseline before changes.
- Preserving existing results takes precedence over correcting pre-existing error handling in this feature. Any correction of existing failed-read or skip behavior is deferred to separate work.
- If a shared helper is currently private, a public entry point may be added while retaining the existing name, so that other modules can use it without renaming existing interfaces.
- Dashboard-specific business calculations and navigation steps remain with their dashboards.
- Live verification runs use the same reference data, environment, and test selection as the baseline.

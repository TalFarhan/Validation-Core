# Feature Specification: Improve Project Navigation

**Feature Branch**: `087-improve-project-navigation`

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Make the project easy to navigate: one identifier per dashboard across pages, data and tests; consistent page file names; a clear purpose for each test folder; an up-to-date README that states which dashboards are validated against a DB and which against golden YAML; scripts and probe files in scripts/; smaller root conftest."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find Everything Related to a Dashboard (Priority: P1)

As a validation engineer or maintainer, I want each dashboard to use one identifier across its pages, data, database access, and tests, and I want every dashboard's main page to have the same file name. I can then find all related material without learning abbreviations, translations, or spelling variations. For example, Authorities Status currently uses `authorities_status` and `reshuyot`, Public Inquiries uses `public_inquiries` and `hasbara`, and Marsal uses `marsal` and `marsel`.

**Why this priority**: Consistent names are the main way contributors locate and maintain dashboard validation.

**Independent Test**: Choose any dashboard and locate its main page, additional screens, data, database access, and tests using only its identifier and the documented naming convention.

**Acceptance Scenarios**:

1. **Given** any of the 13 dashboards, **When** a maintainer looks for its pages, data, database access, or tests, **Then** every existing location specific to that dashboard uses the same identifier.
2. **Given** any dashboard or the portal, **When** a maintainer opens its page folder, **Then** the main page is named `page.py`.
3. **Given** Alerts Analysis, whose screens include Status Picture and Population, **When** a maintainer looks for either screen, **Then** both screens and their shared data are found under `alerts_analysis`, with distinct descriptive names.
4. **Given** a dashboard that has no stored data or database access, **When** the reorganization is complete, **Then** its existing material follows the convention and no empty locations are created for missing material.

---

### User Story 2 - Understand the Project and Its Validation Coverage (Priority: P1)

As a new team member or a QA, BI, or Data stakeholder, I want the README to describe the whole project as it exists today, including how each dashboard is validated and where its material is stored. The current README introduces the project mainly as fleet validation.

**Why this priority**: The README is the entry point for the project and tells users which reference source and prerequisites each dashboard requires.

**Independent Test**: Give a reader only the README and ask them to identify the validation sources for several dashboards, find the corresponding files, and run one dashboard's tests.

**Acceptance Scenarios**:

1. **Given** the updated README, **When** a reader opens the dashboard overview, **Then** each dashboard appears once with its display name, identifier, validation sources, and links to its pages, data, and tests.
2. **Given** a dashboard validated against both a database and golden YAML, **When** the reader checks its entry, **Then** both sources are listed.
3. **Given** a dashboard with only smoke or freshness checks, **When** the reader checks its entry, **Then** it is identified as having neither database nor golden YAML validation.
4. **Given** a disabled validation, such as the Alerts Analysis database comparison, **When** the reader checks the overview, **Then** that validation is marked as disabled and distinguished from active coverage.
5. **Given** a reader following the README, **When** they open its links or run its documented commands, **Then** the links and commands refer to the reorganized project.

---

### User Story 3 - Know Where to Find and Add Tests (Priority: P2)

As a test author, I want every test folder to have one clear purpose, so that I can find the tests of a given kind and know where to place a new test.

**Why this priority**: Test purposes currently overlap. For example, a database comparison is stored among UI tests, and offline checks are stored among golden-data tests and shared helpers.

**Independent Test**: Review every test folder and its contents, and ask a test author to classify representative existing and new tests.

**Acceptance Scenarios**:

1. **Given** the test area, **When** a maintainer reads its documentation, **Then** each top-level test folder states its purpose, what belongs there, and what it requires to run.
2. **Given** a test that compares a dashboard with a database, **When** the reorganization is complete, **Then** it is in the end-to-end test folder under that dashboard's identifier.
3. **Given** an offline test that checks the validation framework or the structure of reference data, **When** the reorganization is complete, **Then** it is in the unit test folder.
4. **Given** a maintainer adding a test, **When** they identify its primary purpose, **Then** the documented rules point to exactly one folder.

---

### User Story 4 - Find Scripts and Diagnostic Probes (Priority: P2)

As a maintainer, I want standalone maintenance scripts and diagnostic probes to be stored together in `scripts/`, so that I can distinguish them from the validation framework, its tests, and its generated results.

**Why this priority**: Centralizing these utilities keeps the rest of the project focused and makes occasional maintenance tasks easier to find.

**Independent Test**: Review the project for standalone scripts and probes, then confirm that each relocated utility can still be run from its new location with the same effect.

**Acceptance Scenarios**:

1. **Given** the spreadsheet import utility currently at the project root, **When** the reorganization is complete, **Then** it is in `scripts/` and imports the same source data into the same destinations.
2. **Given** a diagnostic probe stored among test results, **When** the reorganization is complete, **Then** the probe is in `scripts/` and its generated output remains in the results area.
3. **Given** the updated README, **When** a maintainer looks for a script, **Then** the README or a linked overview describes each maintained script, how to run it, and whether it changes data.

---

### User Story 5 - Understand and Maintain Shared Test Setup (Priority: P2)

As a maintainer, I want the root `conftest.py` to be substantially smaller, with browser sessions, reporting, and diagnostic capture organized by responsibility, so that I can find and change shared test setup easily.

**Why this priority**: The root test configuration currently combines many responsibilities in about 660 lines and affects every test run.

**Independent Test**: Compare the size and organization of the root test configuration before and after the change, and run tests with and without optional reporting, video, and tracing.

**Acceptance Scenarios**:

1. **Given** the current root test configuration, **When** the reorganization is complete, **Then** it is at most half its original length and shows where each responsibility is maintained.
2. **Given** a test run before and after the change, **When** both runs use comparable conditions, **Then** authentication, browser sessions, test selection, reports, screenshots, traces, and videos behave the same.
3. **Given** a maintainer collecting tests for one dashboard, **When** shared test setup loads, **Then** it loads no unrelated dashboard pages or database clients.

---

### User Story 6 - Preserve Existing Validation During Reorganization (Priority: P1)

As a validation engineer, I want the project to keep validating the same behavior after files are renamed and moved, so that easier navigation does not reduce confidence in test results.

**Why this priority**: This is a structural change, and existing validation is the contract for accepting it.

**Independent Test**: Record an inventory and baseline results, complete one reorganization step, and compare the inventory, references, and individual test results.

**Acceptance Scenarios**:

1. **Given** the baseline tests, **When** a reorganization step is complete, **Then** every baseline test maps to exactly one resulting test with the same assertions, reference data, and selection labels.
2. **Given** a renamed or moved item, **When** that step is complete, **Then** all active callers, automation settings, and current documentation refer to its new location.
3. **Given** a dashboard-specific test run, **When** reports are generated, **Then** the run and its diagnostic files are attributed to that dashboard using its canonical identifier.

---

### Edge Cases

- A dashboard has multiple screens. All screens use the parent dashboard's identifier and retain distinct, descriptive screen names.
- A dashboard uses both database and golden YAML validation. The README lists both.
- A golden YAML file exists but no active test uses it, or a validation is disabled. The README identifies this separately from active coverage.
- A YAML file stores database queries rather than expected values. The README classifies tests using that file as database validation, based on the source of the expected values.
- A single test checks both a UI interaction and a database value. It is placed according to a documented priority rule, and its assertions remain together.
- A dashboard has no data, database client, or tests of a particular type. The project creates no empty folders or placeholder files for it.
- Two files would move to the same destination. The conflict is resolved before the move, preserving all distinct content.
- A page folder already contains both a standard main page and a differently named page, as Credit Consumption does. The final main page contains the dashboard's main entry point, and the redundant duplicate location is removed.
- A moved script or test reads files relative to its own location. It continues to read and write the correct files when run from the project root.
- Two moved test files have the same file name. All tests remain discoverable and run once.
- A diagnostic probe is local and excluded from version control. Moving it preserves its local status, and no credentials or generated diagnostic data are added to version control.
- A moved item cannot be read from its new location. The affected test fails explicitly.
- A delivery step causes a regression. That step can be reversed while preserving earlier steps and unrelated work.
- The starting point contains uncommitted work or a pending split of Authorities Status into screens. Existing work is preserved, and the naming convention accommodates the separate screens.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Each dashboard MUST have exactly one unique identifier, and that identifier MUST name all of its folders for pages, data, and tests, as well as its database access file when one exists.
- **FR-002**: The project MUST use the following canonical identifiers: `alerts_analysis`, `authorities_status`, `credit_consumption`, `fleet`, `hosen_status`, `life_saving_guidelines`, `marsal`, `mass_events`, `maya_system`, `power_outages`, `public_inquiries`, `public_shelters`, and `rescue_capabilities`.
- **FR-003**: Screens belonging to the same portal dashboard MUST use that dashboard's identifier. Status Picture and Population MUST be organized under `alerts_analysis`. The portal MUST use `portal` for its own pages, data, and tests.
- **FR-004**: Every dashboard and the portal MUST have exactly one main page file named `page.py`. Additional screen pages MUST use descriptive names ending in `_page.py`, or `screen1.py`, `screen2.py`, and so on for numbered screens. Supporting page files MUST have descriptive names that indicate their purpose.
- **FR-005**: Shared material, including raw source data and secondary authentication shared by several dashboards, MUST remain in a documented shared location.
- **FR-006**: Each top-level test folder MUST have a single documented purpose, and every test MUST be stored in the folder matching that purpose, as follows:
  - `tests/unit/`: isolated tests of the validation framework, page behavior, and reference-data structure that run without a live browser or database.
  - `tests/ui/`: browser tests for loading, smoke checks, freshness, filters, portal navigation, user interactions, and consistency within the displayed dashboard.
  - `tests/sanity/`: browser tests that compare dashboard values with saved golden YAML.
  - `tests/e2e/`: browser tests that compare dashboard values with live database results.
  - `tests/helpers/`: reusable test support, containing no collected tests.
- **FR-007**: A test that performs both a UI interaction and a comparison with a reference source MUST be classified by its reference source. A test that compares against both a database and golden YAML MUST be classified as end-to-end, and the README MUST still report both sources.
- **FR-008**: Dashboard-specific tests MUST be grouped under the dashboard's canonical identifier within each browser-test folder. Tests shared across dashboards MUST be placed in a documented shared location.
- **FR-009**: Supporting test material specific to one dashboard MUST be stored with that dashboard's tests. Shared test support MUST remain reusable and independent of any single dashboard.
- **FR-010**: The README MUST describe the entire multi-dashboard project and include one overview listing every dashboard, its portal display name, its canonical identifier, and links to its existing pages, data, and tests.
- **FR-011**: The README overview MUST state, for every dashboard, whether it is validated against a database, against golden YAML, against both, or against neither. Classification MUST reflect the actual source of expected values in the tests.
- **FR-012**: The README MUST distinguish active validation from disabled validation and unused reference data, and MUST identify dashboards that have only smoke, freshness, or UI checks.
- **FR-013**: The README MUST accurately describe the project structure, naming conventions, test folder purposes, test selection labels, prerequisites, setup, login, commands for running tests, scripts, and report locations. It MUST explain how to add a dashboard or test according to these conventions.
- **FR-014**: The README MUST state that contributors update it whenever they add, remove, or rename a dashboard, change a dashboard's validation source, or move documented files or commands.
- **FR-015**: All standalone maintenance scripts and diagnostic probes MUST be located in `scripts/`. This includes the root spreadsheet import utility and existing diagnostic probes stored in the results area. Generated outputs MUST remain in the results area.
- **FR-016**: Relocated scripts and probes MUST retain their inputs, outputs, and behavior. The documentation MUST describe the purpose and usage of each maintained script and identify scripts that modify data.
- **FR-017**: The root `conftest.py` MUST be reduced to no more than 50% of its baseline line count. Its remaining content MUST coordinate project-wide test setup, and related responsibilities MUST be grouped into clearly named supporting areas.
- **FR-018**: Shared test setup MUST preserve existing browser and authentication behavior, command-line options, reporting, diagnostic capture, cleanup, and execution order. Each relocated responsibility MUST run exactly once per applicable event.
- **FR-019**: Collecting or running tests for one dashboard MUST continue to avoid loading unrelated dashboard pages or database clients.
- **FR-020**: Every move or rename MUST update all active references in the same step, including callers, test simulations, file paths, automation and container settings, current documentation, and project rules.
- **FR-021**: On completion, each reorganized item MUST have one location. Temporary compatibility locations MAY exist between delivery steps and MUST be removed before completion. A record mapping previous locations to new locations MUST be provided for users with saved commands.
- **FR-022**: Run reports and diagnostic files MUST continue to identify the dashboard and test category for each test, using the canonical dashboard identifier. Every dashboard-specific test that was previously attributed to a dashboard MUST remain attributed to it.
- **FR-023**: The reorganization MUST preserve every existing test, assertion, reference value, validation source, selection label, and skip condition. Each baseline test MUST correspond to exactly one resulting test.
- **FR-024**: Project governance documents and specification templates that prescribe previous file locations MUST be updated through the established amendment process so that they agree with the new organization.
- **FR-025**: The change MUST preserve existing uncommitted work and MUST retain the confidentiality and version-control status of local credentials, authentication data, and local diagnostic material.
- **FR-026**: The work MUST be delivered in small steps, such as one dashboard or one category of files at a time, and each step MUST be verified before the next step begins.

### Key Entities

- **Dashboard**: A product opened from the portal catalog. It has a display name, one canonical identifier, and one or more screens.
- **Dashboard identifier**: A unique, lowercase name using underscores between words, shared by all locations belonging to one dashboard.
- **Test category**: A group of tests with one purpose, such as isolated checks, UI checks, golden-data comparisons, or database comparisons.
- **Validation source**: The origin of expected values used to check a dashboard, primarily a live database or saved golden YAML.
- **Script or probe**: A standalone utility run manually for maintenance, data preparation, or diagnosis.
- **Location mapping**: A record of each previous file or folder location and its resulting location.

## Validation and Delivery Constraints *(mandatory)*

- **VC-001**: Refactoring MUST NOT change what a test validates. Any change
  in pass/fail/skip results MUST be listed and explained.
- **VC-002**: A failed read MUST cause a test failure, never an empty value
  or a skip.
- **VC-003**: `core/` MUST contain no dashboard-specific knowledge.
- **VC-004**: Shared logic MUST exist in one place. Modules MUST NOT import
  `_private` functions across modules.
- **VC-005**: Each feature MUST be delivered in small, independently
  verifiable steps.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic. It MUST NOT
  contain vehicles, district, fleet KPI/chart titles, or other report-specific labels.
  Generic last-refresh chrome (`הדשבורד עודכן לאחרונה ב:`) MAY live in Layer 0
  and MUST be located by regex or text inside the report iframe, never by
  dashboard-specific CSS or visual ids.
- **AC-002**: Domain page objects MUST inherit or compose `ReportShell` rather
  than re-implement login, catalog search, iframe wait, visual-load timeout,
  or last-refresh verification.
- **AC-003**: Report-ready state MUST be supplied by the domain page (locator,
  predicate, or override), never hardcoded in `ReportShell`.
- **AC-004**: Public test-facing page-object APIs MUST keep their contracts
  unless tests are updated in the same change.
- **AC-005**: Layer 2 (`core/components/`) MUST remain report-agnostic when
  present. Domain pages compose `Slicer` and supply definitions plus settle;
  `core/` MUST NOT load `data/<report>/` or hardcode fleet filter names.
- **AC-006**: Report pages MUST live in `pages/<report>/`. Report SQL MUST
  live in `db/clients/<report>.py`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of the 13 dashboards use one identifier across all of their pages, data, database access, and tests, and 100% of dashboard and portal main pages use the same file name.
- **SC-002**: At least 90% of maintainers unfamiliar with a chosen dashboard can locate its main page, reference data, and tests within 2 minutes on their first attempt.
- **SC-003**: The README lists 100% of dashboards, and a review against the actual tests finds zero discrepancies in validation sources or enabled and disabled status.
- **SC-004**: 100% of local links and documented project paths in the README resolve to existing locations.
- **SC-005**: 100% of tests are stored in the folder corresponding to their purpose, and at least 90% of reviewers independently place a representative set of tests in the same folder using the documented rules.
- **SC-006**: 100% of standalone maintenance scripts and diagnostic probes are located in `scripts/`.
- **SC-007**: The root test configuration contains at most 50% of its baseline lines, equivalent to no more than 330 lines for the current 660-line file.
- **SC-008**: 100% of baseline tests are accounted for exactly once, and individual pass, fail, and skip results match the baseline under comparable conditions, with any difference listed and explained.
- **SC-009**: The fleet suite at `tests/ui/fleet/` and the full test suite MUST have no new failures compared with the 087 baseline in `baseline.json`.

## Assumptions

- The primary users are validation engineers, maintainers, and QA, BI, and Data stakeholders.
- Canonical identifiers follow the descriptive names already used by most page folders. Fleet uses `fleet`, which is already used by its data and database access, to avoid a redundant dashboard suffix.
- A dashboard is defined as one product in the portal catalog. The portal catalog lists 13 dashboards.
- Test folders use the exact dashboard identifier, replacing the current convention of appending `_dashboard`. Reporting adapts to this naming.
- The README remains primarily in Hebrew, consistent with the existing README, while retaining identifiers and commands as written.
- Expected values, scenario names, and internal keys within reference data remain unchanged. Data file names may remain as they are because the containing folder identifies the dashboard.
- Portal display names, search terms, environment variable names, and user configuration remain unchanged.
- Historical specifications, historical test results, and archived outputs retain their original paths as records of past work.
- Reusable application and testing components remain in their existing areas even if they can be run independently in some circumstances. Tooling used by the specification workflow remains in its own area.
- The project root retains standard documentation, dependency, container, and test configuration files.
- Updating all internal callers and providing a location mapping is sufficient for migration; permanent duplicate locations are unnecessary.
- The baseline is the working state immediately before implementation, including existing uncommitted work. If the planned separation of Authorities Status screens is completed first, its screen files remain consistent with the page naming convention.
- Documentation updates and review are sufficient to keep the README current; automated documentation generation is outside this feature.
- Out of scope: new dashboard validation checks, enabling disabled tests, changing expected data, fixing unrelated defects, and changing dashboard behavior.

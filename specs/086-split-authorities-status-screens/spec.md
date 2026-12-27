# Feature Specification: Split Authorities Status Dashboard by Screen

**Feature Branch**: `086-split-authorities-status-screens`

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Split AuthoritiesStatusPage, currently one very large class covering 7 screens, so each screen can be understood and changed on its own. Existing tests keep working with the same results. Out of scope: new checks and behavior changes."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Understand and Maintain One Screen Independently (Priority: P1)

As a maintainer of the Authorities Status dashboard validation, I want each of the seven screens to have its own clearly named, separately maintained area, so that I can understand and change that screen without reviewing the other six. Today, a single unit of more than 13,000 lines handles all seven screens.

**Why this priority**: Separating the screens is the main purpose of this change and reduces the effort and risk of future maintenance.

**Independent Test**: Separate one screen, then ask a maintainer to locate its filters, readers, and supporting definitions and identify where a change to that screen would be made. The remaining screens continue to work.

**Acceptance Scenarios**:

1. **Given** the current Authorities Status dashboard validation, **When** the split is complete, **Then** each of Screens 1 through 7 has a distinct area that contains all behavior and definitions specific to that screen.
2. **Given** a maintainer needs to change a filter, reading, tab, or table interaction specific to one screen, **When** the maintainer locates that screen's area, **Then** the change can be made entirely within that area, with only the shared behavior it uses needed as additional context.
3. **Given** any screen area, **When** a maintainer reviews it, **Then** it contains no behavior exclusive to another screen, and any existing cross-screen transition is clearly identified.
4. **Given** the completed split, **When** a maintainer consults the project documentation, **Then** the documentation identifies where each screen and the shared dashboard behavior are maintained.

---

### User Story 2 - Existing Tests Keep Their Results (Priority: P1)

As a validation engineer, I want to run the existing tests as I do today and receive the same results, so that the reorganization does not affect confidence in the dashboard validation.

**Why this priority**: The existing tests are the contract for this dashboard. The split is acceptable only if it preserves their behavior.

**Independent Test**: Record the results of existing tests before the split, separate one screen, and rerun the same tests under comparable conditions.

**Acceptance Scenarios**:

1. **Given** existing tests and fixtures that use the Authorities Status dashboard, **When** they run after the split, **Then** they access the dashboard in the same way and receive the same results.
2. **Given** a successful read on any of the seven screens, including a valid zero or a genuinely empty result, **When** the same read runs after the split, **Then** it returns the same values.
3. **Given** a read, filter, or navigation action that fails, **When** the same action runs after the split, **Then** the test fails under the same conditions and retains the same diagnostic evidence.
4. **Given** an existing test that is skipped for an established reason, **When** it runs after the split under the same conditions, **Then** it is skipped for that same reason.
5. **Given** existing unit tests that simulate internal dashboard interactions, **When** those tests run after the split, **Then** their simulations still apply, after any necessary update to the location being simulated, and the tests retain their baseline results.

---

### User Story 3 - Maintain Shared Behavior Once (Priority: P2)

As a maintainer, I want behavior used by several Authorities Status screens to remain in one clearly identified place, so that shared changes are consistent and screen-specific work stays separate.

**Why this priority**: The screens share report access, filters, and reading behavior. Keeping these together prevents duplication and conflicting versions.

**Independent Test**: Review the shared behavior after at least two screens have been separated and confirm that each shared capability has one owner and that each separated screen uses it.

**Acceptance Scenarios**:

1. **Given** behavior genuinely used by multiple screens, **When** those screens are separated, **Then** all of them use a single shared implementation.
2. **Given** a test that moves between screens, opens a table view and returns to the report, or carries filter selections forward, **When** it runs after the split, **Then** navigation, filter state, and returned values match the previous behavior.
3. **Given** two screens whose similar behaviors differ in some cases, **When** the screens are separated, **Then** each screen retains its existing behavior.

---

### Edge Cases

- A behavior is used by only one screen even though its name does not mention that screen. It belongs to that screen.
- A behavior is shared by a subset of screens. It is maintained once as shared behavior and is identified as shared.
- An existing flow on one screen navigates to or reads from another screen. The flow retains its existing sequence and result, and its dependency is documented.
- Similar behaviors on different screens have different rules. Each retains its own rules.
- A read fails, times out, or returns a valid empty value. Each case retains its previous outcome.
- Existing tests replace internal behavior to simulate errors. The simulated behavior continues to take effect.
- A delivery step causes a regression. That step can be reversed while preserving previously completed steps and unrelated work.
- The starting point includes existing uncommitted work. That work is preserved and forms part of the baseline.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The Authorities Status dashboard validation MUST be divided into seven distinct, separately stored areas, one for each of Screens 1 through 7.
- **FR-002**: Each screen area MUST contain every action, reading rule, and definition that belongs exclusively to that screen, and MUST have a single owner for each of them.
- **FR-003**: Behavior and definitions used by more than one screen MUST be maintained once within the Authorities Status dashboard and reused by the screens that need them.
- **FR-004**: A change specific to one screen MUST be possible within that screen's area alone. Dependencies between screen areas MUST be limited to those required by existing cross-screen flows, and each such dependency MUST be explicit and documented.
- **FR-005**: The original dashboard entry point MUST remain available and MUST continue to provide access to all existing dashboard capabilities.
- **FR-006**: Existing tests, fixtures, and other callers MUST continue to use the same dashboard entry point, inputs, defaults, and outputs. Existing dashboard sanity and UI tests MUST remain unchanged. Changes to existing unit tests MUST be limited to redirecting references and simulations to relocated internal behavior, preserving every assertion and scenario.
- **FR-007**: Every existing test MUST retain its baseline pass, fail, or skip result when run under comparable conditions. Existing assertions, expected data, and validation coverage MUST remain unchanged.
- **FR-008**: The split MUST preserve all existing observable behavior, including navigation, filtering, waiting, retries, returned values, error handling, cleanup, and diagnostic evidence.
- **FR-009**: The split MUST account for all existing Authorities Status dashboard behavior, so that every existing capability is assigned to exactly one screen or to the shared dashboard behavior.
- **FR-010**: The change MUST be limited to the Authorities Status dashboard validation, the unit test reference updates allowed by FR-006, and the documentation that describes its organization. Other dashboards MUST retain their existing behavior.
- **FR-011**: The split MUST introduce no new validation checks and MUST change no existing dashboard or test behavior, including fixing known issues or changing existing skip conditions.
- **FR-012**: The work MUST be delivered incrementally, separating at most one screen per step, and each step MUST be verified with existing tests before the next step begins.
- **FR-013**: Project documentation and coverage mappings that describe where Authorities Status dashboard behavior is maintained MUST be updated to reflect the resulting organization.
- **FR-014**: Shared behavior used across separate areas MUST be available through clearly identified shared entry points, consistent with the project's rules for shared behavior.

### Key Entities

- **Authorities Status dashboard**: The existing dashboard whose validation covers seven screens and provides one entry point for tests.
- **Screen**: One of Screens 1 through 7, with its own filters, readings, tabs, tables, and supporting definitions.
- **Shared dashboard behavior**: Existing behavior used by two or more screens, such as opening the report, applying common filters, and reading common visual elements.
- **Cross-screen flow**: An existing sequence that moves from one screen to another or uses information from another screen.
- **Baseline test results**: The results of existing tests recorded immediately before the split, used to confirm that each delivery step preserves behavior.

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
  unless tests are updated in the same change. For this feature, existing contracts remain unchanged.
- **AC-005**: Layer 2 (`core/components/`) MUST remain report-agnostic when
  present. Domain pages compose `Slicer` and supply definitions plus settle;
  `core/` MUST NOT load `data/<report>/` or hardcode fleet filter names.
- **AC-006**: Report pages MUST live in `pages/<report>/`. Report SQL MUST
  live in `db/clients/<report>.py`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All 7 screens are separately maintained, and a review assigns 100% of the original dashboard behavior to one screen or to shared dashboard behavior.
- **SC-002**: For each of the 7 screens, a maintainer familiar with the project can locate the screen-specific behavior needed for a representative change within 5 minutes.
- **SC-003**: A review of one representative screen-specific change for each of the 7 screens finds that each change affects only that screen's area.
- **SC-004**: 100% of existing affected tests produce the same individual results as the baseline after every delivery step and after the final step, and 100% of existing Authorities Status sanity and UI tests remain unchanged.
- **SC-005**: 100% of existing shared dashboard capabilities have a single implementation, with zero duplicated copies introduced by the split.
- **SC-006**: Zero new validation checks and zero changes to other dashboards are introduced.
- **SC-007**: If the split changes shared portal behavior or the dashboard navigation or filter interface, the fleet smoke suite
  (`tests/ui/fleet_dashboard/`) MUST pass at 100% under `pytest`.

## Assumptions

- The primary users are maintainers and validation engineers who work on the Authorities Status dashboard.
- The baseline is the current working state immediately before this split, including existing uncommitted changes.
- "Existing tests keep working" means existing tests retain their entry point, validation, and results. A small number of unit tests simulate internal behavior at its current location and may need those references redirected.
- Verification relies on existing tests and on review of the resulting organization. No new tests or validation checks are required.
- Shared behavior stays specific to the Authorities Status dashboard. Moving behavior into the project-wide shared components is outside this feature.
- The seven screens retain their existing numbering and business meaning.
- Out of scope: new checks, new validation coverage, behavior changes, bug fixes, performance tuning, changes to expected data, and reorganization of other dashboards.
- Comparable test conditions, including access to the existing portal and reference data, are available for baseline and follow-up runs.

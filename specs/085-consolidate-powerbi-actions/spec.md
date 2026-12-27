# Feature Specification: Consolidate Generic Power BI Actions

**Feature Branch**: `085-consolidate-powerbi-actions`

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Consolidate generic Power BI actions that several dashboards implement separately (visual container, overlay dismissal, input filling, KPI reading, secondary auth bypass). Each should exist once, and no page should import private functions from core. Success: same test results as before."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Maintain Each Common Dashboard Action in One Place (Priority: P1)

As a maintainer of dashboard validation tests, I want every dashboard to use one shared implementation for finding a visual container, dismissing an overlay, filling an input, reading a KPI, and completing secondary authentication, so that a change to a common action is made once and applies consistently to every dashboard that uses it.

**Why this priority**: Several dashboards currently repeat these actions under the same or different names. Separate copies increase maintenance effort and can drift apart.

**Independent Test**: Migrate one action across all dashboards that use it, confirm that only one implementation remains, and compare the affected tests with their baseline results.

**Acceptance Scenarios**:

1. **Given** several dashboards that each find a visual container independently, **When** visual container lookup is consolidated, **Then** every dashboard finds its visual through one shared action and selects the same visual as before.
2. **Given** dashboards that dismiss menus, date pickers, or other common overlays, **When** overlay dismissal is consolidated, **Then** every dashboard uses one shared dismissal action, both when an overlay is present and when none is present.
3. **Given** dashboards that fill and submit input fields, **When** input filling is consolidated, **Then** every dashboard uses one shared input action and enters and submits the same values as before.
4. **Given** dashboards that read KPI values, **When** KPI reading is consolidated, **Then** every dashboard uses one shared KPI reader and returns the same values, units, and data types as before.
5. **Given** dashboards that require a secondary sign-in after opening from the catalog, **When** secondary authentication is consolidated, **Then** every such dashboard uses one shared secondary authentication flow, and dashboards without that requirement continue as before.
6. **Given** an action that already has a shared implementation, **When** duplicate dashboard implementations are consolidated, **Then** the existing shared implementation is reused and extended as needed.

---

### User Story 2 - Preserve Each Dashboard's Existing Behavior (Priority: P1)

As a validation engineer, I want consolidated actions to preserve the behavior of each dashboard, so that existing tests continue to validate the same things and produce the same results.

**Why this priority**: The current copies differ in meaningful ways. For example, some dashboards choose the nearest visual, others choose the smallest visual or skip visuals containing other titles; some inputs are submitted with Enter and others with Tab. Replacing all of them with one dashboard's behavior could change validation results.

**Independent Test**: Run one dashboard's tests before and after migrating an action, and compare the selected visuals, entered values, KPI readings, authentication outcomes, and individual test results.

**Acceptance Scenarios**:

1. **Given** two dashboards whose versions of the same action differ, **When** both use the consolidated action, **Then** each dashboard supplies its own titles, labels, or selection rules and retains its previous observable behavior.
2. **Given** a dashboard-specific business rule or calculation, **When** the generic action it uses is consolidated, **Then** that rule or calculation remains with the dashboard and continues to apply.
3. **Given** a required read that fails in the baseline, **When** the consolidated action performs the same read under the same conditions, **Then** the test fails as it did in the baseline.
4. **Given** a recorded baseline, **When** a migration step is completed, **Then** every existing test has the same identifier and the same pass, fail, error, or skip result.
5. **Given** a test result that differs from the baseline, **When** the difference is detected, **Then** the test and both results are recorded with an explanation, and the step is accepted only after the baseline result is restored.

---

### User Story 3 - Use Only Public Shared Actions from Pages (Priority: P1)

As a maintainer, I want every page to use public interfaces when it depends on shared functionality, so that the supported capabilities of the shared area are clear and internal changes can be made safely.

**Why this priority**: Pages currently import private shared functions, including functions used to scroll grids and wait for them to render. This requirement applies to every page and every private shared function, including those unrelated to the five consolidated actions.

**Independent Test**: Inspect all pages for dependencies on private shared functions, migrate any that exist, and confirm that the affected pages behave as before.

**Acceptance Scenarios**:

1. **Given** a page that imports a private function from the shared area, **When** the page is migrated, **Then** it uses a public interface that provides the same behavior.
2. **Given** a page that reaches a private shared function through an alias, an intermediate module, a module reference, or a dynamic lookup, **When** the pages are reviewed, **Then** that dependency is identified and replaced with a public interface.
3. **Given** a private shared function that a page needs, **When** it is made available publicly, **Then** there is still only one implementation of that function.
4. **Given** a dashboard that inherits established extension points from the shared report foundation, **When** private imports are removed, **Then** the dashboard can continue to use and override those established inherited extension points.

---

### User Story 4 - Deliver the Consolidation in Small Verified Steps (Priority: P2)

As a reviewer, I want the consolidation delivered in small steps, so that I can verify each change and identify the cause of any regression.

**Why this priority**: The affected actions span many dashboards. Smaller steps make review and recovery easier.

**Independent Test**: Complete one migration step while other steps remain unstarted, and verify that both migrated and unmigrated dashboards retain their baseline results.

**Acceptance Scenarios**:

1. **Given** a completed migration step, **When** the next step is about to begin, **Then** the completed step has a recorded verification showing unchanged test results.
2. **Given** a partially completed consolidation, **When** tests run for migrated and unmigrated dashboards, **Then** all of them remain runnable and preserve their baseline results.

---

### Edge Cases

- Duplicate actions have different names or are written inline within a larger dashboard operation. They are still included in the consolidation.
- A visual title appears more than once, appears inside a tooltip, or is nested within another visual. Each dashboard retains its previous selection.
- Hebrew and English labels, directional text marks, and partial title matches retain their previous matching behavior.
- A requested visual is missing or hidden. Each dashboard retains its previous fallback or failure behavior for that lookup.
- No overlay is present, or an overlay disappears while it is being dismissed. The dashboard retains its previous behavior.
- An input is hidden, already contains the requested value, receives an empty value, or is replaced by the dashboard after submission. Each dashboard retains its previous handling.
- A KPI displays zero, a negative number, a percentage, a currency amount, a gauge, or a genuinely empty value. The resulting reading remains the same as before.
- A secondary authentication screen is absent because the session is already authenticated. The dashboard proceeds without additional prompts, as before.
- Secondary authentication requires a manually entered one-time code, or authentication fails. The existing authentication requirements and outcomes remain in effect.
- A test replaces or refers to an internal dashboard action. The test can be updated to refer to the consolidated public interface, provided it still validates the same behavior.
- Live dashboard data or the environment changes between runs. Any resulting difference is recorded and explained, and the affected tests are rerun under comparable conditions.
- The baseline already contains failures, errors, or skips. Completion requires matching those individual outcomes.
- A dashboard-specific operation, such as closing a custom information popup, uses common steps. Those common steps use the shared action, while the dashboard-specific steps remain with that dashboard.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Before migration, the project MUST record an inventory of every implementation and use of the five actions across all dashboard pages and shared areas: visual container lookup, overlay dismissal, input filling, KPI reading, and secondary authentication. The inventory MUST include differently named actions and actions embedded within larger operations.
- **FR-002**: Each of the five actions MUST have exactly one shared implementation, and every dashboard that performs that action MUST use it.
- **FR-003**: Existing shared implementations of these actions MUST be reused as the starting point wherever they exist.
- **FR-004**: After migration, duplicate implementations MUST be removed. Any retained wrapper MUST preserve an existing interface and MUST only delegate to the single shared implementation.
- **FR-005**: The shared visual container action MUST locate the same visual for each dashboard as before, preserving that dashboard's matching, selection, and fallback rules.
- **FR-006**: The shared overlay dismissal action MUST preserve, for each dashboard, which overlays are dismissed, how they are dismissed, and what happens when no overlay is present.
- **FR-007**: The shared input filling action MUST preserve, for each dashboard, how the input is found, the value entered, how the value is submitted, and any dismissal or waiting performed around the input.
- **FR-008**: The shared KPI reading action MUST preserve, for each dashboard, the KPI selected and the value, format, unit, and data type returned.
- **FR-009**: The shared secondary authentication action MUST preserve the existing sign-in flow, timing within navigation, credential requirements, manual verification steps, and behavior for already authenticated sessions. It MUST apply only to the dashboards that use it today. Repeated dashboard-level connections to this flow MUST also be consolidated into one shared connection.
- **FR-010**: Consolidation MUST NOT weaken authentication, expose credentials, or extend secondary authentication to additional dashboards.
- **FR-011**: Where dashboards currently differ, the single shared action MUST support only the variations needed to preserve existing behavior. Each dashboard MUST supply its own titles, labels, and dashboard-specific rules.
- **FR-012**: Generic Power BI actions MUST be maintained in the shared area, which MUST remain independent of any particular dashboard. The existing secondary authentication flow MUST remain in its existing location outside that shared area, consistent with project architecture rules.
- **FR-013**: Pages MUST NOT import or otherwise obtain a private function from the shared area. This applies to all pages and all private shared functions, and includes direct imports, aliases, re-exports, access through module references, and dynamic lookups.
- **FR-014**: Any shared function that a page needs MUST be available through a public interface. Exposing that interface MUST NOT duplicate the underlying implementation.
- **FR-015**: Existing inherited and overridden extension points permitted by the project rules MAY continue to be used by dashboard pages. Functions used only within their own module MAY remain private.
- **FR-016**: A repeatable review or automated check MUST be able to identify any page dependency on a private shared function.
- **FR-017**: Existing test-facing interfaces MUST retain their contracts. If a test must be updated because an internal dependency changed, the update MUST occur in the same step and MUST preserve the test's assertions and coverage.
- **FR-018**: Before the first migration, a baseline MUST record the individual result of every existing test affected by the five actions, by changes to shared functionality, or by changes to private imports.
- **FR-019**: Final results MUST match the baseline test by test, including pass, fail, error, and skip outcomes. No existing test may be removed, disabled, or weakened to achieve this match.
- **FR-020**: Any observed difference in test results MUST be listed per test and explained. The feature MUST NOT be considered complete while a difference from the baseline remains.
- **FR-021**: The consolidation MUST preserve existing failure, retry, and optional-element behavior and MUST NOT introduce any new case in which a failed read returns an empty value or causes a skip.
- **FR-022**: Existing test evidence, including reports, logs, screenshots, and traces, MUST continue to be produced.
- **FR-023**: The feature MUST be delivered in small steps. Each step MUST be verified against the baseline before a dependent step begins, and the project MUST remain working after every step.
- **FR-024**: Changes to shared functionality MUST preserve the behavior of all other dashboards and callers. The fleet smoke suite MUST pass completely before the feature is completed.

### Key Entities

- **Shared Action**: A common Power BI operation used by one or more dashboards, with a single implementation and a public interface.
- **Dashboard Variation**: A dashboard-specific title, label, selection rule, or interaction option supplied by a dashboard to preserve its existing behavior.
- **Action Inventory**: The record of where each of the five actions exists before migration and how each occurrence is moved to the shared action.
- **Private Dependency**: A page's use of a function that the shared area marks as internal.
- **Baseline Result**: The recorded outcome of an individual test before this consolidation.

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

## Scope Boundaries

**In scope**:

- All dashboard pages and shared areas that implement or use the five named actions.
- All imports or equivalent uses by any page of private functions from the shared area.

**Out of scope**:

- Consolidating unrelated dashboard actions.
- Changing authentication policy or adding new authentication capabilities.
- Adding new dashboard validation coverage or changing expected test data.
- Splitting page objects or restructuring files beyond what is needed for this consolidation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A review of all dashboard pages and shared areas finds exactly one implementation for each of the five actions, and 100% of dashboards performing those actions use that implementation.
- **SC-002**: Zero pages import or indirectly obtain private functions from the shared area.
- **SC-003**: 100% of existing affected tests produce the same individual results as the baseline.
- **SC-004**: For representative cases covering every existing dashboard variation of the five actions, 100% of selected visuals, dismissed overlays, entered values, KPI readings, and authentication outcomes match the behavior recorded before consolidation.
- **SC-005**: 100% of delivery steps have a recorded verification result confirming that baseline test results were preserved.
- **SC-006**: A maintainer can make a common change to any of the five actions by editing one implementation, without editing separate copies in individual dashboards.

## Assumptions

- The starting point is the current working state of the project, including existing uncommitted work. The baseline is captured immediately before this consolidation begins.
- Existing differences between dashboards are intentional for this refactoring and are preserved, because the required outcome is the same test results as before.
- "Secondary auth bypass" refers to the existing automated handling of the additional sign-in shown by some dashboards. That flow uses authorized credentials and retains manual entry of a one-time code when required.
- Four dashboards already delegate secondary authentication to a shared flow through identical dashboard-level entry points. Consolidating those repeated entry points fulfills the requirement that this action exist once.
- The prohibition on private imports covers every page, regardless of whether that page uses one of the five actions. Inherited extension points are distinct from importing private functions.
- Any pre-existing error-handling issue that would require changing test results is addressed separately. This consolidation preserves the behavior present at its baseline.
- Additional verification tests may be added to demonstrate that each shared action preserves existing behavior.
- Verification runs use the same environment, reference data, and test selection as the baseline.

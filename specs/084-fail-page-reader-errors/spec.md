# Feature Specification: Explicit Failures in Page Object Readers

**Feature Branch**: `084-fail-page-reader-errors`

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Stop swallowing errors in page object readers. Broad "except Exception" blocks that return None, empty lists or pass can make a validation test skip or pass when the read actually failed. Readers that feed assertions must fail explicitly with context. Legitimately optional UI (for example an overlay that may not appear) stays tolerated and documented. Out of scope: restructuring files."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Failed reads fail validation tests (Priority: P1)

A validation engineer runs dashboard tests and relies on each result to reflect whether the dashboard was actually checked. When a page reader cannot locate, retrieve, or interpret a value that feeds an assertion, the test fails and explains what could not be read. The failure is never hidden behind a missing value, an empty result, or a skipped test.

**Why this priority**: Hidden read failures make validation results untrustworthy and can allow dashboard defects to go unnoticed.

**Independent Test**: Simulate failures while reading required values, such as filter selections, indicators, chart values, and table rows, and confirm that every dependent validation test fails with a contextual message. Also confirm that successful reads return the same values as before.

**Acceptance Scenarios**:

1. **Given** a required dashboard value that cannot be located or retrieved, **When** a validation test reads that value for an assertion, **Then** the test fails with a message identifying the reader, the failed step, the target, and the original cause.
2. **Given** a dashboard value that was retrieved but cannot be parsed into the expected form, **When** the reader processes it, **Then** the reader fails explicitly instead of substituting a default value.
3. **Given** a table or list in which some entries were read and a later entry fails, **When** the reader encounters that failure, **Then** the whole read fails rather than returning a partial collection.
4. **Given** a successfully read table, list, or text field that genuinely contains no data, **When** the reader returns it, **Then** the empty result is preserved and the existing assertion evaluates it as before.
5. **Given** a reader that reports a failed read, **When** a helper or validation test receives that failure, **Then** the failure reaches the test result and is recorded as a failure or error, never as passed or skipped.
6. **Given** a reader that retries or tries an alternative way to read the same value, **When** all attempts fail, **Then** the reader fails explicitly and includes the last relevant cause; **When** an attempt successfully reads the complete intended value, **Then** that value is returned.

---

### User Story 2 - Optional interface elements remain tolerated (Priority: P2)

A validation engineer runs tests on dashboards where some interface elements appear only occasionally, such as an overlay that may or may not be shown. The absence of a documented optional element does not fail the test. A reviewer can see why that absence is allowed.

**Why this priority**: Distinguishing expected absence from failed reads preserves legitimate dashboard behavior and prevents unnecessary test failures.

**Independent Test**: Run the same optional-element check with the element absent, the element present and readable, and an unexpected error during the check. Confirm that only the unexpected error fails.

**Acceptance Scenarios**:

1. **Given** a documented optional overlay that does not appear, **When** the reader checks for it, **Then** the reader continues with its documented optional behavior.
2. **Given** an optional element that is present and whose content feeds an assertion, **When** reading that content fails, **Then** the reader fails explicitly with context.
3. **Given** an optional-element check, **When** an unexpected error occurs, such as the browser closing or the report becoming unavailable, **Then** the error fails the test instead of being treated as absence.
4. **Given** a reviewer examining a retained tolerated condition, **When** the reviewer inspects that reader, **Then** the reviewer finds documentation stating which element or condition is optional, what is tolerated, and why.

---

### User Story 3 - Reviewers can verify complete coverage (Priority: P3)

A maintainer reviews the changes across dashboards and needs confidence that every reader feeding an assertion was examined, including shared readers and helpers used by those readers.

**Why this priority**: A reviewable record shows that the correction covers all dashboards and makes each retained exception accountable.

**Independent Test**: Compare the review record against the error-handling locations in dashboard and shared page readers, and confirm that every location has a classification and, where retained, a justification.

**Acceptance Scenarios**:

1. **Given** all dashboard page objects and shared readers, **When** the feature is completed, **Then** every error-handling location that could suppress a read failure has been reviewed and classified.
2. **Given** a change to a shared reader, **When** that change is reviewed, **Then** the results of the dashboards using that reader are compared with their previous results, and every changed outcome is explained.
3. **Given** the completed changes, **When** a reviewer inspects them, **Then** existing files and reader locations remain in place, with only the local changes needed to correct error handling, callers, tests, and documentation.

---

### Edge Cases

- A successful read returns zero, false, empty text, or an empty collection: these remain valid values and are distinguishable from a failed read.
- A required element is absent: its absence is a failed read, even if a similar element is optional on another screen.
- An optional element is present but empty: the successful empty value is returned according to the reader's existing contract.
- A reader serves both optional checks and assertions: assertion-feeding uses must still fail on errors; any optional behavior applies only to the documented optional condition.
- A loop skips an unreadable row, cell, or label: the reader fails rather than silently omitting data, unless the omission is a documented, successful determination that the item is intentionally excluded.
- An error is logged and then ignored: logging alone does not satisfy the requirement to fail.
- A transient rendering change occurs during an existing retry: the retry may continue only for the expected transient condition and within the existing limit; exhaustion fails with context.
- An alternative reading method succeeds: it may return data only if it reads the same intended value completely. It must not substitute unrelated or partial data.
- A failure already contains context and passes through another reader: the original cause is preserved without losing the existing context.
- Cleanup fails after a read has already failed: cleanup must not turn the original failure into a success or a skip, and the original failure remains available to the reviewer.
- A validation test is skipped for an established reason unrelated to a failed read, such as an inapplicable dashboard scenario: that skip remains unchanged.
- A failure message includes diagnostic data: credentials, session tokens, and other secrets are excluded.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST cover all dashboard page-object readers and shared page readers whose results feed validation assertions, directly or through helpers, including preparatory reads needed to obtain those values.
- **FR-002**: Every error-handling location in the covered readers MUST be inventoried and classified as an explicit failure, a documented optional condition, a bounded retry or alternative read, or unrelated to assertion-feeding reads. The inventory MUST include broad error handling and any narrower error handling that suppresses the same failures.
- **FR-003**: When a covered reader fails to locate, retrieve, or parse required data, it MUST fail explicitly unless a documented retry or alternative read subsequently obtains the complete intended value.
- **FR-004**: A failed read MUST NOT be converted into a missing value, empty text, empty collection, zero, false, or another default, and MUST NOT be silently ignored.
- **FR-005**: Each explicit read failure MUST identify the dashboard or report context when available, the reader or failed step, the requested value or interface element, and the original error. The original cause MUST remain traceable.
- **FR-006**: Failure messages MUST exclude credentials, session tokens, and other secrets.
- **FR-007**: Callers of covered readers, including helpers and validation tests, MUST propagate read failures to the test result. They MUST NOT convert those failures into fallback values, passing assertions, or skipped tests.
- **FR-008**: A covered reader MUST return an empty value only when the read succeeded and the source itself was empty, or when a documented optional condition applies.
- **FR-009**: If any required item in a collection cannot be read, the reader MUST fail rather than omit that item or return the remaining items as a complete result.
- **FR-010**: Legitimate optional interface behavior, such as an overlay that may not appear, MUST remain tolerated. Each tolerated condition MUST be documented next to the relevant reader, stating the optional element or condition, the tolerated behavior, and the reason.
- **FR-011**: Tolerance for optional interface elements MUST be limited to the documented conditions. Unexpected errors, and failures to read the content of an optional element that is present and feeds an assertion, MUST fail explicitly.
- **FR-012**: Existing retries and alternative reads MAY remain when they are bounded and ultimately return the complete intended value or fail explicitly. Each retained retry or alternative read MUST document the conditions it handles and fail with context if all attempts are exhausted.
- **FR-013**: Successful reads MUST preserve their existing returned values, and validation tests MUST preserve their existing assertions, expected values, and reference data.
- **FR-014**: Changes MUST be made within the existing file organization. Splitting, moving, or renaming files and restructuring page objects are out of scope.
- **FR-015**: A baseline of affected test results MUST be recorded before changes. After each delivery step, results MUST be compared with that baseline, and every change between passed, failed, and skipped MUST be listed per test with an explanation.
- **FR-016**: Existing test-run reports and failure evidence, including screenshots and traces, MUST remain available for the newly explicit read failures.
- **FR-017**: Error handling unrelated to assertion-feeding reads, such as independent navigation or cleanup behavior, MAY remain unchanged if the inventory records why it cannot hide a failed assertion read.

### Key Entities

- **Page Reader**: An operation that obtains dashboard or portal information, such as a value, label, state, chart entry, or table row. It is in scope when its result directly or indirectly feeds an assertion.
- **Read Failure**: An unsuccessful attempt to locate, retrieve, or interpret requested data. It records the available report context, the reader or step, the target, and the original cause.
- **Optional Condition**: A documented situation in which an interface element may legitimately be absent, together with the allowed behavior and its justification.
- **Review Inventory**: A record of each examined error-handling location, its reader, its classification, and the justification for any retained tolerance.

## Validation and Delivery Constraints *(mandatory)*

- **VC-001**: Refactoring MUST NOT change what a test validates. Any change
  in pass/fail/skip results MUST be listed and explained. Changes from a
  previously hidden read failure to an explicit failure are intended outcomes
  of this feature.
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
  unless tests are updated in the same change. The intended contract change is
  that failed reads fail explicitly; successful-read contracts remain unchanged.
- **AC-005**: Layer 2 (`core/components/`) MUST remain report-agnostic when
  present. Domain pages compose `Slicer` and supply definitions plus settle;
  `core/` MUST NOT load `data/<report>/` or hardcode fleet filter names.
- **AC-006**: Report pages MUST live in `pages/<report>/`. Report SQL MUST
  live in `db/clients/<report>.py`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100% of verification cases where a required read fails, the dependent validation test fails and does not pass or skip.
- **SC-002**: 100% of explicit read-failure messages identify the failed reader or step, the requested target, and the original cause, enabling a validation engineer to identify the failed read within 2 minutes.
- **SC-003**: 100% of documented optional-interface scenarios continue successfully when the optional element is absent, and 100% of retained optional conditions have a documented justification.
- **SC-004**: 100% of previously successful reads, including genuinely empty values, return the same values under the same conditions.
- **SC-005**: 100% of error-handling locations in dashboard and shared page readers are accounted for in the review inventory, with no unclassified locations remaining.
- **SC-006**: Every changed validation result is listed and explained, and there are zero unexplained regressions across affected dashboards.
- **SC-007**: The fleet smoke suite passes at 100% after changes to shared portal behavior or navigation.
- **SC-008**: Zero files are split, moved, or renamed as part of this feature.

## Assumptions

- The primary users are validation engineers who write and run dashboard tests and maintainers who review those tests.
- The feature applies to all dashboards in the project and to the shared readers they use.
- Although broad error handling is the main reported problem, any error handling that hides a failed assertion read is included, so that changing only the wording of an error handler cannot leave the same defect.
- Existing bounded retries and alternative ways of reading the same value remain useful when they end in either a complete successful read or an explicit failure.
- Callers are changed only as needed to ensure that failures from covered readers reach the validation result.
- Independent database and reference-file reading, and error handling unrelated to assertion-feeding page reads, are outside the primary scope.
- Some previously passing or skipped tests may begin to fail because they expose existing read problems. Those failures will be reported rather than hidden by changing assertions or reference data.
- Existing authentication, dashboard access, and reporting facilities remain in use.

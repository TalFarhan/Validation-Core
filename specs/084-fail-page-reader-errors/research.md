# Research: Explicit Failures in Page Object Readers

## 1. Inventory scope and classification

- **Decision**: Start from [inventory.md](inventory.md), which lists all 833 `except Exception` handlers in `pages/` and `core/`: 737 feed an assertion, 15 concern optional UI, and 81 are cleanup. Nine additional handlers in the shared `browser_session.py` are listed in an appendix.
- **Rationale**: Parsing the syntax tree finds every handler regardless of formatting. Navigation, filtering, and readiness operations are classified as feeding an assertion when they establish the state that a test checks. Ambiguous cases use the same fail-explicitly category.
- **Alternatives considered**: Inventorying only methods named `read_*` would miss helpers that supply those readers. Treating every visibility probe as optional UI would preserve false passes and skips.

## 2. Exception types

- **Decision**: Import `Error as PlaywrightError` and `TimeoutError as PlaywrightTimeoutError` from `playwright.sync_api`. Catch timeouts for waits where only a timeout is expected. Catch `PlaywrightError` for other browser operations, such as a detached element or a failed DOM read. Playwright's public API does not export separate public exceptions for every detached-element case.
- **Rationale**: `PlaywrightTimeoutError` subclasses `PlaywrightError`, so timeout handlers must precede the broader browser handler. Playwright `expect()` assertions raise `AssertionError`; catch that only around the specific expectation, and do not consume an existing contextual failure from a nested reader. Parsing failures use `ValueError`, `TypeError`, or `KeyError` only around the parsing statement and fail immediately with context.
- **Alternatives considered**: Replacing every broad handler with `PlaywrightError` while keeping the old fallback would still hide failures. Catching `Exception` in a new wrapper would continue to hide programming errors.

## 3. Retry behavior

- **Decision**: Use the existing `BasePage.retry_with_backoff(attempt, *, description, timeout_ms=None, recover=None)` for transient, repeatable reads. Add an optional keyword-only `retry_on` argument to that method so migrated readers retry only the specified browser exceptions. Existing callers that omit it retain their current behavior until the shared-core step.
- **Rationale**: The current method retries every `Exception` and raises `LoadTimeoutError`, chained to the last error, when its steps are exhausted. With default settings, the 15,000 ms budget is divided into 3,000, 8,000, and 4,000 ms steps. The method does not sleep between attempts. Without an opt-in filter, parsing errors, assertion failures, and closed-browser errors would also be retried.
- **Details**: With `retry_on`, stop immediately for an error outside that set and for a closed page, using the public `Page.is_closed()` check. Raise a contextual failure preserving the original cause. Record recovery-callback failures in the final diagnostic context instead of silently discarding them. Keep the existing signature compatible.
- **Alternatives considered**: A second retry utility would duplicate shared logic. Retrying every exception through the unchanged method would delay failures and could repeat unsafe actions. Failing every transient read immediately would not use the retry mechanism requested for this feature.

## 4. Retry boundaries and control flow

- **Decision**: Use one retry boundary for a repeatable read. Pass the step timeout to the browser operation, respecting any shorter existing per-operation limit. Reset local collections at the beginning of each attempt. For loops, retry only the individual repeatable browser operation, or retry the complete collection with fresh state.
- **Rationale**: Many existing `try` blocks contain `return`, `continue`, or `break`. A local callback can return the value or a small control signal, which the enclosing function then applies. Retrying both an inner helper and its caller would multiply the waiting time. `LoadTimeoutError` from an inner reader therefore propagates without another retry.
- **Interactions**: Do not blindly repeat clicks, filter toggles, navigation, or authentication actions. Retry the read or readiness check around them. If an interaction itself fails, raise a contextual failure unless an existing documented recovery can safely establish the intended state.
- **Alternatives considered**: Wrapping every handler independently in nested retries could make a single failed dashboard read wait many times the configured timeout.

## 5. Access from shared components and module-level helpers

- **Decision**: Domain page methods call `self.retry_with_backoff`. Add an optional keyword-only `retry_page` to `Chart`, `Slicer`, `VisualTable`, and the affected module-level helpers, and pass the owning page from domain callers. If an existing caller does not pass an owner, lazily construct `BasePage` for the same Playwright page and pass the component's existing timeout explicitly.
- **Rationale**: Shared components currently store a Playwright `Page`, not a `BasePage`. `core/base_page.py` does not import components or domain pages, so components can import `BasePage` without a cycle. Optional arguments preserve existing public constructors.
- **Alternatives considered**: Making every component inherit from `BasePage` would change the architecture. Duplicating retry logic in components would violate the single-source rule.

## 6. Optional UI, alternatives, and cleanup

- **Decision**: Determine optional absence through a successful presence check, such as `count() == 0` or `is_visible() == False`. Document each optional condition next to the code. If an optional spinner is present and does not disappear, fail with context.
- **Alternatives for reading**: Selecting another locator after a successful check that the first candidate is absent remains allowed. A browser error is retried on the same read and fails if retries are exhausted. Existing alternative strategies may be retained only where they are documented, read the same complete value, and end in an explicit failure if none succeeds. Closed-browser errors and parsing errors do not trigger alternatives.
- **Cleanup**: Narrow cleanup handlers and document them. If a primary read failed, preserve that error and attach cleanup diagnostics. If the read succeeded but restoring the report failed, fail rather than leave the next read operating on the wrong view. Diagnostic-only collection may omit extra diagnostic details, provided the original test still fails.
- **Special case**: In `HosenStatusPage._sandbox_text`, the main frame has no frame element. Skip `self.page.main_frame` explicitly before calling `frame_element()`, so this normal condition does not become a failure.
- **Alternatives considered**: Keeping broad suppression for all cleanup could hide a failure to return from a table view and affect subsequent assertions.

## 7. Caller propagation

- **Decision**: Update callers in the same increment as the readers they use. `LoadTimeoutError` inherits from `AssertionError`, so callers catching `AssertionError` can hide exhausted retries.
- **Known callers**:
  - `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `test_screen2_sanity.py`, and `test_screen3_sanity.py`, and the Hosen sanity tests, omit sections when visibility checks return false.
  - `core/components/virtual_grid.py` discards Playwright errors from row readers. This shared caller must propagate errors as soon as the first authorities reader depends on it.
  - `pages/authorities_status/page.py` catches `AssertionError` in `_read_final_grade_trend` and tries other readers.
  - `tests/e2e/test_chart_drilldown.py` and `tests/ui/fleet_dashboard/dashboard_validation.py` can skip or ignore failed drilldown and tooltip reads.
  - `pages/public_inquiries/page.py`, `pages/marsal/page.py`, `pages/status_picture/status_picture_page.py`, and `pages/rescue_capabilities/page.py` contain fallbacks that can replace failed reads.
- **Rationale**: Changing only the inner handler would leave the final test result unchanged.
- **Alternatives considered**: Deferring all caller changes until the end would allow intermediate increments to continue reporting misleading results.

## 8. Baseline and findings

- **Decision**: Save a full baseline before implementation, then compare individual pytest node IDs after every increment using JUnit XML and the existing run manifest. Record newly failing tests in `findings.md` and leave those tests failing.
- **Rationale**: The project already writes HTML, CSV, JUnit XML, screenshots, traces, and `manifest.json` under `result/`. Distinguishing passed, failed, error, and skipped results prevents a skip from being counted as a successful verification.
- **Progression**: A newly exposed failure caused by an actual unreadable value is a finding. After recording it, continue to the next planned increment if the increment's offline verification passes. Do not change assertions, reference data, or skip conditions to restore a previous pass. If the fleet smoke suite fails, record the failed constitutional gate and do not declare the feature complete.
- **Alternatives considered**: Reverting a correct error-handling change because it exposes a dashboard defect would restore the original problem.

## 9. Delivery order and file organization

- **Decision**: Begin implementation with `authorities_status`, followed by `hosen_status`, then `fleet_dashboard`. Continue with the remaining dashboards and finish with shared core readers. Keep all existing files and page-object organization.
- **Rationale**: This follows the requested order. Only the minimal shared changes needed by an earlier dashboard, such as the opt-in retry filter and propagation through `virtual_grid.py`, occur during the first authorities increment.
- **Alternatives considered**: Migrating all shared readers first would reverse the requested starting point. Splitting large page objects is explicitly out of scope.

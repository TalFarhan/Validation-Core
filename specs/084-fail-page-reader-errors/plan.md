# Implementation Plan: Explicit Failures in Page Object Readers

**Branch**: `084-fail-page-reader-errors` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/084-fail-page-reader-errors/spec.md`, plus the planning request to inventory every broad handler, catch specific Playwright exceptions, reuse `BasePage.retry_with_backoff`, start with authorities status, Hosen status, and fleet, and report newly failing tests as findings.

## Summary

Make failed page reads fail validation tests with context. The initial [inventory](inventory.md) classifies all 833 `except Exception` handlers in `pages/` and `core/`: 737 feed an assertion, 15 concern optional UI, and 81 are cleanup.

Implementation starts with authorities status, then Hosen status, then fleet. Transient repeatable reads use the existing `BasePage.retry_with_backoff`; parsing errors fail immediately. Documented optional UI remains tolerated. Newly failing tests are recorded as findings and remain failing. Existing files stay in place.

## Technical Context

**Language/Version**: Python 3.11

**Primary Dependencies**: Playwright 1.60.0 (project requirement: >=1.40), pytest >=8.0

**Storage**: N/A for application data; inventory, baseline, verification, and findings are stored as feature documentation

**Testing**: pytest, offline unit tests with fake browser objects, dashboard sanity and UI tests, end-to-end tests

**Target Platform**: Windows and other environments running the existing browser-based validation suite

**Project Type**: Browser-based dashboard validation framework

**Performance Goals**: Successful reads perform no additional retries. Each failed retryable read uses one bounded retry budget, 15,000 ms by default, without nested multiplication of retry budgets.

**Constraints**: Preserve successful values, assertions, reference data, public interfaces, and existing file organization. Keep `core/` independent of dashboard-specific knowledge.

**Scale/Scope**: 833 broad handlers across 16 files in `pages/` and `core/`, plus 9 separately listed handlers in `browser_session.py`; callers are updated where they suppress reader failures.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Constitution version: 1.4.0.

| Principle | Initial check | Post-design check |
| --- | --- | --- |
| Layered portal | PASS | PASS. Existing inheritance and composition remain unchanged. |
| Zero domain leakage | PASS | PASS. Domain pages supply report-specific context; shared retry and error handling remain generic. |
| Test contract | PASS | PASS. Successful public contracts remain unchanged. Fleet smoke tests run after shared or navigation changes and must pass at 100% before completion. |
| Extract shared only | PASS | PASS. Reuse `BasePage.retry_with_backoff`; add only optional parameters needed to reuse it. |
| Warehouse truth | PASS | PASS. Database access and reference data are unchanged. |
| Observability | PASS | PASS. Existing reports, screenshots, and traces remain; findings link to this evidence. |
| Refactoring preserves validation (VIII) | PASS | PASS. Assertions remain unchanged. Every result change is listed per test and explained. |
| Failed reads (IX, NON-NEGOTIABLE) | PASS | PASS. Required read failures propagate to tests. Only documented optional absence is tolerated. |
| Dashboard-agnostic core (X, NON-NEGOTIABLE) | PASS | PASS. No dashboard-specific terms are added to `core/`. |
| Shared logic and public interfaces (XI) | PASS | PASS. One retry implementation; new cross-module access uses public names. |
| Incremental delivery (XII) | PASS | PASS. Each increment has offline and dashboard verification. Newly exposed failures are recorded separately from implementation regressions. |

## Delivery Steps

Before step 2, reconcile the inventory with the current working tree. Repeat this reconciliation at the start of every increment.

| Step | Scope | Depends on | Verification |
| --- | --- | --- | --- |
| 1 | Review and reconcile [inventory.md](inventory.md); record the full baseline. No behavior changes. | None | Every broad handler in `pages/` and `core/` has one inventory entry; baseline records every collected test. |
| 2 | Authorities status, E001–E092: filters and initial screen readers. Add the backward-compatible retry filter to `BasePage` and fix shared `virtual_grid.py` propagation if these readers depend on it. Update affected callers. | 1 | Offline success, retry, failure, optional UI, and caller tests; authorities Screen 1 tests; fleet smoke tests because shared core changed. |
| 3 | Authorities status, E093–E235: Screen 2 readers, charts, and table extraction. | 2 | Authorities Screen 2 tests and new offline cases; compare results and record findings. |
| 4 | Authorities status, E236–E298: Screen 3 and block-filter readers. | 3 | Authorities Screen 3 tests and affected block tests; compare results and record findings. |
| 5 | Authorities status, E299–E399: remaining screens, grids, and cleanup. | 4 | All authorities sanity and UI tests; all E001–E399 reconciled. |
| 6 | Hosen status, E400–E450: initial screens, filters, and cards. | 5 | Hosen offline cases and corresponding sanity tests; compare results and record findings. |
| 7 | Hosen status, E451–E504: remaining charts, titles, and export tables. | 6 | All Hosen sanity and UI tests; all E400–E504 reconciled. |
| 8 | Fleet, E505–E541: filter reset, charts, and tooltip reading. | 7 | Fleet sanity, tooltip, and smoke tests; compare results and record findings. |
| 9 | Fleet, E542–E593: tooltip cleanup, hierarchy, and drilldown, including test callers. | 8 | Fleet sanity, `tests/ui/fleet_dashboard/`, and fleet end-to-end tests; all E505–E593 reconciled. |
| 10 | Credit consumption, E594–E604. | 9 | Credit consumption sanity and UI tests; optional overlay present and absent. |
| 11 | Marsal, E605–E675. | 10 | Marsal sanity and UI tests and offline reader cases. |
| 12 | Portal page, E676–E712. | 11 | Portal navigation tests and fleet smoke tests. |
| 13 | Public inquiries, E713–E716, including callers that suppress table-read failures. | 12 | Public inquiries sanity, UI, and existing unit tests. |
| 14 | Rescue capabilities, E717–E745. | 13 | Rescue capabilities sanity and UI tests. |
| 15 | Secondary authentication, E746–E757. | 14 | Offline tests for absent and present secondary-auth screens; affected secondary-auth dashboard tests. |
| 16 | Status picture, E758–E786. | 15 | Status picture sanity tests and offline reader cases. |
| 17 | Shared components: chart, slicer, visual, visual table, and remaining virtual-grid handling, E789–E808. | 16 | Component unit tests, all dependent dashboard suites, and fleet smoke tests. |
| 18 | Shared portal, base page, and browser-session appendix: E787–E788, E809–E833, B001–B009. | 17 | Portal and authentication-related tests, retry compatibility tests, and fleet smoke tests. |
| 19 | Final audit and full regression run, including narrower handlers and callers in all page objects. | 18 | Full comparison with baseline; every inventory entry resolved; all new failures listed in `findings.md`. |

If a shared caller suppresses a failure from an earlier dashboard, correct that caller in the earlier increment so the increment is independently safe. Run the fleet smoke suite whenever shared core or navigation changes.

After each increment, record results before moving on. Newly exposed read failures remain failing and are documented as findings. Fix regressions caused by incorrect migration before continuing. A failed fleet smoke gate prevents final completion even if later diagnostic work continues.

## Project Structure

### Documentation (this feature)

```text
specs/084-fail-page-reader-errors/
├── plan.md
├── spec.md
├── inventory.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── reader-errors.md
├── checklists/
│   └── requirements.md
├── baseline.json          # Created during implementation
├── verification.md        # Updated after each implementation step
├── findings.md            # Newly failing tests
└── tasks.md               # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/
├── base_page.py
├── errors.py
├── portal/page.py
└── components/
    ├── chart.py
    ├── slicer.py
    ├── virtual_grid.py
    ├── visual.py
    └── visual_table.py
pages/
├── authorities_status/page.py
├── hosen_status/page.py
├── fleet_dashboard/main_dashboard_page.py
├── credit_consumption/credit_consumption_page.py
├── marsal/page.py
├── portal/portal_page.py
├── public_inquiries/page.py
├── rescue_capabilities/page.py
├── secondary_auth.py
└── status_picture/status_picture_page.py
browser_session.py
tests/
├── unit/test_page_reader_errors.py   # New offline tests
├── sanity/
├── ui/
└── e2e/
```

**Structure Decision**: Edit existing page objects and shared readers in place. Local callbacks needed for retry calls stay inside their existing functions. Do not split, move, or rename existing files.

## Implementation Details

1. **Classify and reconcile**: Use the inventory as the checklist for each increment. In the same file, inspect narrower handlers and callers that can suppress the same failures, as required by FR-002 and FR-007.
2. **Retry transient reads**: Replace suppressed browser errors with calls to `BasePage.retry_with_backoff`. Add an opt-in `retry_on` argument so only specified Playwright errors are retried. See [the contract](contracts/reader-errors.md).
3. **Fail other reads**: Raise contextual `AssertionError` with `from exc` for parsing errors and nonrepeatable operations. Include the page object, reader, step, target, and original cause. Exclude secrets.
4. **Preserve control flow**: When a `try` block returns, continues, or breaks, return the result or control signal from the local retry callback and apply it in the enclosing function. Reset partial collections for each attempt.
5. **Optional UI**: Check for absence directly and document the condition. A spinner that is absent is allowed; a spinner that appears and remains visible fails.
6. **Cleanup**: Narrow cleanup handlers. Preserve the original error when cleanup also fails. If restoring the report fails after a successful read, report that failure because subsequent reads may see the wrong view.
7. **Callers**: Update helpers and tests in the same increment. Pay particular attention to callers catching `AssertionError`, because `LoadTimeoutError` and `ExpandHierarchyUnavailable` inherit from it.
8. **Alternatives**: Keep alternative locators when a successful probe establishes that a candidate is absent. For existing alternative reading strategies, retain only documented alternatives that return the same complete value; if all fail, raise with the collected causes.
9. **Findings**: Compare individual test results after every step. Record newly failing tests, including tests that changed from skipped to failed, in `findings.md`. Do not restore old fallbacks or alter expected data to hide them.

## Rollback

Revert only the increment that introduced an implementation regression, preserving unrelated working-tree changes and the original baseline. Keep the recorded findings for review. A newly exposed dashboard read failure is not, by itself, a reason to roll back explicit error reporting.

## Complexity Tracking

No constitution violations are planned.

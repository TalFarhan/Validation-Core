# Implementation Plan: Split Authorities Status Dashboard by Screen

**Branch**: `086-split-authorities-status-screens` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/086-split-authorities-status-screens/spec.md`, plus the planning request to create one class per screen, a common module, and a thin facade; extract long JavaScript; map every method before moving code; and move and test one screen per step.

## Summary

Split the 13,264-line Authorities Status module into `common.py` and `screen1.py` through `screen7.py`, with one class in each module. Keep `pages/authorities_status/page.py` as a thin `AuthoritiesStatusPage` facade that combines these classes and preserves the existing API. Extract long embedded JavaScript into separate files. The complete pre-move mapping is in [method-mapping.md](method-mapping.md). Move common behavior first, then move one screen per step and run its existing tests after each move.

## Technical Context

**Language/Version**: Python 3.11; embedded JavaScript executed in the browser

**Primary Dependencies**: Playwright >=1.40, pytest >=8.0; Python standard library `pathlib` and `functools`

**Storage**: No application data changes. JavaScript assets are stored as UTF-8 files beside the dashboard modules.

**Testing**: Existing pytest unit tests, Authorities Status sanity and UI tests, and fleet smoke tests

**Target Platform**: Windows and Linux environments running the existing browser-based validation suite

**Project Type**: Browser-based dashboard validation framework

**Performance Goals**: No additional browser operations, waits, or retries. Load each JavaScript asset once at module import and reuse the cached content.

**Constraints**: Preserve existing behavior, public API, private instance methods used by tests, error handling, and test results. Add no validation checks. Keep all dashboard-specific code within `pages/authorities_status/`.

**Scale/Scope**: Seven screens; 365 methods, 22 module-level functions, 19 other definitions, and 73 long JavaScript occurrences extracted into 72 files

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Constitution version: 1.4.0.

| Principle | Initial check | Post-design check |
| --- | --- | --- |
| Layered portal | PASS | PASS. `AuthoritiesStatusCommon` inherits `ReportShell`; every screen and the facade reuse it. |
| Zero domain leakage | PASS | PASS. All new modules and JavaScript assets remain under `pages/authorities_status/`. |
| Test contract | PASS | PASS. The facade preserves the existing API. Fleet smoke tests verify navigation-related migrations. |
| Extract shared only | PASS | PASS. Common contains existing shared Authorities Status behavior; no new generic abstractions are added. |
| Warehouse truth | PASS | PASS. Database access and golden data are unchanged. |
| Observability | PASS | PASS. Existing logs, reports, screenshots, traces, and error messages are preserved. |
| Refactoring preserves validation (VIII) | PASS | PASS. Each step compares individual test results with the working-tree baseline. |
| Failed reads (IX, NON-NEGOTIABLE) | PASS | PASS. Existing read and error paths move unchanged. Missing JavaScript assets raise an error. |
| Dashboard-agnostic core (X, NON-NEGOTIABLE) | PASS | PASS. No changes to `core/`. |
| Shared logic and public interfaces (XI) | PASS | PASS. Each definition has one owner. Cross-module imports use public names; existing instance method names remain available for test compatibility. |
| Incremental delivery (XII) | PASS | PASS. Common extraction and seven separate screen migrations each have verification. |

## Delivery Steps

| Step | Scope | Depends on | Verification |
| --- | --- | --- | --- |
| 1 | Confirm [method-mapping.md](method-mapping.md) against the current working tree. Save the baseline source and existing test results. Move no code. | None | All 406 original definitions have exactly one target; baseline results are recorded. If the source changed, update the mapping before proceeding. |
| 2 | Create `common.py`, move all definitions mapped to common, add the JavaScript loader, and extract common JavaScript. Make the original class inherit from `AuthoritiesStatusCommon`. | 1 | All seven Authorities Status sanity suites, Authorities Status UI smoke, related unit tests, and fleet smoke tests. |
| 3 | Move Screen 1 and its JavaScript to `screen1.py`; add `AuthoritiesStatusScreen1` to the facade. | 2 | `test_screen1_sanity.py`, Authorities Status UI smoke, related unit tests, fleet smoke tests. |
| 4 | Move Screen 2 and its JavaScript to `screen2.py`; add `AuthoritiesStatusScreen2` to the facade. | 3 | `test_screen2_sanity.py`, Authorities Status UI smoke, related unit tests, fleet smoke tests. |
| 5 | Move Screen 3 and its JavaScript to `screen3.py`, including the shared attribute-cleanup script; add `AuthoritiesStatusScreen3` to the facade. | 4 | `test_screen3_sanity.py`, Authorities Status UI smoke, related unit tests, fleet smoke tests. |
| 6 | Move Screen 4 to `screen4.py`; add `AuthoritiesStatusScreen4` to the facade. | 5 | `test_screen4_sanity.py`, Authorities Status UI smoke, related unit tests, fleet smoke tests. |
| 7 | Move Screen 5 and its JavaScript to `screen5.py`; add `AuthoritiesStatusScreen5` to the facade. | 6 | `test_screen5_sanity.py`, Authorities Status UI smoke, related unit tests, fleet smoke tests. |
| 8 | Move Screen 6 and its JavaScript to `screen6.py`, reusing the shared attribute-cleanup script; add `AuthoritiesStatusScreen6` to the facade. | 7 | `test_screen6_sanity.py`, Authorities Status UI smoke, related unit tests, fleet smoke tests. |
| 9 | Move Screen 7 and its JavaScript to `screen7.py`; add `AuthoritiesStatusScreen7` to the facade. | 8 | `test_screen7_sanity.py`, Authorities Status UI smoke, related unit tests, fleet smoke tests. |
| 10 | Remove unused imports from the facade, update maintainer documentation, and run final regression. | 9 | Full comparison with baseline, mapping and JavaScript review, fleet smoke tests at 100%. |

Each migration step removes the moved definitions from their previous location in the same step. Unmoved screen definitions remain directly on `AuthoritiesStatusPage` until their turn. During the transition, the facade inherits the already extracted screen classes and `AuthoritiesStatusCommon`; after the last screen, the direct common base can be removed because every screen inherits it.

Redirect existing unit-test patches in the same step that moves the code they patch. Record verification before starting the next step. If a regression occurs, restore the snapshot taken before that step while preserving unrelated changes.

## Project Structure

### Documentation (this feature)

```text
specs/086-split-authorities-status-screens/
├── plan.md
├── spec.md
├── research.md
├── method-mapping.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── authorities-page.md
├── checklists/
│   └── requirements.md
├── baseline.json          # Created during implementation
├── verification.md        # Updated after each delivery step
└── tasks.md               # Created by /speckit-tasks
```

### Source Code (repository root)

```text
pages/authorities_status/
├── page.py                # Thin AuthoritiesStatusPage facade
├── common.py              # AuthoritiesStatusCommon and shared helpers
├── screen1.py             # AuthoritiesStatusScreen1
├── screen2.py             # AuthoritiesStatusScreen2
├── screen3.py             # AuthoritiesStatusScreen3
├── screen4.py             # AuthoritiesStatusScreen4
├── screen5.py             # AuthoritiesStatusScreen5
├── screen6.py             # AuthoritiesStatusScreen6
├── screen7.py             # AuthoritiesStatusScreen7
└── js/
    ├── common/
    ├── screen1/
    ├── screen2/
    ├── screen3/
    ├── screen5/
    ├── screen6/
    └── screen7/

tests/
├── sanity/authorities_status_dashboard/   # Existing tests, unchanged
├── ui/authorities_status_dashboard/       # Existing tests, unchanged
├── ui/fleet_dashboard/                    # Existing regression gate
└── unit/
    ├── test_page_reader_errors.py         # Redirect patches only if needed
    ├── test_shared_powerbi_actions.py     # Redirect patches only if needed
    └── test_core_public_imports.py

docs/
├── HANDOVER.md
├── PROJECT_GUIDE.md
└── COVERAGE_CATALOG.md
```

**Structure Decision**: Keep the original facade path so existing imports continue to work. Place all screen-specific and shared dashboard behavior within `pages/authorities_status/`. Screen 4 has no long embedded JavaScript, so it needs no JavaScript directory.

## Migration Details

1. Move source definitions verbatim, including comments and nested functions, except for the public helper renames and JavaScript replacements documented in the mapping.
2. Give each new module only the imports it uses, retaining `from __future__ import annotations`.
3. Rename only the module-level definitions identified for cross-module use. Rename Python identifiers without changing strings, JavaScript, or unrelated local variables.
4. Preserve existing error-message text, including references to `AuthoritiesStatusPage`.
5. Write JavaScript files from the decoded Python string values. Do not dedent or otherwise rewrite their content.
6. Update `docs/HANDOVER.md`, `docs/PROJECT_GUIDE.md`, and `docs/COVERAGE_CATALOG.md` where they describe the location of Authorities Status behavior.

## Complexity Tracking

No constitution violations are planned.

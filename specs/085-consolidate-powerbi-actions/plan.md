# Implementation Plan: Consolidate Generic Power BI Actions

**Branch**: `085-consolidate-powerbi-actions` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/085-consolidate-powerbi-actions/spec.md`, plus the planning request to compare existing implementations, put page-level actions in `ReportShell`, put widget logic in `core/components`, expose a public API in `virtual_grid`, and deliver one helper per step.

## Summary

Consolidate visual container lookup, overlay dismissal, input filling, KPI reading, and secondary authentication into one implementation each. The [comparison](comparison.md) documents the existing implementations and their differences. `ReportShell` owns page-level overlay dismissal and secondary authentication dispatch; `core/components/` owns widget logic. `virtual_grid.py` exposes public scrolling and paint-wait functions for authorities status. Each delivery step migrates one helper and all of its callers, preserving baseline test results.

## Technical Context

**Language/Version**: Python 3.11

**Primary Dependencies**: Playwright >=1.40, pytest >=8.0; Python standard library `ast` and `dataclasses`

**Storage**: N/A for application data; comparison, baseline, and verification records are feature documentation

**Testing**: pytest, offline unit tests with fake browser objects, dashboard sanity and UI tests, end-to-end tests

**Target Platform**: Windows and other environments running the existing browser-based validation suite

**Project Type**: Browser-based dashboard validation framework

**Performance Goals**: No additional browser waits, probes, or nested retries compared with the original actions

**Constraints**: Preserve existing test results, assertions, public interfaces, authentication requirements, and test evidence. Keep `core/` independent of dashboard-specific knowledge.

**Scale/Scope**: Five shared actions across `pages/` and `core/`, plus two private functions imported by authorities status

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Constitution version: 1.4.0.

| Principle | Initial check | Post-design check |
| --- | --- | --- |
| Layered portal | PASS | PASS. Report pages continue to inherit `ReportShell`; widget components remain composed. |
| Zero domain leakage | PASS | PASS. Pages supply all dashboard-specific titles, labels, and predicates. |
| Test contract | PASS | PASS. Existing public contracts remain; fleet smoke tests run after every shared change. |
| Extract shared only | PASS with documented extension | PASS with documented extension. The user explicitly requested page-level actions in `ReportShell`. The ArcGIS flow remains in `pages/secondary_auth.py`. See Complexity Tracking. |
| Warehouse truth | PASS | PASS. Database access and reference data are unchanged. |
| Observability | PASS | PASS. Existing reports, KPI logs, screenshots, and traces remain. |
| Refactoring preserves validation (VIII) | PASS | PASS. Every step compares individual results with a new baseline. |
| Failed reads (IX, NON-NEGOTIABLE) | PASS | PASS. Existing read failures continue to propagate. No new fallback hides a failed read. |
| Dashboard-agnostic core (X, NON-NEGOTIABLE) | PASS | PASS. Options describe generic behavior only. |
| Shared logic and public interfaces (XI) | PASS | PASS. One implementation per action; public virtual grid API; automated private-import check. |
| Incremental delivery (XII) | PASS | PASS. One helper per verified step. |

## Delivery Steps

| Step | Scope | Depends on | Verification |
| --- | --- | --- | --- |
| 1 | Reconcile the comparison and record the baseline. No behavior changes. | None | Every existing test has a baseline result; comparison matches the working tree. |
| 2 | Public virtual grid API: expose `scroll_grid` and `wait_for_grid_paint`; migrate authorities status and add the private-import check. | 1 | Grid unit tests, private-import test, authorities sanity and UI tests, fleet smoke tests. |
| 3 | Overlay dismissal in `ReportShell`; migrate all generic overlay callers, including `VisualTable` and `Slicer`. | 2 | Overlay characterization tests, affected dashboard suites, fleet smoke tests. |
| 4 | Input filling in `core/components/input.py`; migrate all generic input callers. | 3 | Input characterization tests, affected dashboard suites, fleet smoke tests. |
| 5 | Visual container lookup in `core/components/visual.py`; migrate dashboard lookups and `Chart`. | 4 | Visual characterization tests, affected dashboard suites, fleet smoke tests. |
| 6 | KPI reading in `core/components/kpi.py`; migrate dashboard readers and the base page reader. | 5 | KPI characterization tests, failed-read tests, affected dashboard suites, fleet smoke tests. |
| 7 | Secondary authentication dispatch in `ReportShell`; migrate the four gated dashboards. | 6 | Offline authentication tests, four gated dashboard suites, power outages and portal tests, fleet smoke tests. |
| 8 | Final audit and full regression run. No additional helper. | 7 | Full comparison with baseline; all inventory entries resolved; zero private core imports from pages; fleet smoke tests at 100%. |

Before each migration step, reconcile the relevant comparison entries and capture characterization results. After each step, record verification before starting the next step. If a regression occurs, revert only that step while preserving unrelated working-tree changes.

## Project Structure

### Documentation (this feature)

```text
specs/085-consolidate-powerbi-actions/
├── plan.md
├── spec.md
├── comparison.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── shared-actions.md
├── checklists/
│   └── requirements.md
├── baseline.json          # Created during implementation
├── verification.md        # Updated after each delivery step
└── tasks.md               # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/
├── base_page.py
├── portal/
│   └── page.py
└── components/
    ├── visual.py
    ├── input.py           # New shared input action
    ├── kpi.py
    ├── chart.py
    ├── slicer.py
    ├── visual_table.py
    └── virtual_grid.py
pages/
├── alerts_analysis/population_page.py
├── authorities_status/page.py
├── credit_consumption/credit_consumption_page.py
├── fleet_dashboard/main_dashboard_page.py
├── hosen_status/page.py
├── marsal/page.py
├── public_inquiries/page.py
├── rescue_capabilities/page.py
├── status_picture/status_picture_page.py
├── portal/portal_page.py
├── secondary_auth.py
├── mass_events/page.py
├── life_saving_guidelines/page.py
├── maya_system/page.py
└── public_shelters/page.py
tests/
├── unit/
│   ├── test_shared_powerbi_actions.py   # New
│   └── test_core_public_imports.py      # New
├── sanity/
├── ui/
└── e2e/
```

**Structure Decision**: Extend existing shared modules and add only `core/components/input.py`, because no existing component owns generic input filling. Dashboard pages remain in their current files.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
| --- | --- | --- |
| Principle VII limits Layer 0 extraction to login, catalog search, iframe waiting, visual-loading timeouts, and last-refresh verification. This plan adds generic overlay dismissal and generic secondary authentication dispatch to `ReportShell`. | The planning request explicitly directs page-level actions into `ReportShell`. Both actions affect the whole report and remain dashboard-agnostic. | Putting these page-level actions in widget components would contradict the requested placement. Moving the ArcGIS flow itself into `core/` would violate the explicit secondary authentication rule, so only generic dispatch is added. |

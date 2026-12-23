# Implementation Plan: Screen 1 Filter Read After Date, Screen 7 Show as a Table

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `080-authorities-filter-read-screen7-table`) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/080-authorities-filter-read-screen7-table/spec.md`, plus the `/speckit-plan` request to fix Screen 1 filter ordering and Screen 7 Power BI table stability. Evidence is run `result/runs/20261223_095449`.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`. Planning does not edit product code. Implementation waits for approval.

`.specify/feature.json` was pinned to `specs/079-authorities-run-094125-failures`. That slice is the earlier run `20261222_094125`. This command's input is run `result/runs/20261223_095449`. Planning created `specs/080-authorities-filter-read-screen7-table/` and repointed `feature.json` here. Spec 079 is not edited. Planning does not switch the git checkout.

## Summary

Screen 1 fails because `read_screen_1_metrics` returns empty district or sub-district labels after the Haifa view is already painted. The working-tree test already applies district, then sub-district, then the date last. The remaining work is to wait until those live labels return after the date refresh, and to read district and sub-district before the date.

Screen 7 fails on the alerts tab. The painted table under the chart does not expose `מתחילת המלחמה`, so the reader opens Show as a table. Right-clicking the chart plot opens a hierarchy menu. `finally` then raises a `חזרה לדוח` error and hides the menu miss. Screen 7 passed seven minutes earlier in run `20261223_094703`.

`core/` is not edited. The golden file is not edited in this slice. Screens 2 and 3 keep date-first apply because they currently pass and do not show the empty-filter read.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API already used by `AuthoritiesStatusPage`. No new package.

**Primary Dependencies**: Existing `select_screen_1_filter`, `wait_for_screen_1_idle`, `_live_filter_labels`, `read_screen_1_metrics`, `_read_tab_section`, `_open_show_as_table`, `_open_tab_chart`, `_back_to_report`, and `_grid_matches_distinctive` on `pages/authorities_status/page.py`. Layer 2 is composed and not edited.

**Storage**: `data/reshuyot/db_sanity.yaml` stays unchanged in this slice. There is no `db/clients/` module for authorities today.

**Testing**:

- Targeted live, when a portal session is available:
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v`
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`
- Regression gate: the full authorities suite:
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v`
- Existing unit, because shared visual helpers stay on the call path even though they are not edited: `.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`
- Constitution III applies to this slice only if `core/` or a navigation surface in Layer 0 changes. The design leaves `core/` unchanged, so fleet smoke is not a required gate. If an implementation edit touches `core/`, `pytest tests/ui/fleet_dashboard/` becomes required and must pass at 100%.
- A live portal or report-ready timeout stays a load failure.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing session fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. `core/` is not edited.

**Performance Goals**: Screen 1 filter-label wait stays inside the existing page timeout. Screen 7 alerts read stays inside the existing page timeout. No `networkidle`. No change to `DEFAULT_TIMEOUT` or `LOAD_TIMEOUT_MS`.

**Constraints**:

- Keep changes on the authorities report. Do not alter shared defaults or selectors in `core/`.
- Do not add `בחירת מחוז`, `בחירת נפה`, `הצג כטבלה`, `חזרה לדוח`, or `התרעות` to `core/`.
- Do not return empty Screen 1 filter labels while the live controls still paint the selected values.
- Do not read the Screen 7 `סה"כ אירועים` grid as `מתחילת_המלחמה`.
- Do not treat a hierarchy-only menu as Show as a table.
- Do not let `_back_to_report` replace a Screen 7 menu miss.
- Do not reorder Screens 2–7 apply helpers in this slice.
- Do not edit `data/reshuyot/db_sanity.yaml`.
- Comments inside edited functions stay English.
- Do not switch git branches.
- Planning does not edit product code.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT after approval | Screen 1 waits for live filter labels after the date and reads those labels before the date. Screen 7 alerts reads a measure grid when present, recovers from a hierarchy menu, and keeps a menu miss. |
| `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` | EDIT after approval if needed | Keep date last. Wait for live labels after the date if the page method alone cannot satisfy the contract. |
| `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` | NONE | Date-first apply currently passes. |
| `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` | NONE | Date-first apply currently passes. |
| `tests/sanity/authorities_status_dashboard/yaml_screen.py` | NONE | Screens 4–7 keep `apply_block_filters`. |
| `core/` | NONE | Shared portal and slicer helpers stay. |
| `data/reshuyot/db_sanity.yaml` | NONE | Golden labels and alerts rows stay. |
| `specs/079-authorities-run-094125-failures/` | NONE | Prior authorities plan stays. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. Login, catalog, iframe, and report-ready behavior stay on `ReportShell`. This slice edits the authorities page after approval.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `בחירת מחוז`, `בחירת נפה`, `הצג כטבלה`, `חזרה לדוח`, and `התרעות` stay on the domain page. `core/` gains no label.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `read_screen_1_metrics` and `read_screen_7_metrics` keep their names and return shapes. Screens 2 and 3 stay a regression gate for apply order. Fleet smoke is required if `core/` changes; this design does not change it.
- **Page object discipline (IV)**: PASS. Tests do not gain locators. Filter and table-menu locators stay on `AuthoritiesStatusPage`.
- **Warehouse as source of truth (V)**: PASS. Authorities sanity still compares UI to YAML. This slice does not change golden values and does not put business SQL in `core/` or the page object.
- **Observability (VI)**: PASS. Screenshot and trace hooks stay. A Screen 1 label miss fails with the shown labels. A Screen 7 menu miss keeps the open-menu items.
- **Extract shared behavior only (VII)**: PASS. No second report needs this Screen 1 SmartFilter chip read or the Screen 7 alerts chart menu. The page reuses its own filter and Show-as-a-table helpers.

**Post-design re-check**: PASS. Screen 1 apply stays district, then sub-district, then date. The read waits for live labels and returns district and sub-district before the date. Screen 7 reads a distinctive-header grid when it is present, retries Show as a table from the visual header after a hierarchy menu, and keeps the original menu error. Screens 2–7 apply order stays. Shared readers in `core/` are not edited. The Hebrew strings stay on the report. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/080-authorities-filter-read-screen7-table/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── screen1-filter-apply-read.md
│   ├── screen7-show-as-table.md
│   └── other-screens-filter-order.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT after approval:
  #   Screen 1 wait for live district/sub-district labels after date
  #   read_screen_1_metrics reads filters before date
  #   Screen 7 alerts measure-grid wait
  #   _open_show_as_table recovers from hierarchy-only menus
  #   _back_to_report does not replace a menu miss
tests/sanity/authorities_status_dashboard/test_screen1_sanity.py
  # EDIT after approval if the page wait is not enough
core/
  # NONE
data/reshuyot/db_sanity.yaml
  # NONE
```

**Structure Decision**: Validation Core already has Screen 1 SmartFilter chip reads, date apply, and Screen 7 Show-as-a-table helpers. This slice stays on `pages/authorities_status/page.py`, with a Screen 1 test wait only if needed. Fleet, public inquiries, Hosen, and alerts keep their current helpers.

## Implementation sequence after approval

1. Inventory run `20261223_095449` without editing. Confirm Screen 1 `district=""`, painted `מחוז חיפה` / `נפת גדור`, Screen 7 hierarchy menu, and the `finally` `חזרה לדוח` error.
2. Keep Screen 1 apply order: district, remaining non-date filters, date last. After the date, wait until live district and sub-district labels are present.
3. Change `read_screen_1_metrics` to read district and sub-district before the date. Do not return empty labels while those controls still paint the selected values.
4. On Screen 7 alerts, after `מתחילת המלחמה`, wait for a grid whose headers include that measure and read it when present.
5. Stabilize `_open_show_as_table` so a hierarchy-only menu is dismissed and the visual header or more-options path is tried.
6. Stabilize `_back_to_report` so a menu miss dismisses leftover menus and keeps the original error. A real Show-as-a-table open still returns with `חזרה לדוח`.
7. Leave Screens 2–7 apply order unchanged.
8. Run the unit helpers, then Screen 1, Screen 7, Screens 2 and 3, then the full authorities suite.

## Complexity Tracking

No constitution violation. Shared `core/` helpers stay unchanged. The Screen 7 helper edits stay on the authorities page and must keep Screens 1–6 callers working.

## Traceability

| Spec item | Plan coverage |
|---|---|
| US1, FR-001, FR-002, FR-003, SC-001 | Screen 1 apply stays date last. Live labels are waited after the date. |
| US1, FR-004, FR-005, SC-001 | `read_screen_1_metrics` reads filters before the date and does not return empty painted labels. |
| US2, FR-007, FR-008, SC-002 | Alerts measure grid is preferred. Hierarchy menus retry from the visual header. |
| US2, FR-009, FR-010, SC-002 | `_back_to_report` keeps a menu miss and still leaves a real table view. |
| US3, FR-006, SC-003 | Screens 2–7 apply order stays. |
| FR-011, FR-012, SC-004, SC-005 | Golden file and `core/` stay unchanged. |
| SC-006 | Screen 1 and Screen 7 are the live gate, then the full suite. |

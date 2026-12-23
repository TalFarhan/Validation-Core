# Implementation Plan: Marsal Dependent Filter Settle

**Branch**: `test/marsel` (planning does not switch the checkout; spec directory `078-marsal-filter-settle`) | **Date**: 2026-12-22 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/078-marsal-filter-settle/spec.md`, plus the `/speckit-plan` request to wait for the dependent Marsal slicer after district select, retry the dropdown bind, and dismiss the Power BI toolbar.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`. Planning does not edit product code.

`.specify/feature.json` was pinned to `specs/077-public-inquiries-feedback-date-range`. That slice already has a plan. This command's input is the Marsal `sub_district` missing-anchor failure from run `result/runs/20261222_092553`. Planning created `specs/078-marsal-filter-settle/` and repointed `feature.json` here. Spec 077 and spec 073 are not edited. Planning does not switch the git checkout.

## Summary

`test_marsal_dashboard_matches_golden` applies the golden dates and district `מחוז דן`, then calls `_slicer_for` for `sub_district`. `_filter_dropdown_name` runs once. During the dependent refresh the `נפה` dropdown can be unpaired, the lookup returns `""`, and `_slicer_for` raises `dashboard.right_sidebar.filters[sub_district]: העוגן לא נמצא ולכן הבלוק לא נבדק`. `wait_for_dashboard_idle` only hides the spinner and checks the report title. The failure screenshot already shows `נפה` = `הכל`, and the Power BI toolbar covering the district row because hover stayed on the visual.

This pass keeps spec 073's live `aria-label` lookup and keeps `Slicer.select`. Before each filter bind, the page waits until that YAML label and its dropdown are visible and actionable. `_filter_dropdown_name` and `_slicer_for` retry until `self.timeout` and keep the last error. After `Slicer.select`, apply closes the dropdown, moves the mouse to a neutral point off the visual, and waits for idle.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API already used by `MarsalPage`. No new package.

**Primary Dependencies**: Existing `_filter_dropdown_name`, `_slicer_for`, `apply_dashboard_filters`, `wait_for_dashboard_idle`, `_read_filter_values`, and `Slicer.select`. Standard-library `time` for the deadline loop. `page.mouse.move` for the pointer dismiss.

**Storage**: N/A. `data/marsel/db_sanity.yaml` is not edited. No SQL.

**Testing**:

- Gate: `.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/ -m sanity -v`
- Repeat the same command to confirm the cascade wait is stable.
- Marker `sanity`. The folder currently contains `test_marsal_dashboard_matches_golden`.
- Pass means the run gets past `dashboard.right_sidebar.filters[sub_district]` and the golden comparison finishes.
- A missing caption or dropdown after the page timeout still fails as `dashboard.right_sidebar.filters[<id>]: העוגן לא נמצא ולכן הבלוק לא נבדק`.
- Constitution III applies only if `core/` or a navigation surface changes. The design leaves both unchanged, so fleet smoke is not a required gate.
- A live portal or report-ready timeout stays a load failure.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `marsal_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/marsal/page.py`. Layer 2 `Slicer` is called, not edited.

**Performance Goals**: Next-filter wait and lookup retry finish inside `self.timeout` (`DEFAULT_TIMEOUT`, currently 15000 ms unless overridden). Success returns as soon as the dropdown is pairable. No `networkidle`. No change to `DEFAULT_TIMEOUT` or `LOAD_TIMEOUT_MS`. No single long sleep.

**Constraints**:

- Edit only `pages/marsal/page.py`.
- Keep the dynamic dropdown `aria-label` as the `Slicer` anchor. Do not hardcode field names or slicer captions.
- Do not modify `data/marsel/db_sanity.yaml`.
- Do not edit `core/`. `Slicer.select` remains the click path.
- Do not replace the Hebrew missing-anchor message with `LoadTimeoutError`.
- Do not treat `wait_for_dashboard_idle` as proof that the next filter has settled.
- Comments inside edited functions stay English.
- Do not switch git branches.
- Planning does not edit product code.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/marsal/page.py` | EDIT | Wait for the next filter, retry lookup and bind, dismiss the toolbar after select. |
| `tests/sanity/marsal_dashboard/` | NONE | The test already calls `apply_dashboard_filters` and compares the dashboard. |
| `data/marsel/db_sanity.yaml` | NONE | Filter labels and values stay. |
| `core/` | NONE | Shared slicer click path stays. |
| `specs/073-marsal-filter-dropdown/` | NONE | Caption-to-dropdown lookup stays. |
| `specs/077-public-inquiries-feedback-date-range/` | NONE | Prior pinned plan stays. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `MarsalPage` subclasses `ReportShell` and composes `Slicer`. Login, catalog search, iframe wait, and last-refresh stay on Layer 0. Dropdown clicks stay on `Slicer.select`. The page adds settle, lookup retry, and pointer dismissal. It does not copy a second click-and-retry select sequence.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. Filter captions stay in the YAML and are passed into the page. Live `aria-label` values are read from the dropdown.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `navigate`, `apply_dashboard_filters`, `wait_for_dashboard_idle`, and `read_dashboard` keep their contracts. The Marsal sanity suite is the gate. Fleet smoke is not required because `core/` and fleet navigation stay unchanged.
- **Page object discipline (IV)**: PASS. The test still calls the page. Locators and waits stay on `MarsalPage`.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/marsel/db_sanity.yaml`. No business SQL is added.
- **Observability (VI)**: PASS. Screenshot and trace hooks stay. A bind that still fails after the deadline raises the existing anchor and keeps the last error as the cause.
- **Extract shared behavior only (VII)**: PASS. Cascade settle for this report's sidebar stays on `MarsalPage`. A Layer 2 change would alter every slicer caller.

**Post-design re-check**: PASS. The design edits `pages/marsal/page.py` only. The next filter is identified by the YAML `label` already in the loop. Retry uses the page timeout and keeps the last error. After select, Escape, a corner mouse move, and idle dismiss the toolbar. The golden file, the test, `core/`, spec 073, and spec 077 stay. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/078-marsal-filter-settle/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── filter-settle.md
│   └── slicer-bind-retry.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/marsal/page.py
  # EDIT: apply_dashboard_filters waits until the current filter
  #       caption and dropdown are actionable before _slicer_for
  #       _filter_dropdown_name retries until self.timeout
  #       _slicer_for retries the live-name bind and keeps the last error
  #       after Slicer.select: Escape, mouse off the visual, idle
core/components/slicer.py
  # NONE — Slicer.select keeps clicking combobox and option by role_name
data/marsel/db_sanity.yaml
  # NONE
tests/sanity/marsal_dashboard/
  # NONE
```

**Structure Decision**: Validation Core domain page. The Marsal page owns this report's cascade settle, lookup retry, and pointer dismissal. Layer 2 `Slicer` receives an opaque accessible name. The golden file stays Layer 3 under `data/marsel/`.

## Complexity Tracking

No constitution violation. The page already composes `Slicer`. This slice changes when the page binds and how it retries a miss. A Layer 2 helper that waited for the next Marsal filter would put report settle rules in `core/`.

## Implementation slices

Dependencies run downward. `tasks.md` remains the task list.

### Slice 1 — Audit confirmation

**Objective**: Implementation starts from the call flow already recorded here.

**Areas**: `pages/marsal/page.py`, `tests/sanity/marsal_dashboard/test_dashboard_sanity.py`, run `result/runs/20261222_092553`.

**Findings to keep**:

1. Apply writes the date range, then walks `right_sidebar.filters`.
2. After district select, apply presses Escape and calls `wait_for_dashboard_idle`.
3. Idle waits for spinner hide and the `מרס"ל` ready locator only.
4. `_filter_dropdown_name` is a single pass and returns `""` on a miss.
5. `_slicer_for` raises the filter anchor immediately when that name is empty.
6. The failure screenshot shows `נפה` = `הכל` and the toolbar covering district.

**Exit**: No product edit in this slice. The implementer re-reads those functions before changing them.

### Slice 2 — Lookup and bind retry

**Objective**: A transient empty lookup during cascade does not fail the filter.

**Areas**: `pages/marsal/page.py`. See `contracts/slicer-bind-retry.md`.

**Changes**:

1. Add `import time` if the deadline loop needs it.
2. Make `_filter_dropdown_name` repeat the existing walk until a live name is found or `self.timeout` ends. Poll briefly. Record the last miss.
3. Make `_slicer_for` retry that lookup until the deadline. On success, build `Slicer` with the live `aria-label`. On failure, raise the existing anchor and chain the last error.
4. Keep `_read_filter_values` on `_slicer_for`, so reads get the same retry.
5. Do not use `retry_with_backoff`. Do not pass the Hebrew label to `Slicer`.

**Exit**: A source read shows both helpers retry within `self.timeout`, and a final miss still raises the Hebrew anchor.

### Slice 3 — Next-filter settle and toolbar dismiss

**Objective**: After district select, the next filter is bound only when it is actionable, and the pointer is off the visual.

**Areas**: `pages/marsal/page.py`. See `contracts/filter-settle.md`.

**Changes**:

1. Before `_slicer_for` in `apply_dashboard_filters`, wait until the current YAML `label` and its dropdown are visible and actionable, within `self.timeout`.
2. After `Slicer.select`, press Escape, `page.mouse.move` to a neutral point off the visual such as `(8, 8)`, then `wait_for_dashboard_idle`.
3. Keep the skip when the shown text already contains `selected_value`.
4. Do not hardcode `נפה` or `מחוז`. Do not edit `Slicer.select`.

**Exit**: Apply waits for the current filter before bind. After a select, the dropdown is closed and the pointer is off the visual.

### Slice 4 — Gates

**Objective**: The live Marsal sanity suite passes twice.

**Exit**:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/ -m sanity -v
.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/ -m sanity -v
```

A live load timeout stops the slice as an environment result. A `sub_district` missing-anchor failure after district is applied is a code failure. Do not answer that failure by editing the golden file or by changing `core/`.

## Verification

| Requirement | Check |
|---|---|
| US1, FR-001, SC-001 | Apply waits for the current filter label and dropdown before `_slicer_for`. The sanity run gets past `sub_district`. |
| US2, FR-002, FR-003, SC-003 | Both helpers retry until `self.timeout`. A final miss raises the existing anchor and keeps the last error. |
| US3, FR-004, SC-005 | After `Slicer.select`, Escape, mouse off the visual, and idle. |
| US4, FR-005, FR-006, FR-007, SC-004 | Diff is only `pages/marsal/page.py`. Live `aria-label` stays the `Slicer` anchor. YAML and `core/` unchanged. |
| SC-002 | The same sanity command is run a second time and passes. |

## Risks

| Risk | What fails | Mitigation |
|---|---|---|
| Dependent dropdown stays unpaired past `DEFAULT_TIMEOUT` | Apply raises the filter anchor. | Retry uses the full page timeout. A real miss still fails with the existing message and last error. |
| Toolbar still covers the next caption | Lookup can miss even after idle. | After select, close the list and move the pointer to a corner off the visual. |
| Retry changes `_read_filter_values` timing | A later read waits longer on a missing filter. | The same deadline applies. A missing filter still ends as an empty displayed value in the current `try`/`except`. |
| Implementation edits `core/` | Other dashboards can change. | Design leaves `core/` untouched. A `core/` edit makes fleet smoke required. |
| Hardcoded `נפה` wait | Later filters or a caption change would miss. | Wait on the YAML `label` already in the loop. |

**Compatibility**: No migration. Filter ids, Hebrew labels, and the missing-anchor text stay. Other dashboards keep their own page objects.

**Rollback**: Revert `pages/marsal/page.py`. `core/` and the golden file need no rollback because they are not edited. Spec 073 and spec 077 artifacts stay.

**Rollout**: Lookup retry lands first so a transient miss can recover. The next-filter wait and pointer dismiss land next. The sanity suite runs, then runs again. The suite is opt-in by path.

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No `update-agent-context` script is present under `.specify/scripts/`. The marker edit is the update this command defines.

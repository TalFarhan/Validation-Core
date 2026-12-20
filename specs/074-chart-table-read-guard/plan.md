# Implementation Plan: Chart Show-as-a-Table Read Guard

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `074-chart-table-read-guard`) | **Date**: 2026-12-17 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/074-chart-table-read-guard/spec.md`, plus the `/speckit-plan` request for `VisualTable.read_rows` on visuals such as `final_resilience_score`.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/073-marsal-filter-dropdown`. That slice is the Marsal district dropdown and already has a plan. This command's input is the chart show-as-table read, so planning created `specs/074-chart-table-read-guard/` and repointed `feature.json` here. Spec 073 is not edited. Planning does not switch the git checkout.

## Summary

`VisualTable.read_rows` right-clicks with `force=True`, then looks for `הצג כטבלה` / `Show as a table`. It does not check that the target box sits inside the intended visual, that the menu item is enabled before the click, or that the click left a grid in the DOM before row collection. On Hosen Screen 3, `_plot_click_target` searches every `svg` and `canvas` in the document and can mark a plot under the next chart. `_read_chart` catches `AssertionError` and moves on. `_read_final_score_chart` then returns `{"title": "", "legend": "", "data": []}`. The golden comparison reports `graphs.final_resilience_score.title: ui=''` and drops the click error.

This pass keeps the menu labels, the row mapper, and the golden file. `read_rows` checks the target, confirms the menu item, confirms the grid, and raises a logged error that names the step, the selector, and the cause. The Hosen chart path passes the chart host as the bounds and does not replace a failed read with an empty title. Callers that omit bounds keep the current signature. Their container is its own bounds.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync locators already used by `VisualTable` and `HosenPage`. No new package.

**Primary Dependencies**: Playwright `Locator.bounding_box`, `Locator.click(button="right")` without `force`, `expect` for visible and enabled, `get_by_role("menuitem")`, `get_by_role("grid"|"table"|"treegrid")`. Standard-library `logging`. `rows_to_label_values` and `collect_virtualized_rows` stay.

**Storage**: N/A. `data/hosen/db_sanity.yaml` is not edited. No SQL.

**Testing**:

- Unit: `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_rows.py tests/unit/test_visual_table_bounds.py -q`
- Hosen gate: `.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v`
- Constitution III: `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q`
- A failed open on a visible `final_resilience_score` raises with `right_click_target`, `context_menu`, `show_as_table_click`, or `read_grid` in the message, plus the selector and the cause. It does not assert `ui=''` for the title.
- Fleet `read_chart_segments` stays a one-argument `read_rows` call. The chart section is the bounds.
- Marker `sanity` applies to the Hosen test. Fleet smoke has no `sanity` filter.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing Hosen and fleet fixtures.

**Project Type**: Internal validation framework. Layer 2 reader `core/components/visual_table.py`. Domain page `pages/hosen_status/page.py`.

**Performance Goals**: The new checks share the timeout `read_rows` already uses. No `sleep`, no `wait_for_timeout`, no `networkidle`. Scroll-into-view uses Playwright's `scroll_into_view_if_needed`.

**Constraints**:

- Edit `core/components/visual_table.py` and the Hosen chart click path in `pages/hosen_status/page.py`.
- Do not put `final_resilience_score` or `ציון חוסן סופי` in `core/`. The page already passes `name="final_resilience_score"` as opaque error text.
- Keep `_SHOW_TABLE = ("הצג כטבלה", "Show as a table")`. Do not add `הצג טבלה` in this slice.
- `read_rows(container, *, name="visual")` remains valid. `bounds` is keyword-only and optional.
- Do not right-click with `force=True`. A covered center fails with the Playwright cause attached.
- A confirmed grid with zero data rows may still return `[]`. A missing grid may not.
- Leave `core/portal`, `data/hosen/db_sanity.yaml`, and spec 073 untouched.
- Other pages that catch `AssertionError` from `read_rows` and return `[]` stay as they are (`pages/public_inquiries/page.py` is the known catch). This slice does not rewrite those catches.
- Comments inside the edited functions stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `core/components/visual_table.py` | EDIT | Bounds check, unforced right-click, menu and grid confirmation, logged step errors. |
| `pages/hosen_status/page.py` | EDIT | Choose an in-host plot or the host body. Pass the host as `bounds`. Stop turning a failed chart read into `title: ""`. |
| `tests/unit/test_visual_table_bounds.py` | NEW | Box-inside-box cases and the failure text. No browser. |
| `tests/unit/test_visual_table_rows.py` | NONE | The row mapper is unchanged. |
| `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` | NONE | Already compares `graphs.final_resilience_score`. |
| `pages/fleet_dashboard/main_dashboard_page.py` | NONE | `read_chart_segments` keeps calling `read_rows` with the chart section. |
| `data/hosen/db_sanity.yaml` | NONE | Golden title, legend, and points stay. |
| `core/portal/` | NONE | Portal chrome stays. |
| `specs/073-marsal-filter-dropdown/` | NONE | Marsal dropdown plan stays. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `ReportShell` is not edited. The reader stays in Layer 2. `HosenPage` still composes `VisualTable` and `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay on Layer 0.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` gains geometry and the existing Power BI menu labels only. `ציון חוסן סופי` and the final-score name stay on the Hosen page. The `name` argument remains opaque caller text.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. Layer 2 click behavior changes, so fleet smoke is a gate and must pass at 100%. `read_chart_segments` keeps its public signature. The Hosen Screen 3 test keeps its public sequence (`open_geographic_screen`, date and filters, `read_screen_3_metrics`).
- **Page object discipline (IV)**: PASS. The test does not gain a locator. Plot selection and the host mark stay on `HosenPage`. Menu and grid locators stay on `VisualTable`.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/hosen/db_sanity.yaml`. No business SQL is added.
- **Observability (VI)**: PASS. Screenshot and trace hooks stay. A failed read logs the step, selector, and cause, and the raised error repeats them, so the HTML report is not only `ui=''`.
- **Extract shared behavior only (VII)**: PASS. Menu confirmation and the bounds check are generic Power BI visual-reader behavior. Which Hosen title maps to which host stays on the domain page.

**Post-design re-check**: PASS. The design edits `VisualTable.read_rows` and the Hosen chart target. `bounds` defaults to the container, so fleet, Marsal, authorities, rescue, and public inquiries keep compiling. The Hosen page passes the host and lets a failed open propagate when the section is visible. The Hebrew title, the golden file, `core/portal`, and spec 073 stay. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/074-chart-table-read-guard/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── chart-table-read.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
core/components/visual_table.py
  # EDIT: target_within_bounds, format_read_failure.
  #       read_rows(container, *, name="visual", bounds=None)
  #       visible target whose box lies inside bounds (slack 8px).
  #       click(button="right") without force.
  #       menu item visible and enabled, then click.
  #       grid/table/treegrid in the DOM before _collect_rows.
  #       log and raise step + selector + cause.
pages/hosen_status/page.py
  # EDIT: _plot_click_target searches svg/canvas inside the host only.
  #       _read_chart passes bounds=host.
  #       visible final_resilience_score does not return title "".
tests/unit/test_visual_table_bounds.py
  # NEW: outside box rejected; failure text contains step and target.
```

**Structure Decision**: Validation Core Layer 2 visual reader plus one domain page. The shared reader owns the click contract. The Hosen page owns which node is the chart host. Fleet keeps calling the reader with the section it already resolved.

## Complexity Tracking

No constitution violation. The optional `bounds` argument is the smaller change. A second click helper on `HosenPage` would copy the menu path the constitution puts in Layer 2. Leaving `force=True` would keep clicking a neighbor that fails the actionability check.

## Implementation slices

Dependencies run downward. `tasks.md` remains the task list.

### Slice 1 — Target box and failure text

**Objective**: A pure check decides whether a target box lies inside the intended visual, and a pure formatter builds the error text.

**Areas**: `core/components/visual_table.py`, `tests/unit/test_visual_table_bounds.py`. See `contracts/chart-table-read.md`.

**Changes**: `target_within_bounds(target_box, bounds_box, slack_px=8)` is true when every edge of the target sits inside the bounds expanded by 8px, and the box has positive width and height. `format_read_failure(name, step, target, cause)` includes the step, the target description, and the cause. No Playwright object is required.

**Exit**: The unit test rejects a box below the host (the next chart) and accepts a box inset in the host. The formatted failure for `right_click_target` contains that step name and the target string.

### Slice 2 — Confirm the click path inside `read_rows`

**Objective**: `read_rows` performs the four checks and does not hide a failed step.

**Areas**: `core/components/visual_table.py` only.

**Changes**:

1. `scroll_into_view_if_needed` on the target, then require `is_visible` and a bounding box. Compare that box to `bounds` (or to itself). Failure step: `right_click_target`. Do not click.
2. `click(button="right")` without `force`. A Playwright error uses the same step and chains the cause.
3. Wait, inside the existing timeout, until a visible `role=menu` or a visible show-as-table item appears. Require the item visible and enabled, then click it without `force`. If the menu never offers the item, step `context_menu`.
4. Treat the click as done only when the item hides or Back to report / a data grid becomes visible. Otherwise step `show_as_table_click`.
5. Resolve the grid with the current `_visible_table` / `_expect_data_cell` path, including Scroll down. Call `_collect_rows` only after that. A miss is step `read_grid` and names `grid`, `table`, and `treegrid`.
6. On any of those failures, `logger.error` the step, the locator string, the box when one was read, and the cause, then raise `AssertionError(format_read_failure(...))` from the cause. `_dismiss_menu` may still press Escape when the table did not open. Escape failure does not replace the original error.

A grid that passed step 5 and then yields no data rows still returns `[]`.

**Exit**: A code read shows `force=True` gone from `read_rows`. Each failure path names one of the four steps. `rows_to_label_values` is unchanged.

### Slice 3 — Hosen chart target

**Objective**: `final_resilience_score` right-clicks a plot inside its own host, and a failed open is not stored as an empty title.

**Areas**: `pages/hosen_status/page.py` only. `_read_chart`, `_plot_click_target`, `_read_final_score_chart`.

**Changes**: `_plot_click_target` queries `svg, canvas` on the host, not on `ownerDocument`. The chosen plot's box must satisfy `target_within_bounds` against the host box. If no plot qualifies, the host is the target only when it is visible and `_host_has_plot` is true. Otherwise raise with the title phrase and the host locator; do not call `read_rows`. `_read_chart` calls `read_rows(target, name=name, bounds=host)` once. It does not catch `AssertionError` and retry the host center, and it does not `continue` to the next title node after a failed open. When `final_resilience_score` is visible and the read raises, `read_screen_3_metrics` lets that error out. The empty dict remains only when the title is not on screen. Category charts share `_read_chart`, so a visible category whose table does not open raises the same way instead of being omitted.

**Exit**: A code read shows the document-wide `querySelectorAll('svg, canvas')` gone from `_plot_click_target`. `ציון חוסן סופי` does not appear under `core/`. The golden file is untouched.

### Slice 4 — Gates

**Objective**: Unit checks pass, Screen 3 reads the final-score chart, and fleet smoke stays green.

**Exit**:

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_rows.py tests/unit/test_visual_table_bounds.py -q
.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v
.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q
```

Screen 3 either matches `graphs.final_resilience_score` or fails with a step name from this contract. Fleet smoke is 100%.

## Verification

| Requirement | Check |
|---|---|
| US1, FR-001, FR-002, SC-001 | Unit test: a box below the host is outside. `read_rows` does not use `force=True`. |
| US1, FR-006, SC-002 | Screen 3 uses an in-host plot or the host, passed with `bounds=host`. |
| US2, FR-003, FR-004, SC-004 | Menu click waits for visible and enabled `הצג כטבלה` / `Show as a table`. Rows are collected only after a grid is present. Labels are not added to the golden file. |
| US3, FR-005, SC-002 | A forced failure message contains the step, the target, and the cause. A visible final-score miss is not `ui=''`. |
| FR-007, FR-008, AC-001 through AC-005, SC-003 | Diff stays in `visual_table.py`, `page.py` under `pages/hosen_status/`, and the new unit test. Fleet call shape is unchanged. `core/portal` and the YAML are untouched. |

## Risks

| Risk | What fails | Mitigation |
|---|---|---|
| Overlay on the visual center | Unforced right-click times out where `force=True` used to land. | Fail `right_click_target` or the click with the Playwright cause. Do not click a different visual. Fleet smoke is the gate. |
| Host box tighter than the plot | An 8px slack still rejects a correct `svg`. | The error includes both boxes. Widen only that slack with the boxes in the message. Do not search the document. |
| Category charts share `_read_chart` | A category miss now fails Screen 3 instead of dropping that chart. | The same step error names `category_<index>`. The golden file stays. |
| Callers that catch `AssertionError` | Public inquiries still returns `[]` after a richer error. | Out of scope. `read_rows` still raises for callers that do not catch. |
| Empty confirmed grid | A real empty visual returns `[]` and a later golden assert mentions `ui=[]`. | That list is returned only after `read_grid` succeeded. It is not the swallowed `''` title. |

**Compatibility**: No migration. `read_rows(container, name=...)` still works. Other dashboards keep their page objects. There is no feature flag.

**Rollout**: The pure check lands first. `read_rows` then enforces it. The Hosen page stops swallowing. Fleet smoke is required because the click is shared. A Screen 3 failure that names a step stops the slice. The suite is opt-in by path.

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No `update-agent-context` script is present under `.specify/scripts/`. The marker edit is the update this command defines.

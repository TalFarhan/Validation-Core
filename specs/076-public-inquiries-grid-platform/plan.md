# Implementation Plan: Public Inquiries Grid Wait and Platform Visual

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `076-public-inquiries-grid-platform`) | **Date**: 2026-12-17 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/076-public-inquiries-grid-platform/spec.md`, plus the `/speckit-plan` request to fix the public inquiries sanity failures by reusing a generic helper when one exists, repairing the grid wait, and reading the platform visual instead of the neighboring rating chart.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/075-load-timeout-dom-guard`. That slice already has a plan. This command's input is the public inquiries grid `AttributeError` and the Screen 3 platform mismatch from run `result/runs/20261217_193751`. Planning created `specs/076-public-inquiries-grid-platform/` and repointed `feature.json` here. Spec 075 is not edited. Planning does not switch the git checkout.

## Summary

Screen 2 and Screen 4 fail in `PublicInquiriesPage._poll_grid_data` because it calls `wait_for_function` on a Playwright `Locator`. This build exposes that method on `Page` and `Frame` only. The page already documents the same limit for `FrameLocator` and waits by calling `evaluate` on a locator in a loop (`_poll_body_script`). `core/components/virtual_grid.py` waits for two animation frames inside `collect_virtualized_rows`. It does not wait until a data cell exists, and that private wait is part of every caller's scroll loop. `VisualTable` waits for a data cell only after Show as a table, and it raises when the cell never appears. The grid paint wait must stay best-effort and on the public inquiries page: re-evaluate the live locator until a cell is painted or 4000 ms ends.

Screen 3 `platforms_breakdown` returned `במידה רבה` 92 / 55%, `במידה בינונית` 14 / 8%, and `במידה מועטה` 62 / 37%. Those values are the golden `message_reception` rows. The log named the click `פילוח פלטפורמות` on `visualContainerHost` `has-text` match `nth=0`, covered by `rect.clearCatcher`. `has-text` matches an ancestor that contains the platform title and the message chart. `_chart_visual_container` can keep that ancestor: `_hosts_another_chart` returns false when `inner_text` throws, and `_smallest_chart_host` never applies the other-chart check. The last resort returns that ancestor. `Chart._container` takes the first `visualContainerHost` ancestor, which is the same parent shape, and `Chart.read` does not return the count and percentage columns the golden file compares. The page keeps `VisualTable.read_rows` and chooses the host with the existing `displayed_title_text` helper before the click.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API already used by `PublicInquiriesPage` and `VisualTable`. No new package.

**Primary Dependencies**: `Locator.evaluate` for the grid predicate. `displayed_title_text` in `core/components/visual.py` for the host's own title. `VisualTable.read_rows` for the chart table. `collect_virtualized_rows` for grid row collection after the wait. Standard-library `time` for the existing evaluate loop.

**Storage**: N/A. `data/hasbara/db_sanity.yaml` is not edited. No SQL.

**Testing**:

- Unit: `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py -q`
- Shared helpers, unchanged by this slice: `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`
- Public inquiries gate, when a portal session is available: `.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/ -m sanity -v`
- Constitution III applies to this slice only if `core/` or a navigation surface changes. The design leaves both unchanged, so fleet smoke is not a required gate. If an implementation edit touches `core/`, `pytest tests/ui/fleet_dashboard/` becomes required and must pass at 100%.
- A live portal or report-ready timeout stays a load failure. It is not patched by lengthening the 4000 ms grid paint budget.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing session fixture.

**Project Type**: Internal validation framework. Domain page `pages/public_inquiries/page.py`. Layer 2 is called (`displayed_title_text`, `VisualTable`, `collect_virtualized_rows`) and is not edited.

**Performance Goals**: The grid paint wait stays 4000 ms and returns when a data cell is present. The pace between evaluates stays 250 ms, the same pace `_poll_body_script` already uses. No `networkidle`. No change to `DEFAULT_TIMEOUT` or `LOAD_TIMEOUT_MS`.

**Constraints**:

- Do not call `wait_for_function` on a `Locator` or a `FrameLocator`.
- Do not pass an element handle into `Page.wait_for_function` or `Frame.wait_for_function`. A replaced node would keep the old handle.
- A paint timeout returns. Header-only grids still follow the empty-table path in `_read_grid`.
- Do not change `virtual_grid._wait_for_paint` or `VisualTable.read_rows`.
- Do not change `Chart._container`. Its first visual-container ancestor is the parent this slice is rejecting on the public inquiries page.
- Do not put `פילוח פלטפורמות`, `מוקד טלפוני`, or `במידה רבה` into `core/`.
- A host whose body contains another Screen 3 chart title is not the platform container. `inner_text` failure skips that host.
- Leave `data/hasbara/db_sanity.yaml`, spec 075, and `core/` untouched.
- Comments inside edited functions stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/public_inquiries/page.py` | EDIT | Locator `evaluate` loop in `_poll_grid_data`. Host acceptance before the platform chart is read. |
| `tests/unit/test_public_inquiries_grid_wait.py` | NEW | Wait uses `evaluate`. Timeout returns. |
| `tests/unit/test_public_inquiries_chart_host.py` | NEW | Parent with the message title is rejected. Platform title is accepted. |
| `core/components/visual.py` | NONE | `displayed_title_text` is called as it exists. |
| `core/components/visual_table.py` | NONE | `read_rows` and the clear-catcher rule stay. |
| `core/components/virtual_grid.py` | NONE | Scroll collection stays. |
| `core/components/chart.py` | NONE | Category reader stays. |
| `tests/unit/test_public_inquiries_grid_binding.py` | NONE | Row binding stays the oracle. |
| `tests/sanity/public_inquiries_dashboard/` | NONE | Golden comparisons stay the oracle. |
| `data/hasbara/db_sanity.yaml` | NONE | Golden values stay. |
| `specs/075-load-timeout-dom-guard/` | NONE | Prior load-budget plan stays. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. Login, catalog, iframe, and report-ready behavior stay on `ReportShell`. This slice edits the public inquiries page only.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. Platform titles, rating labels, and the grid predicate stay on the domain page. `displayed_title_text` receives the title the page already resolved. `core/` gains no label.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `read_rows` and `collect_virtualized_rows` keep their signatures. Navigation methods on `PublicInquiriesPage` keep their names. The golden file is unchanged. Fleet smoke is required if `core/` changes; this design does not change it.
- **Page object discipline (IV)**: PASS. Tests do not gain locators. The grid host and the chart host stay on `PublicInquiriesPage`.
- **Warehouse as source of truth (V)**: PASS for this slice. The public inquiries contract remains UI versus `data/hasbara/db_sanity.yaml`. No business SQL is added.
- **Observability (VI)**: PASS. Screenshot and trace hooks stay. A wrong host is rejected before `read_rows` stores the neighbor series.
- **Extract shared behavior only (VII)**: PASS. No second report needs this paint wait or this host rule. The page reuses `displayed_title_text` and `read_rows` instead of copying a reader. A new `core/` wait is not added.

**Post-design re-check**: PASS. The grid wait re-evaluates the locator the page already holds. The chart picker accepts a host only when its displayed title belongs to the requested chart, or it is the plot under that title, and the body does not contain another chart title. Shared readers are imported and not edited. The Hebrew strings and the golden file stay on the report. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/076-public-inquiries-grid-platform/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── grid-data-wait.md
│   └── platform-visual.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/public_inquiries/page.py
  # EDIT: _poll_grid_data evaluates the live locator
  #       chart_host_matches decides the chart container
  #       _chart_visual_container and _smallest_chart_host use that decision
  #       displayed_title_text supplies the host title
tests/unit/test_public_inquiries_grid_wait.py
  # NEW: evaluate loop, timeout returns
tests/unit/test_public_inquiries_chart_host.py
  # NEW: parent rejected, platform title accepted
```

**Structure Decision**: Validation Core already has the table reader and the title reader. The public inquiries page owns which host is the platform chart and how long it waits for that report's grid cells. Fleet and Hosen keep their current calls.

## Complexity Tracking

No constitution violation. A new Layer 2 wait would put one report's best-effort paint rule into every grid caller, or it would add a generic API with a single caller. The page already has the evaluate loop. Extending `Chart._container` to skip parent cards would change host selection for every `Chart.read` caller in order to fix one dashboard.

## Implementation slices

Dependencies run downward. `tasks.md` remains the task list.

### Slice 1 — Grid paint wait

**Objective**: Screen 2 and Screen 4 wait on the live locator and survive a missing `wait_for_function`.

**Areas**: `pages/public_inquiries/page.py`, `tests/unit/test_public_inquiries_grid_wait.py`. See `contracts/grid-data-wait.md`.

**Changes**:

1. Keep the cell predicate that `_poll_grid_data` already runs: non-empty `gridcell`, `cell`, `td`, and `.pivotTableCellWrap` inside `.mid-viewport` when that viewport exists.
2. Replace `node.wait_for_function` with a deadline loop that calls `node.evaluate` on each pass. The predicate result is the ready signal.
3. On `Error` or `PlaywrightTimeoutError`, continue until the deadline, then return. `AttributeError` must not escape; the implementation does not call the missing method.
4. Leave the 4000 ms budget and the header-only return. Both call sites (`_read_grid` and the Show-as-a-table export) keep calling `_poll_grid_data`.

**Exit**: The unit test uses a locator double with `evaluate` and without `wait_for_function`. A true predicate returns immediately. A false predicate returns after the budget without raising.

### Slice 2 — Platform host

**Objective**: `platforms_breakdown` is read from the platform visual. The message-reception series stays on the message chart.

**Areas**: `pages/public_inquiries/page.py`, `tests/unit/test_public_inquiries_chart_host.py`. See `contracts/platform-visual.md`.

**Changes**:

1. Add a pure `chart_host_matches(...)` next to the page module. It takes the displayed title, the requested aliases, the body text, the other chart titles, whether the text was read, and whether the host is the geometric chart under the title. No Playwright object.
2. `_chart_visual_container` reads `displayed_title_text` for each candidate. `_hosts_another_chart` and `_smallest_chart_host` use `chart_host_matches`. A candidate whose text cannot be read is skipped.
3. Accept the host when its displayed title equals a requested alias, or it is the chart under that title, and the body does not contain another chart title of length 8 or more.
4. Do not return the parent as a last resort. When no candidate matches, raise `AssertionError` naming the requested title. `_read_category_chart` still returns `[]` only when the chart title itself is absent or the read raises for a missing chart.
5. Pass the accepted host to the existing `self._charts.read_rows(container, name=title)`. Do not change the clear-catcher rule inside `VisualTable`.

**Exit**: The unit test rejects a body that contains `פילוח פלטפורמות` and `האם המידע שהתקבל סייע`. It accepts displayed title `פילוח פלטפורמות` with no other chart title. It accepts the short alias only when the displayed title is that platform title.

### Slice 3 — Gates

**Objective**: Offline checks pass without a browser. The live suite is the public inquiries sanity file.

**Exit**:

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q
```

When the portal session is up:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/ -m sanity -v
```

A live load timeout stops the slice as an environment result. A live `AttributeError` or a `platforms_breakdown` value of `במידה רבה` is a code failure. Do not answer that failure by editing the golden file or by changing `VisualTable`.

## Verification

| Requirement | Check |
|---|---|
| US1, FR-001, FR-002, FR-003, SC-001 | Unit test: `evaluate` on the locator, no `wait_for_function`, timeout returns. Code read shows both grid call sites still use `_poll_grid_data`. |
| US2, FR-004, FR-005, SC-002 | Host unit test. `displayed_title_text` is the title source. Parent with the message title is skipped. `read_rows` still receives one container. |
| US3, FR-007, SC-004 | Diff has no `core/` file. Visual-table, scope-host, and grid-binding unit tests pass. |
| FR-006, AC-005, SC-003, SC-005 | Golden file unchanged. Live sanity file passes when the portal session is up. |

## Risks

| Risk | What fails | Mitigation |
|---|---|---|
| Paint budget ends before cells appear | Screen 2 or 4 falls through to Show as a table or to an empty table. | Keep the existing 4000 ms budget and the header-only contract. The `AttributeError` is what this slice removes. |
| `evaluate` throws while the node is replaced | One pass fails. | The loop calls `evaluate` again on the same locator until the budget ends, then returns. |
| Platform title is split across text runs | `displayed_title_text` is empty and a parent still contains both titles. | Empty title plus another chart title in the body is a reject. The geometric chart under the title can still match when its body has no other chart title. |
| Real platform host is smaller than the 160×80 chart floor | The picker skips it and raises. | The geometric path and a title match are enough. The parent is not restored as a fallback. |
| `displayed_title_text` returns a longer accessible name | An otherwise correct host is skipped. | Equality is against the chart aliases after whitespace collapse. The unit test covers `פילוח פלטפורמות` and the alias `פלטפורמות`. |

**Compatibility**: No migration. `read_investigation_rows` and `read_feedback_rows` keep their return shape. `read_satisfaction()["platforms_breakdown"]` keeps the list of `platform` / `count` / `percentage` dictionaries. `read_rows` call shape is unchanged.

**Rollout**: The grid wait lands first so Screen 2 and Screen 4 can read. The host rule lands before another live distribution run, so a parent is skipped before `read_rows`. Shared unit tests run because those modules are on the call path even though they are not edited. The suite is opt-in by path.

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No `update-agent-context` script is present under `.specify/scripts/`. The marker edit is the update this command defines.

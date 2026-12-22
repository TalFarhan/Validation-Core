# Implementation Plan: Stabilize Authorities Status Dashboard Sanity Tests

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `078-authorities-sanity-stabilize`) | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/078-authorities-sanity-stabilize/spec.md`, plus the `/speckit-plan` request to fix Screens 1, 2, 4, and 7 in `tests/sanity/authorities_status_dashboard/`. Evidence is `result/runs/20261220_084406`: 3 passed (Screens 3, 5, 6), 4 failed.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`. Planning does not edit product code.

`.specify/feature.json` was pinned to `specs/077-public-inquiries-feedback-date-range`. That slice already has a plan. This command's input is the authorities sanity failure from run `result/runs/20261220_084406`. Planning created `specs/078-authorities-sanity-stabilize/` and repointed `feature.json` here. Spec 077 is not edited. Planning does not switch the git checkout.

## Summary

Four authorities sanity tests fail in `pages/authorities_status/page.py`. The golden file already holds the values the screenshots show or that the open date list can reach.

Screen 1 applied `15/06/2025` and then read `filters.district` as `''` while the screenshot still showed the national unfiltered dashboard and empty `בחירת מחוז` / `בחירת נפה` dropdowns. `select_screen_1_filter` can return from `Slicer.select` after a second attempt even when the combobox does not show `מחוז חיפה`, because `_screen_1_settle` returns false. `read_screen_1_metrics` then reads only sandbox chips.

Screen 2 looks for `10/03/2026`. `_pick_open_date` already scrolls, but the list stayed at the top in 8.82 s. Visible rows ran through `25/04/2026`. The existing scroll returns when the first row does not move.

Screen 4 paints `1 רשויות מתוך 259` under `רשויות הזינו את הסקר`. `_metric_near` ignores that line because it is not a pure measure, and SVG `text` / `tspan` is not read when `inner_text` omits the digit. The compare sees `ui=''`.

Screen 7 reuses the tab Screen 6 left on `09/06/2026`. `10/06/2026` is visible in the open list and stays unselected. Apply fails in 2.74 s because the combobox still shows `09/06/2026`.

`core/` has no authorities date or district helper to change. The page keeps its own date scroll, date verify, district select/read, and Screen 4 survey read. Screens 3, 5, and 6 stay the regression gate.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API already used by `AuthoritiesStatusPage`. No new package.

**Primary Dependencies**: Existing `_select_date`, `_pick_open_date`, `_scroll_date_list`, `select_screen_1_filter`, `_chips`, `_selected_filter_label`, `_read_summary`, `_metric_near`, and `_digit_text` on `pages/authorities_status/page.py`. Layer 2 `Slicer` is composed and not edited. Standard-library `re` for date matching already on the page.

**Storage**: N/A. `data/reshuyot/db_sanity.yaml` is not edited. No SQL.

**Testing**:

- Targeted live, when a portal session is available:
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v`
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v`
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v`
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`
- Full authorities gate: `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v`
- Existing unit, because shared visual helpers stay on the call path even though they are not edited: `.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`
- Constitution III applies to this slice only if `core/` or a navigation surface changes. The design leaves both unchanged, so fleet smoke is not a required gate. If an implementation edit touches `core/`, `pytest tests/ui/fleet_dashboard/` becomes required and must pass at 100%.
- A live portal or report-ready timeout stays a load failure.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing session fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Layer 2 is called only through helpers the page already uses. `core/` is not edited.

**Performance Goals**: Date search stays inside the existing page timeout. A visible first-viewport date is clicked without a full-list walk. Screen 4 survey read uses the existing visual lookup and `self.timeout`. No `networkidle`. No change to `DEFAULT_TIMEOUT` or `LOAD_TIMEOUT_MS`.

**Constraints**:

- Keep changes on the authorities report. Do not alter shared defaults or selectors in `core/`.
- Do not add `בחירת מחוז`, `בחירת תאריך`, `בחירת נפה`, or `רשויות הזינו את הסקר` to `core/`.
- Do not treat `Slicer.select` returning after two attempts as a selected district.
- Do not click the center of a district dropdown that has a clear or eraser icon.
- Do not replace `_pick_open_date` with a second scroll loop. Make the existing search move the open date list.
- Do not treat Escape as a committed date. The combobox text is the success check.
- Do not change `_measure_text` for every table on the page.
- Leave `data/reshuyot/db_sanity.yaml`, spec 077, and `core/` untouched.
- Comments inside edited functions stay English.
- Do not switch git branches.
- Planning does not edit product code.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT | Verify district after select. Read district from the live control. Scroll the open date list until the target row appears or the list stops. Verify the date combobox after a row click. Read the Screen 4 survey digit from the painted card, including SVG text. |
| `tests/sanity/authorities_status_dashboard/` | NONE unless a page method cannot satisfy the current assertion | Current tests already compare the golden values. |
| `tests/unit/` | NEW only if a date-row or survey-count helper can run without a browser | Optional. |
| `core/` | NONE | `Slicer.select` stays generic. Shared defaults stay. |
| `data/reshuyot/db_sanity.yaml` | NONE | Golden dates, district, and survey count stay. |
| `specs/077-public-inquiries-feedback-date-range/` | NONE | Prior public inquiries plan stays. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. Login, catalog, iframe, and report-ready behavior stay on `ReportShell`. This slice edits the authorities page.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. District, date, and survey captions stay on the domain page. `core/` gains no label.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `select_screen_1_filter`, `select_screen_2_filter`, `apply_block_filters`, `read_screen_1_metrics`, and `read_screen_4_metrics` keep their names and return shapes. Golden files are unchanged. Fleet smoke is required if `core/` changes; this design does not change it.
- **Page object discipline (IV)**: PASS. Tests do not gain locators. Date, district, and survey locators stay on `AuthoritiesStatusPage`.
- **Warehouse as source of truth (V)**: PASS for this slice. The authorities contract remains UI versus `data/reshuyot/db_sanity.yaml`. No business SQL is added.
- **Observability (VI)**: PASS. Screenshot and trace hooks stay. A missed date or district fails with the shown value and the requested value.
- **Extract shared behavior only (VII)**: PASS. No second report needs this radio date list or the Screen 4 survey caption. The page reuses its own date picker and visual readers. A new `core/` date picker is not added.

**Post-design re-check**: PASS. District select verifies the live control and reads that control. Date search scrolls the open list and succeeds only when the combobox contains the YAML date. Screen 4 survey count comes from the painted card, including SVG text when `inner_text` omits the digit. Shared readers are imported and not edited. The Hebrew strings and the golden file stay on the report. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/078-authorities-sanity-stabilize/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── date-apply.md
│   ├── district-select-read.md
│   └── screen4-survey-count.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT: Screen 1 district open, select, verify, and read
  #       date list scroll until the target row or a stuck last row
  #       date combobox verify and one retry
  #       Screen 4 survey digit from the painted card and SVG text
tests/sanity/authorities_status_dashboard/
  # NONE unless the current assertions cannot be satisfied
```

**Structure Decision**: Validation Core already has authorities date picking, sandbox chips, combobox fallback on Screen 2, and SVG digit reads on Screen 1. This slice stays on `pages/authorities_status/page.py`. Fleet, public inquiries, Hosen, and alerts keep their current helpers.

## Complexity Tracking

No constitution violation. A new Layer 2 date picker would put one report's radio date list into every slicer caller, or it would add a generic API with a single caller. The page already owns `בחירת תאריך` and `_pick_open_date`. Changing `Slicer.select` so a second attempt is a failure would alter fleet dropdowns. District verification stays on the authorities page.

## Implementation slices

Dependencies run downward. `tasks.md` remains the task list.

### Slice 1 — Audit confirmation

**Objective**: Implementation starts from the call flow already recorded here.

**Areas**: `pages/authorities_status/page.py`, `tests/sanity/authorities_status_dashboard/`, `data/reshuyot/db_sanity.yaml`, run `result/runs/20261220_084406`.

**Findings to keep**:

1. Screen 1 date applied. District did not. `read_screen_1_metrics` uses `_chips` only.
2. `Slicer.select` can return after two attempts when the combobox does not show the value.
3. `_pick_open_date` already scrolls. Screen 2's list did not move, and `10/03/2026` was below the first viewport.
4. Screen 4 paints `1 רשויות מתוך 259`. `_metric_near` returns `''` for that caption.
5. Screen 7 sees `10/06/2026` and leaves the combobox on `09/06/2026`.
6. Screens 3, 5, and 6 passed on the same run. `core/` is not the failure site.

**Exit**: No product edit in this slice. The implementer re-reads those functions before changing them.

### Slice 2 — Date list search and combobox verify

**Objective**: Screen 2 selects `10/03/2026`. Screen 7 changes `09/06/2026` to `10/06/2026`. Nearby dates still select.

**Areas**: `pages/authorities_status/page.py`. See `contracts/date-apply.md`.

**Changes**:

1. Keep `_select_date` as the caller for Screen 1, Screen 2, Screen 3, and `apply_block_filters`.
2. In `_pick_open_date`, search the open list. Click a visible matching radio, option, or slicer row.
3. When the row is absent, scroll the open listbox or popup scroller. Wait until the last visible date row changes. Stop when the target appears, the last row does not change, or the bounded budget ends.
4. Keep the current miss error: requested date plus the visible rows.
5. After the click, re-read the `בחירת תאריך` combobox. If it does not contain the requested date, click the visible row once more and wait for the combobox text. Raise with the shown text and the requested date on the second miss.
6. Do not press Escape until the combobox shows the requested date, or until the miss is raised.
7. A first-viewport date such as `15/06/2025` or `10/06/2026` is clicked without a full-list walk.

**Exit**: Screen 2 no longer fails with `10/03/2026` absent while the list is stuck at the top. Screen 7 no longer finishes while the combobox shows `09/06/2026`.

### Slice 3 — Screen 1 district

**Objective**: After Screen 1 filters, the live district control shows `מחוז חיפה`, and the metrics read returns that label.

**Areas**: `pages/authorities_status/page.py`. See `contracts/district-select-read.md`.

**Changes**:

1. Keep `select_screen_1_filter("district", ...)` as the caller.
2. Open `בחירת מחוז` from the chevron, or from a click point away from a clear or eraser icon.
3. Choose `מחוז חיפה`. After settle, require the live control to show that label. Raise with the shown value and `מחוז חיפה` when it does not.
4. Do not treat a `Slicer.select` return as success by itself.
5. In `read_screen_1_metrics`, read district the way Screen 2 already does: sandbox chip when present, otherwise combobox text.
6. Keep `נפת גדור` as a later selection that does not clear `מחוז חיפה`.

**Exit**: Screen 1 fails on an empty district before the survey compare, and passes when the Haifa view is active.

### Slice 4 — Screen 4 survey count

**Objective**: `summary.רשויות_הזינו_את_הסקר` returns the painted `1`.

**Areas**: `pages/authorities_status/page.py`. See `contracts/screen4-survey-count.md`.

**Changes**:

1. Keep `read_screen_4_metrics` and the golden walk. Do not edit the YAML integer.
2. For `רשויות_הזינו_את_הסקר`, read the survey card caption `רשויות הזינו את הסקר`.
3. Accept the leading digit on `1 רשויות מתוך 259`.
4. When the visual text has no digit, read SVG `text` / `tspan`, including `text.value`.
5. Return `""` only when no digit is painted. Do not insert `1`.
6. Leave `_measure_text` and other summary callers on their current pairing.

**Exit**: The Screen 4 compare sees `1` for the survey count and can continue to `רשויות_מתוך` `259`.

### Slice 5 — Gates

**Objective**: Passing screens stay green. The four failing tests pass.

**Exit**:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q
```

When the portal session is up:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v
```

A live load timeout stops the slice as an environment result. A Screen 1 district that stays empty, a Screen 2 date that stays above `10/03/2026`, a Screen 4 survey count of `''`, or a Screen 7 combobox that stays on `09/06/2026` is a code failure. Do not answer that failure by editing the golden file or by changing `core/`.

## Verification

| Requirement | Check |
|---|---|
| US1, FR-001, FR-002, SC-001 | Live Screen 1 reads `filters.district` as `מחוז חיפה`. Select source requires the live control to show that label. |
| US2, FR-003, FR-004, SC-002 | `_pick_open_date` scrolls until `10/03/2026` is visible or the list stops. Screen 2 selects that date. |
| US4, FR-005, SC-004 | Screen 7 combobox contains `10/06/2026` after apply on a tab left at `09/06/2026`. |
| US3, FR-006, SC-003 | Screen 4 survey count is `1` from the painted card or SVG text. |
| US5, FR-008, FR-009, SC-005, SC-006 | Diff has no `core/` file. Full authorities sanity suite passes, including Screens 3, 5, and 6. |
| FR-007 | Golden file unchanged. |

## Risks

| Risk | What fails | Mitigation |
|---|---|---|
| District click still hits the eraser | Combobox returns to the placeholder. | Open from the chevron or a safe offset. Verify the shown label before the metrics read. |
| Date scroller is a different node than `scrollRegion` | Screen 2 still stops at the top of the list. | Scroll the open listbox or popup, and stop only when the last visible row changes or the budget ends. |
| Date retry changes a date that already matched | Screens 1, 3, and 6 regress. | Retry only when the combobox does not contain the requested date. |
| Survey digit is in a different visual than the caption | Screen 4 still returns `''`. | Scope to the caption's visual, then read the `רשויות מתוך` line and SVG text on that card. |
| Shared date helper slows Screens 3, 5, and 6 | Those tests time out. | A visible first-viewport row is clicked immediately. Full suite is the regression gate. |
| Implementation edits `core/` | Other dashboards can change. | Design leaves `core/` untouched. A `core/` edit makes fleet smoke required. |

**Compatibility**: No migration. `select_screen_1_filter`, `select_screen_2_filter`, `apply_block_filters`, `read_screen_1_metrics`, and `read_screen_4_metrics` keep their signatures. Other reports keep their date and slicer helpers.

**Rollback**: Revert the authorities page methods. `core/` and the golden file need no rollback because they are not edited. Spec 077 artifacts stay.

**Rollout**: Date search and combobox verify land first so Screens 2 and 7 fail on the real date before later compares. District verify lands next so Screen 1 fails before the survey compare. The Screen 4 survey read lands after the shared date path is stable. Targeted screen tests land before the full authorities suite. Shared visual-table unit tests run because those modules are on the call path even though they are not edited. The suite is opt-in by path.

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No `update-agent-context` script is present under `.specify/scripts/`. The marker edit is the update this command defines.

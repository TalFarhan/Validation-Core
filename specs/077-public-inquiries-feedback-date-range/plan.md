# Implementation Plan: Public Inquiries Feedback Date Range

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `077-public-inquiries-feedback-date-range`) | **Date**: 2026-12-19 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/077-public-inquiries-feedback-date-range/spec.md`, plus the `/speckit-plan` request to fix `test_hasbara_screen4_feedback_rows_match_golden`, where the feedback table returns `ui=[]` because the date-range control stays on the default period instead of applying `screen_4_feedback_investigation.dashboard_info.date_range` (`01/10/2026 - 31/10/2026`).

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`. Planning does not edit product code.

`.specify/feature.json` was pinned to `specs/076-public-inquiries-grid-platform`. That slice already has a plan. This command's input is the Screen 4 feedback `ui=[]` failure from runs `result/runs/20261217_214937` and `result/runs/20261219_203121`. Planning created `specs/077-public-inquiries-feedback-date-range/` and repointed `feature.json` here. Spec 076 is not edited. Planning does not switch the git checkout.

## Summary

`_apply_screen` already opens Screen 4 and calls `apply_date_range` with the YAML range. The rows test never asserts `read_date_range()`. `apply_date_range` fills the start and end inputs and returns without checking that those inputs still show `01/10/2026 - 31/10/2026`. Run `20261219_203121` then reads a header-only feedback grid while the inputs show `19/12/2026`. Run `20261217_214937` failed the same test with `כלל התאריכים` still on the filter bar. `_wait_until_ready("screen_4")` stops at the survey-sent header, because the default view can have no data cells. `_poll_grid_data` returns after 4000 ms, and `_read_grid` maps a header-only body to `[]`.

`core/` has no date-range picker. `Slicer` covers dropdown, checkbox, and search. Hosen, Authorities, population, and alerts each type dates with their own labels. The public inquiries page keeps its period toggle and bilingual inputs. Apply re-resolves replaced inputs, verifies the live range, and retries the fill once. After that range is active, `read_feedback_rows` waits for a data cell on the survey-sent `visual-tableEx` and raises with step, selector, range, and cause when the body stays header-only.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API already used by `PublicInquiriesPage`. No new package.

**Primary Dependencies**: Existing `apply_date_range`, `read_date_range`, `_fill_date_input`, `_poll_grid_data`, and `_feedback_table_host` on `pages/public_inquiries/page.py`. `Locator.evaluate` for the grid predicate. Standard-library `time` for the existing evaluate loop.

**Storage**: N/A. `data/hasbara/db_sanity.yaml` is not edited. No SQL.

**Testing**:

- Targeted live: `.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -v -k feedback_rows`
- Full public inquiries gate, when a portal session is available: `.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/ -m sanity -v`
- Existing unit: `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`
- Constitution III applies to this slice only if `core/` or a navigation surface changes. The design leaves both unchanged, so fleet smoke is not a required gate. If an implementation edit touches `core/`, `pytest tests/ui/fleet_dashboard/` becomes required and must pass at 100%.
- A live portal or report-ready timeout stays a load failure.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing session fixture.

**Project Type**: Internal validation framework. Domain page `pages/public_inquiries/page.py`. Layer 2 is called only through helpers the page already uses. `core/` is not edited.

**Performance Goals**: Date apply verifies the live range within the existing page timeout. The Screen 4 feedback data-cell wait uses `self.timeout` after the range is applied. Screen 2 keeps the 4000 ms paint budget. No `networkidle`. No change to `DEFAULT_TIMEOUT` or `LOAD_TIMEOUT_MS`.

**Constraints**:

- Keep changes on the public inquiries report and its sanity test. Do not alter shared defaults or selectors in `core/`.
- Do not add `כלל התאריכים`, `יום נוכחי`, `תאריך התחלה`, `תאריך סיום`, or `שליחת הסקר` to `core/`.
- Do not click the period toggle a second time to recover a missed fill.
- Do not call `wait_for_function` on a `Locator` or a `FrameLocator`.
- Do not wait for Screen 4 data cells inside `_wait_until_ready`. Filter tests open the default header-only view.
- Leave `data/hasbara/db_sanity.yaml`, spec 076, and `core/` untouched.
- Comments inside edited functions stay English.
- Do not switch git branches.
- Planning does not edit product code.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/public_inquiries/page.py` | EDIT | Verify the live YAML range after apply. Re-resolve date inputs. Wait for Screen 4 data cells in `read_feedback_rows`. Raise with step, selector, range, and cause. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py` | EDIT | Assert `read_date_range()` in the Screen 4 rows test before the grid compare. |
| `tests/unit/test_public_inquiries_date_range.py` | NEW if the apply check can run without a browser | Live-range verification and mismatch message. |
| `core/` | NONE | No date-range helper exists to reuse. Shared defaults stay. |
| `pages/hosen_status/page.py` | NONE | Retry pattern is copied as a report-local sequence, not imported. |
| `pages/alerts_analysis/population_page.py` | NONE | Population date fill stays on that page. |
| `tests/sanity/public_inquiries_dashboard/` other tests | NONE except the Screen 4 rows assertion | Filter tests already assert the range. |
| `data/hasbara/db_sanity.yaml` | NONE | Golden range and feedback rows stay. |
| `specs/076-public-inquiries-grid-platform/` | NONE | Prior grid-wait plan stays. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. Login, catalog, iframe, and report-ready behavior stay on `ReportShell`. This slice edits the public inquiries page and one sanity assertion.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. Period labels, date-input labels, and the survey-sent header stay on the domain page. `core/` gains no label.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `apply_date_range`, `read_date_range`, and `read_feedback_rows` keep their names and return shapes. The Screen 4 rows test gains a range assertion through the existing page methods. The golden file is unchanged. Fleet smoke is required if `core/` changes; this design does not change it.
- **Page object discipline (IV)**: PASS. Tests do not gain locators. Date inputs and the feedback host stay on `PublicInquiriesPage`.
- **Warehouse as source of truth (V)**: PASS for this slice. The public inquiries contract remains UI versus `data/hasbara/db_sanity.yaml`. No business SQL is added.
- **Observability (VI)**: PASS. Screenshot and trace hooks stay. A default period or a header-only grid fails with the shown range or the named host.
- **Extract shared behavior only (VII)**: PASS. No second report needs this period toggle. The page reuses its own date inputs and `_poll_grid_data`. A new `core/` date picker is not added.

**Post-design re-check**: PASS. Apply verifies the live inputs after fill. The Screen 4 rows test asserts that range before reading. The feedback reader waits for a data cell on the survey-sent host and raises with step, selector, range, and cause. Shared readers are imported and not edited. The Hebrew strings and the golden file stay on the report. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/077-public-inquiries-feedback-date-range/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── date-range-apply.md
│   └── feedback-grid-ready.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/public_inquiries/page.py
  # EDIT: apply_date_range verifies read_date_range after fill
  #       date inputs are resolved again after Enter
  #       read_feedback_rows waits for a Screen 4 data cell
  #       header-only after that wait raises with diagnostics
tests/sanity/public_inquiries_dashboard/test_data_validation.py
  # EDIT: Screen 4 rows test asserts the YAML range before read_feedback_rows
tests/unit/test_public_inquiries_date_range.py
  # NEW if the verification can be driven without a portal
```

**Structure Decision**: Validation Core already has report-local date typing on other pages and a public inquiries paint wait. The public inquiries page owns this report's period toggle, date inputs, and Screen 4 feedback host. Fleet, Hosen, Authorities, and alerts keep their current date helpers.

## Complexity Tracking

No constitution violation. A new Layer 2 date picker would put one report's period toggle into every slicer caller, or it would add a generic API with a single caller. The page already owns `כלל התאריכים` and the bilingual inputs. Importing Hosen or population date helpers would pull those reports' labels onto this page.

## Implementation slices

Dependencies run downward. `tasks.md` remains the task list.

### Slice 1 — Audit confirmation

**Objective**: Implementation starts from the call flow already recorded here.

**Areas**: `tests/sanity/public_inquiries_dashboard/test_data_validation.py`, `pages/public_inquiries/page.py`, `core/components/slicer.py`.

**Findings to keep**:

1. The Screen 4 rows test calls `_apply_screen`, which calls `apply_date_range`. The range is requested and then left unverified.
2. `apply_date_range` returns after fill. It does not check `read_date_range()`.
3. `_date_field` uses `.first`. `_fill_date_input` keeps that locator across Enter.
4. `_wait_until_ready("screen_4")` waits for the survey-sent header only.
5. `_poll_grid_data` is best-effort. `_read_grid` returns `[]` for a header-only body.
6. `core/` has no date-range selector. Other dashboards' date helpers stay on those pages.

**Exit**: No product edit in this slice. The implementer re-reads those functions before changing them.

### Slice 2 — Date-range selection and settle

**Objective**: After Screen 4 opens, the live inputs show `01/10/2026 - 31/10/2026`.

**Areas**: `pages/public_inquiries/page.py`, `tests/sanity/public_inquiries_dashboard/test_data_validation.py`. See `contracts/date-range-apply.md`.

**Changes**:

1. Keep `_apply_screen` as the caller. Keep the YAML string as the source of the two dates.
2. Resolve the visible enabled start and end inputs, not the first matching node in the frame.
3. When the inputs are locked, click `כלל התאריכים` or `יום נוכחי` once, then wait until both inputs are visible and enabled.
4. Fill start and end with force-click, fill, and Enter. After Enter, resolve the input again before the next action.
5. Settle with the existing `_wait_for_report_settled`. Then require `read_date_range()` to equal the YAML range. Retry the fill once with newly resolved inputs. Raise with the shown range and the YAML range on a second mismatch.
6. Treat `כלל התאריכים`, `יום נוכחי`, and a current-day pair as an unsuccessful apply.
7. In `test_hasbara_screen4_feedback_rows_match_golden`, after `_apply_screen`, assert `page.read_date_range()` against `dashboard_info.date_range` with the existing `assert_value` helper. Keep locators out of the test.

**Exit**: A unit or source check shows apply re-reads the range. The live Screen 4 rows test fails on a default period before it reports `ui=[]`.

### Slice 3 — Feedback grid data readiness

**Objective**: After the YAML range is active, feedback rows are read from painted data cells.

**Areas**: `pages/public_inquiries/page.py`. See `contracts/feedback-grid-ready.md`.

**Changes**:

1. In `read_feedback_rows`, after the range is active, wait on `_feedback_table_host()` until `_poll_grid_data` sees a data cell. Use `self.timeout` for this Screen 4 wait.
2. Re-resolve the host on each evaluate, using the existing locator loop.
3. When the budget ends with headers and no data cell, raise `AssertionError` naming step `read_feedback_rows`, selector `visual-tableEx` containing `שליחת הסקר`, `read_date_range()`, and cause header-only body.
4. Leave `_wait_until_ready("screen_4")` on the header. Leave Screen 2 `_poll_grid_data` at 4000 ms and best-effort.
5. Keep `_assert_feedback_rows` as the golden compare. Keep `request_id` and `phone_number` matching.

**Exit**: A header-only Screen 4 body after a verified October range raises with those four diagnostic fields. Painted October rows reach the existing compare.

### Slice 4 — Gates

**Objective**: Offline checks pass without a browser. The live suite is the public inquiries sanity file.

**Exit**:

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q
```

When the portal session is up:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -v -k feedback_rows
.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/ -m sanity -v
```

A live load timeout stops the slice as an environment result. A Screen 4 range that stays on `כלל התאריכים` or on `19/12/2026`, or feedback `ui=[]` while the golden block has rows, is a code failure. Do not answer that failure by editing the golden file or by changing `core/`.

## Verification

| Requirement | Check |
|---|---|
| US1, FR-001, FR-002, FR-003, SC-001 | Live Screen 4 rows test asserts `read_date_range() == 01/10/2026 - 31/10/2026`. Apply source re-reads the inputs after fill. |
| US2, FR-004, FR-005, SC-002 | `read_feedback_rows` waits for a data cell. Header-only raises with step, selector, range, and cause. Golden rows compare when cells paint. |
| US3, FR-007, SC-004 | Diff has no `core/` file. Existing public inquiries and visual-table unit tests pass. Full public inquiries sanity suite passes. |
| FR-006, AC-005, SC-003, SC-005 | Golden file unchanged. Live sanity file passes when the portal session is up. |
| Plan requirement 4 | Targeted `-k feedback_rows`, full `public_inquiries_dashboard` sanity, shared-helper unit tests. Fleet smoke only if `core/` changes. |

## Risks

| Risk | What fails | Mitigation |
|---|---|---|
| Fill still does not commit on the Power BI date input | Apply raises with the shown current-day range. | Re-resolve the visible input, retry once, then fail with the shown and expected range. |
| Tab re-click restores the default period after apply starts | Rows would otherwise be read on `19/12/2026`. | Apply runs after `open_screen` and verifies the live range before the grid read. |
| October visual paints slower than 4000 ms | Feedback wait could raise header-only. | Screen 4 feedback wait uses `self.timeout` after the range is verified. |
| A real empty October table | The stricter wait raises. | Golden Screen 4 rows are non-empty. An empty October visual is a data failure, reported with the host and range. |
| Apply verification changes Screen 1–3 timing | Those screens already call `apply_date_range`. | Full public inquiries sanity suite is the regression gate. Filter tests already assert the range. |
| Implementation edits `core/` | Other dashboards can change. | Design leaves `core/` untouched. A `core/` edit makes fleet smoke required. |

**Compatibility**: No migration. `apply_date_range`, `read_date_range`, and `read_feedback_rows` keep their signatures. `_assert_feedback_rows` keeps its matching rules. Other reports keep their date helpers.

**Rollback**: Revert the public inquiries page methods and the Screen 4 rows assertion. `core/` and the golden file need no rollback because they are not edited. Spec 076 artifacts stay.

**Rollout**: Date-range verification lands first so a default period fails before the grid read. The Screen 4 data-cell wait lands next so a verified October range is read from painted rows. The targeted `-k feedback_rows` run lands before the full public inquiries suite. Shared unit tests run because those modules are on the call path even though they are not edited. The suite is opt-in by path.

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No `update-agent-context` script is present under `.specify/scripts/`. The marker edit is the update this command defines.

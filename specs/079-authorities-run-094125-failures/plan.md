# Implementation Plan: Fix Authorities Sanity Failures From Run 20261222_094125

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `079-authorities-run-094125-failures`) | **Date**: 2026-12-22 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/079-authorities-run-094125-failures/spec.md`, plus the `/speckit-plan` request to fix run `20261222_094125`. Evidence is 2 passed (Screens 3 and 4) and 5 failed.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`. Planning does not edit product code. Implementation waits for approval.

`.specify/feature.json` was pinned to `specs/078-authorities-sanity-stabilize`. That slice is the earlier run `20261220_084406`. This command's input is run `result/runs/20261222_094125`. Planning created `specs/079-authorities-run-094125-failures/` and repointed `feature.json` here. Spec 078 is not edited. Planning does not switch the git checkout.

## Summary

Five authorities sanity tests fail. Screens 3 and 4 stay the regression gate. `core/` is not edited.

Screen 5 is already in table view. `_read_summary_record` sees `view_mode: "הצג טבלה"` and calls `_read_wide_menu_rows`, which reopens `הצג כטבלה` on the open grid. The live menu is hierarchy commands. `_open_show_as_table` raises before the `try` / `finally` in `_read_wide_menu_rows`, so `חזרה לדוח` stays visible. `_export_grid_open` skips grids with a `רשות` column, so the open Screen 5 export is not recognized. Screens 6 and 7 then fail in `open_screen_by_title` because navigation titles are hidden.

Screen 1 already shows the Haifa view and painted survey count `18`. `_digit_text` returns `53` from `svg[aria-label^='GOALS_COUNT_MUNI']` before painted `text` / `tspan`.

Screen 2 live `protection_data.mamad_mamak` is `317,607` / `51.4%` against golden `313848` / `50.8`. Screen 7 never opened on this run. The reported later alerts mismatch for `מטה יהודה` is `4,843` against golden `5434`. Those two compares get a DWH check before any YAML edit. Reader code for those compares stays unchanged.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API already used by `AuthoritiesStatusPage`. No new package.

**Primary Dependencies**: Existing `_read_summary_record`, `_read_wide_menu_rows`, `_read_table_rows`, `_read_pivot_rows`, `_export_grid_open`, `_compact_back_visible`, `_back_to_report`, `open_screen_by_title`, `_read_survey_status`, and `_digit_text` on `pages/authorities_status/page.py`. Layer 2 is composed and not edited. Read-only SQL Server access already exists in `db/connection.py`.

**Storage**: `data/reshuyot/db_sanity.yaml` stays unchanged during reader fixes. Screen 2 and Screen 7 golden values change only after DWH verification. There is no `db/clients/` module for authorities today.

**Testing**:

- Targeted live, when a portal session is available:
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v`
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v`
- Regression gate: Screens 3 and 4, then the full authorities suite:
  - `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v`
- Existing unit, because shared visual helpers stay on the call path even though they are not edited: `.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`
- Constitution III applies to this slice only if `core/` or a navigation surface in Layer 0 changes. The design leaves `core/` unchanged, so fleet smoke is not a required gate. If an implementation edit touches `core/`, `pytest tests/ui/fleet_dashboard/` becomes required and must pass at 100%.
- A live portal or report-ready timeout stays a load failure.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing session fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. `core/` is not edited.

**Performance Goals**: Screen 5 summary read stays inside the existing page timeout. An already-open table is read without a second menu walk. No `networkidle`. No change to `DEFAULT_TIMEOUT` or `LOAD_TIMEOUT_MS`.

**Constraints**:

- Keep changes on the authorities report. Do not alter shared defaults or selectors in `core/`.
- Do not add `חזרה לדוח`, `הצג טבלה`, `הצג כטבלה`, or `רשויות הזינו את הסקר` to `core/`.
- Do not reopen the context menu when `חזרה לדוח` is already visible.
- Do not treat every `רשות` grid as Show as a table. Screen 3 uses that column on the normal report.
- Do not reverse `_digit_text` for every SVG caller.
- Do not edit `data/reshuyot/db_sanity.yaml` during Screen 1 or Screen 5 reader fixes.
- Do not update Screen 2 or Screen 7 golden values before DWH verification.
- Comments inside edited functions stay English.
- Do not switch git branches.
- Planning does not edit product code.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT after approval | Screen 5 reads the open table, detects export view by `חזרה לדוח`, returns in `finally`, and `open_screen_by_title` leaves table view first. Screen 1 survey count prefers painted text. |
| `tests/sanity/authorities_status_dashboard/` | NONE unless a page method cannot satisfy the current assertion | Current tests already compare the golden values. |
| `core/` | NONE | Shared portal and slicer helpers stay. |
| `data/reshuyot/db_sanity.yaml` | NONE until DWH verification | Screen 1 golden `18` stays. Screen 2 and Screen 7 values wait on DWH. |
| `specs/078-authorities-sanity-stabilize/` | NONE | Prior authorities plan stays. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. Login, catalog, iframe, and report-ready behavior stay on `ReportShell`. This slice edits the authorities page after approval.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `חזרה לדוח`, `הצג טבלה`, and the survey caption stay on the domain page. `core/` gains no label.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `read_screen_5_metrics`, `open_screen_by_title`, and `read_screen_1_metrics` keep their names and return shapes. Screens 3 and 4 stay the regression gate. Fleet smoke is required if `core/` changes; this design does not change it.
- **Page object discipline (IV)**: PASS. Tests do not gain locators. Table-view and survey locators stay on `AuthoritiesStatusPage`.
- **Warehouse as source of truth (V)**: PASS with a verification gate. Authorities sanity still compares UI to YAML. Screen 2 and Screen 7 golden values change only after a read-only DWH check. Business SQL stays out of `core/` and out of the page object. No authorities warehouse client exists today; the check uses `db.connection.create_db_engine`.
- **Observability (VI)**: PASS. Screenshot and trace hooks stay. A stuck table view fails with the visible controls. A survey miss fails with the painted or fallback digit.
- **Extract shared behavior only (VII)**: PASS. No second report needs this Screen 5 `רשות` export view or the Screen 1 `GOALS_COUNT_MUNI` card. The page reuses its own back-to-report and SVG readers.

**Post-design re-check**: PASS. Screen 5 reads the already-open table and returns in `finally`. `open_screen_by_title` clicks `חזרה לדוח` first. Screen 1 filled count is the painted survey digit, with `aria-label` as fallback. Screen 2 and Screen 7 YAML edits wait on DWH. Shared readers in `core/` are not edited. The Hebrew strings stay on the report. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/079-authorities-run-094125-failures/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── screen5-table-nav.md
│   ├── screen1-survey-count.md
│   └── golden-dwh-verify.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT after approval:
  #   Screen 5 summary from the already-open table/pivot
  #   export-open detection via חזרה לדוח, including רשות grids
  #   Screen 5 finally return to the report
  #   open_screen_by_title clicks חזרה לדוח first
  #   Screen 1 survey filled from painted text/tspan, aria-label fallback
tests/sanity/authorities_status_dashboard/
  # NONE unless the current assertions cannot be satisfied
data/reshuyot/db_sanity.yaml
  # NONE until DWH verification
```

**Structure Decision**: Validation Core already has authorities Show-as-a-table helpers, a compact `חזרה לדוח` click, pivot readers, and Screen 1 SVG digit reads. This slice stays on `pages/authorities_status/page.py`. Fleet, public inquiries, Hosen, and alerts keep their current helpers.

## Complexity Tracking

No constitution violation. Detecting export view by `חזרה לדוח` stays on the authorities page because Screen 5's export grid has a `רשות` column and Screen 3's normal grid has the same column. A `core/` change would spread that report-specific table view into every dashboard. DWH verification stays outside the page object because authorities sanity currently has no warehouse client, and business SQL does not belong in `core/`.

## Implementation slices

Dependencies run downward. `tasks.md` remains the task list. Do not edit product files until this plan is approved.

### Slice 1 — Audit confirmation

**Objective**: Implementation starts from the call flow already recorded here.

**Areas**: `pages/authorities_status/page.py`, `tests/sanity/authorities_status_dashboard/`, `data/reshuyot/db_sanity.yaml`, run `result/runs/20261222_094125`.

**Findings to keep**:

1. Screen 5 `view_mode` is `הצג טבלה`. `_read_summary_record` calls `_read_wide_menu_rows`.
2. `_read_wide_menu_rows` opens Show as a table before `try` / `finally`.
3. The live Screen 5 grid is already table view with `חזרה לדוח` and column `רשות`.
4. `_non_authority_export_grid` skips `רשות` grids, so `_export_grid_open` is false on that view.
5. Screens 6 and 7 fail in `open_screen_by_title` while `חזרה לדוח` is still listed.
6. Screen 1 screenshot paints `18`. The compare read `53` from `_digit_text` `aria-label`.
7. Screen 2 live `mamad_mamak` is `317,607` / `51.4%`. Other protection buckets on the same screenshot also differ.
8. Screen 7 never opened. The reported `4,843` vs `5434` mismatch is confirmed after navigation works.
9. Screens 3 and 4 passed. `core/` is not the failure site.

**Exit**: No product edit in this slice. The implementer re-reads those functions before changing them.

### Slice 2 — Screen 5 table view and navigation

**Objective**: Screen 5 reads the open table and returns to the report. Screens 6 and 7 can open.

**Areas**: `pages/authorities_status/page.py`. See `contracts/screen5-table-nav.md`.

**Changes**:

1. If compact `חזרה לדוח` is visible, treat Show as a table as open, even when the grid has `רשות`.
2. When `view_mode == "הצג טבלה"`, read `show_as_table_summary` from the visible table or pivot. Reuse `_read_pivot_rows`, `_read_open_export_rows`, or the already-visible grid. Do not call `_open_show_as_table`.
3. If `חזרה לדוח` is visible, `_read_summary_record` reads that open grid and does not reopen the context menu.
4. Wrap the Screen 5 summary path so `_back_to_report` runs in `finally`, including when the read raises. Move `_open_show_as_table` inside the `try` if `_read_wide_menu_rows` remains on the path.
5. Keep `_back_to_report` as the return helper. A missed click while `חזרה לדוח` is visible is a failure, not a clean return.
6. At the start of `open_screen_by_title`, click `חזרה לדוח` when it is visible, then search for screen navigation.
7. Do not drop the `רשות` skip for every grid. Screen 3 still uses that column on the normal report.

**Exit**: Screen 5 no longer fails with hierarchy menu items. After Screen 5, Screen 6 finds `התייצבות יקל"ר`. Screens 3 and 4 still pass.

### Slice 3 — Screen 1 survey count

**Objective**: `survey_status.filled` returns the painted `18`.

**Areas**: `pages/authorities_status/page.py`. See `contracts/screen1-survey-count.md`.

**Changes**:

1. Keep `read_screen_1_metrics` and the golden walk. Do not edit the YAML integer.
2. For `filled`, target the visible survey card SVG next to `רשויות הזינו את הסקר`.
3. Read painted `text` / `tspan` first.
4. Keep `aria-label` strictly as a fallback when painted text has no digit.
5. Leave `_digit_text` order unchanged for status counts and facility SVG callers unless a later Screen 1 compare proves those callers have the same stale-label bug.
6. Leave Screen 4 `_survey_filled_count` unchanged.

**Exit**: The Screen 1 compare sees `18` for `survey_status.filled`.

### Slice 4 — DWH verification for Screen 2 and Screen 7

**Objective**: Confirm whether live Screen 2 and Screen 7 values match the warehouse before any golden edit.

**Areas**: live Screen 2 and Screen 7 reads, read-only DWH, `data/reshuyot/db_sanity.yaml`. See `contracts/golden-dwh-verify.md`.

**Changes**:

1. Do not change `_read_protection_data` or the Screen 7 alerts reader to force a golden match.
2. After Slice 2, re-run Screen 2 and Screen 7 and record live values.
3. Query DWH read-only for Screen 2 `protection_data` under date `10/03/2026`, `מחוז דרום`, `נפת לכיש`.
4. Query DWH read-only for Screen 7 `מטה יהודה` / `מתחילת_המלחמה` after that screen opens.
5. Update YAML only when DWH matches the live UI and differs from golden.
6. If DWH still matches YAML, leave the golden file and report the mismatch.
7. If DWH cannot be queried, leave the golden file.

**Exit**: A written DWH decision exists for each mismatched golden path. YAML is unchanged unless that decision approves the live value.

### Slice 5 — Gates

**Objective**: Passing screens stay green. Reader failures are fixed. Data compares wait on DWH.

**Exit**:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q
```

When the portal session is up:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v
```

A live load timeout stops the slice as an environment result. A Screen 5 hierarchy-menu miss, a leftover `חזרה לדוח` before Screen 6, or a Screen 1 filled count of `53` is a code failure. A Screen 2 or Screen 7 golden mismatch after navigation works is a DWH decision, not a reader rewrite. Do not answer a remaining reader failure by editing the golden file or by changing `core/`.

## Verification

| Requirement | Check |
|---|---|
| US1, FR-001, FR-003, SC-001 | Screen 5 summary is read from the already-open table. The failure is no longer `'הצג כטבלה' was not in the context menu`. |
| US1, FR-002 | Open export view is true when `חזרה לדוח` is visible on a `רשות` grid. |
| US1, FR-004 | A Screen 5 summary error still returns to the report. |
| US1, FR-005, SC-002 | `open_screen_by_title` clicks `חזרה לדוח` first. Screens 6 and 7 find their titles. |
| US2, FR-006, FR-007, SC-003 | Screen 1 `survey_status.filled` is `18` from painted text. |
| US3, FR-008, FR-009, SC-006 | YAML stays unchanged until DWH verification. |
| US1, FR-010, FR-011, SC-004, SC-005 | Diff has no `core/` file. Screens 3 and 4 stay green. |

## Risks

| Risk | What fails | Mitigation |
|---|---|---|
| `חזרה לדוח` click is skipped because `_export_grid_open` is false | Screens 6 and 7 stay on Screen 5 table view. | Detect open export by the compact back control. `open_screen_by_title` clicks it first. |
| Summary read uses the detail row `שפיר` instead of the totals row | Screen 5 summary values miss `סך_הכל`. | Collapse the open table the same way `_collapsed_summary` already skips `רשות` detail rows. |
| `_read_wide_menu_rows` still opens the menu before `try` | A later menu miss leaves table view open. | Put the open call inside `try`, and keep Screen 5 `finally`. |
| Screen 3 `רשות` grid is treated as export | Screen 3 regresses. | Require visible `חזרה לדוח`. Do not key export-open on `רשות` alone. |
| Global `_digit_text` change alters status counts | Screen 1 status or facility compares fail. | Scope painted-first read to the Screen 1 survey card. |
| YAML is updated from the Screen 2 screenshot | Golden file drifts from DWH. | Slice 4 blocks YAML edits until warehouse values are recorded. |
| Implementation edits `core/` | Other dashboards can change. | Design leaves `core/` untouched. A `core/` edit makes fleet smoke required. |

**Compatibility**: No migration. `read_screen_5_metrics`, `read_screen_1_metrics`, and `open_screen_by_title` keep their signatures. Other reports keep their table and SVG helpers.

**Rollback**: Revert the authorities page methods. `core/` needs no rollback because it is not edited. Golden rollback is needed only if Slice 4 later changes YAML.

**Rollout**: Screen 5 table read and report return land first so Screens 6 and 7 can open. Screen 1 painted survey read lands next. DWH verification for Screen 2 and Screen 7 lands after those screens can be read. Targeted screen tests land before the full authorities suite. Shared visual-table unit tests run because those modules are on the call path even though they are not edited. The suite is opt-in by path.

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No `update-agent-context` script is present under `.specify/scripts/`. The marker edit is the update this command defines.

# Implementation Plan: Credit Consumption Live Sanity Readers

**Branch**: `fix/credit_consumption` (planning does not switch the checkout; spec directory `082-credit-consumption-live-sanity`) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/082-credit-consumption-live-sanity/spec.md`, plus the `/speckit-plan` request to make all 6 credit sanity tests pass against the live portal with no skips.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`. Planning does not edit product code.

`.specify/feature.json` was pinned to `specs/081-marsal-row-pair-read`. That slice already has a plan. This command's input is the credit consumption live-suite failure from run `result/runs/20261223_133625`. Planning created `specs/082-credit-consumption-live-sanity/` and repointed `feature.json` here. Spec 081, spec 044, and spec 046 are not edited. Planning does not switch the git checkout.

## Summary

Run `result/runs/20261223_133625` finished `1 failed, 4 skipped, 1 error`. The first test timed out on a blank catalog; the next test opened the dashboard. KPI read returned `{}` after `פורים 2026` because cards and slicers still bind to constructor `frame_locator("main iframe")` while navigate uses `_report_frame()`, and a miss on every title collapses the map. Trends Show as a table still searches `TRENDS_CHART = "מגמת הוצאות"` while the live title already stored for toggles is `_TRENDS_TITLE = "סכום הוצאות לפי יום בשבוע"`. Authority and alerts skipped in under a second, which matches a title miss. The export test read only the visible virtualized viewport (`-15,328.06` to `1,661.00`) and kept `\xa0` in subcategory keys, so golden `מגאר` `"1,944.97"` and the other four golden export rows were absent.

This pass rebinds Screen 1 readers to `_report_frame()`, copies live titles onto the page, scrolls the export grid, folds `\xa0` without rewriting YAML, and fails empty reads when the dashboard is open and golden data exists. Skip stays only for a genuinely absent visual.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API already used by `CreditConsumptionPage`. No new package.

**Primary Dependencies**: Existing `_report_frame()`, `KPI`, `Slicer`, Show as a table helpers, `_visible_table_rows`, and Layer 2 `collect_virtualized_rows`. Standard-library string fold for `\xa0`.

**Storage**: N/A. `data/credit/db_sanity_purim2026.yaml` is not edited. No SQL.

**Testing**:

- Gate: `.\venv\Scripts\python.exe -m pytest tests/sanity/credit_consumption_dashboard/test_data_validation.py -m sanity -v`
- If that run hits one catalog timeout, retry the same command once.
- Smoke: `.\venv\Scripts\python.exe -m pytest tests/ui/credit_consumption_dashboard/`
- Pass means 6 passed, 0 skipped, 0 failed, 0 errors, and golden export rows for `מגאר`, `אופקים`, `טירה`, `גן יבנה`, and `מעלה יוסף`.
- Constitution III applies only if `core/` or a shared navigation surface changes. The design leaves both unchanged, so fleet smoke is not a required gate.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `credit_consumption_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/credit_consumption/credit_consumption_page.py`. Layer 2 `KPI`, `Slicer`, and `collect_virtualized_rows` are called, not edited.

**Performance Goals**: Export scroll finishes inside `self.timeout`. Catalog retry is one extra suite run, not a longer `LOAD_TIMEOUT_MS`. No `networkidle`.

**Constraints**:

- Edit `pages/credit_consumption/credit_consumption_page.py`.
- Edit sanity tests only for comparison or erroneous skip logic.
- Touch `pages/credit_consumption/page.py` only if the re-export must change.
- Do not edit `data/credit/db_sanity_purim2026.yaml`.
- Do not invent Hebrew titles. Copy them from the live report.
- Do not broaden skips to hide a broken reader.
- Do not modify `core/` unless a repeated catalog timeout cannot be fixed on the credit page.
- Do not modify `pages/marsal`, `pages/authorities_status`, `pages/hosen_status`, fleet, alerts, or status picture.
- Do not modify `verify_freshness`.
- Comments inside edited functions stay English.
- Do not switch git branches.
- Planning does not edit product code.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/credit_consumption/credit_consumption_page.py` | EDIT | Frame bind, live titles, export scroll, `\xa0` fold. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py` | EDIT | Fail empty reads; fold comparison keys. |
| `pages/credit_consumption/page.py` | NONE unless re-export breaks | Smoke import stays. |
| `data/credit/db_sanity_purim2026.yaml` | NONE | Golden oracle stays. |
| `core/` | NONE | Shared readers stay. |
| `tests/ui/credit_consumption_dashboard/` | NONE | Smoke stays a freshness check. |
| `specs/044-credit-consumption-sanity/` | NONE | Original build slice stays. |
| `specs/046-credit-ui-validation/` | NONE | Original comparison slice stays. |
| `specs/081-marsal-row-pair-read/` | NONE | Prior pinned plan stays. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `CreditConsumptionPage` subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay on Layer 0. The page rebinds domain readers to `_report_frame()`. It does not copy portal navigation.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. Credit titles stay on the credit page.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. Public methods `read_kpi_metrics`, `read_daily_trends`, `read_expenses_by_authority`, `read_daily_alerts`, `read_export_table`, `apply_filters`, and `open_export_page` keep their names and return shapes. Credit smoke remains the freshness gate. Fleet smoke is not required because `core/` stays unchanged.
- **Page object discipline (IV)**: PASS. Tests still call the page. Locators, titles, scroll, and waits stay on `CreditConsumptionPage`.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/credit/db_sanity_purim2026.yaml`. No business SQL is added.
- **Observability (VI)**: PASS. Screenshot, CSV, and HTML run artifacts stay.
- **Extract shared behavior only (VII)**: PASS. The page may compose existing `collect_virtualized_rows`. Credit titles and export headers stay on the domain page.

**Post-design re-check**: PASS. The design edits the credit page and the sanity skip/compare helpers. Live titles are copied during implementation. The golden file, `core/`, `verify_freshness`, spec 044, spec 046, and spec 081 stay. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/082-credit-consumption-live-sanity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── screen1-readers.md
│   └── export-table-scroll.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/credit_consumption/credit_consumption_page.py
  # EDIT: KPI/Slicer bind to _report_frame()
  #       _KPI_SPECS titles copied from live cards
  #       trends Show as a table uses _TRENDS_TITLE
  #       AUTHORITY_CHART / ALERTS_CHART verified live
  #       read_export_table scrolls the virtualized grid
  #       _plain_cell folds \xa0 to a regular space
pages/credit_consumption/page.py
  # NONE — re-export stays
tests/sanity/credit_consumption_dashboard/test_data_validation.py
  # EDIT: empty golden reads fail; skip only if visual absent
  #       comparison keys fold \xa0 / whitespace
data/credit/db_sanity_purim2026.yaml
  # NONE
core/
  # NONE — collect_virtualized_rows may be imported, not edited
tests/ui/credit_consumption_dashboard/
  # NONE
```

**Structure Decision**: Validation Core domain page. The credit page owns this report's titles, frame bind, Show as a table lookup, and export scroll. Layer 2 stays report-agnostic. The golden file stays Layer 3 under `data/credit/`.

## Complexity Tracking

No constitution violation. The page already composes `KPI` and `Slicer`. This slice changes which frame those collaborators search and which live titles the readers use. A Layer 2 change would alter every dashboard.

## Implementation slices

Dependencies run downward. `tasks.md` remains the task list.

### Slice 1 — Audit confirmation

**Objective**: Implementation starts from the call flow already recorded here.

**Areas**: `pages/credit_consumption/credit_consumption_page.py`, `tests/sanity/credit_consumption_dashboard/test_data_validation.py`, run `result/runs/20261223_133625`.

**Findings to keep**:

1. `__init__` binds `KPI` and `Slicer` to `frame_locator("main iframe")`.
2. `navigate()` and `READY_VISUAL` use `_report_frame()`.
3. `read_kpi_metrics()` returned `{}` after `פורים 2026`.
4. `read_daily_trends()` searches `TRENDS_CHART = "מגמת הוצאות"`.
5. Toggle clicks already use `_TRENDS_TITLE = "סכום הוצאות לפי יום בשבוע"`.
6. Export read used `_visible_table_rows()` only.
7. `_plain_cell` does not fold `\xa0`.
8. `_assert_nested` and `_assert_golden_rows` skip on empty reads.
9. Catalog timeout screenshot is blank; the next test opened the dashboard.

**Exit**: No product edit in this slice. The implementer re-reads those functions before changing them.

### Slice 2 — Frame bind and live titles

**Objective**: Screen 1 readers see the same frame as navigate, and they search live titles.

**Areas**: `pages/credit_consumption/credit_consumption_page.py`. See `contracts/screen1-readers.md`.

**Changes**:

1. Bind `KPI`, `Slicer`, and period locators through `_report_frame()`.
2. Open Screen 1 on the live portal and copy KPI card titles into `_KPI_SPECS`.
3. Point `read_daily_trends()` at `_TRENDS_TITLE`.
4. Copy live authority and alerts titles into `AUTHORITY_CHART` and `ALERTS_CHART` when the painted strings differ.
5. Keep omitting a missing KPI card. Do not collapse the map to `{}` when other cards read.

**Exit**: A source read shows readers using `_report_frame()` and live titles. Trends no longer search `מגמת הוצאות`.

### Slice 3 — Fail versus skip

**Objective**: Empty reads fail when the dashboard is open and golden data exists.

**Areas**: `tests/sanity/credit_consumption_dashboard/test_data_validation.py`, plus optional rendered checks on the credit page.

**Changes**:

1. Replace empty-map and empty-list `pytest.skip` with assertions when the golden block is non-empty.
2. Skip only when the KPI cards, chart title, or export grid are absent.
3. Do not add skips that hide a broken reader.

**Exit**: The six tests cannot skip because a reader returned `{}` or `[]` on an open dashboard.

### Slice 4 — Export scroll and key fold

**Objective**: Every golden export row is collected and compared.

**Areas**: `pages/credit_consumption/credit_consumption_page.py`, export comparison in the sanity module. See `contracts/export-table-scroll.md`.

**Changes**:

1. Scroll the virtualized grid until golden keys are found or the table ends. Compose `collect_virtualized_rows` if that helper fits the credit grid.
2. Fold `\xa0` and whitespace in stored cells and comparison keys.
3. Keep `quantity` as `int` and `amount` as a comma-formatted string.
4. Keep the key `(transaction_date, authority_name, sub_category)`.
5. Do not edit YAML and do not drop `מגאר`.

**Exit**: A source read shows a scrolled export read and folded keys. Golden amount `"1,944.97"` can match.

### Slice 5 — Gates

**Objective**: The live sanity suite and credit smoke pass.

**Exit**:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/credit_consumption_dashboard/test_data_validation.py -m sanity -v
.\venv\Scripts\python.exe -m pytest tests/ui/credit_consumption_dashboard/
```

If the sanity command hits one catalog timeout, retry it once. A repeated catalog timeout is a navigation defect. A skip, fail, or error after readers are fixed is a code failure. Do not answer that failure by editing the golden file.

## Verification

| Requirement | Check |
|---|---|
| US1, FR-001, FR-002 | KPI/slicer bind uses `_report_frame()`. Live card titles are copied. `read_kpi_metrics()` matches golden keys. |
| US2, FR-003, FR-004 | Trends use `סכום הוצאות לפי יום בשבוע`. Authority and alerts use live titles. |
| US2, US3, FR-005 | Empty reads fail when visuals are present. Skip only if a visual is absent. |
| US3, FR-006, FR-007, FR-008 | Export scroll finds all five golden authorities. `\xa0` folds. `quantity` int. `amount` keeps commas. |
| US4, SC-001 | Live sanity run is 6 passed, 0 skipped, 0 failed, 0 errors. One catalog timeout may be retried once. |
| US5, FR-012, SC-003 | Credit smoke stays green. `verify_freshness` is unchanged. |
| FR-010, FR-011, SC-004 | YAML and `core/` stay unchanged unless a repeated catalog timeout cannot be fixed on the credit page. |

## Risks

| Risk | What fails | Mitigation |
|---|---|---|
| Live KPI, authority, or alerts title differs from the current constant | Reader still returns empty. | Copy the painted title during implementation. Do not invent one. |
| `_report_frame()` at `__init__` runs before the iframe exists | Bind misses again. | Rebind at read/apply time, after navigate. |
| Export virtualizer paints slowly after scroll | A golden row is skipped. | Use the existing collect helper: wait for animation frames and stop only when scroll cannot advance. |
| `\xa0` remains in a comparison key | Golden regular space misses. | Fold in the reader and in the test key. Do not rewrite YAML. |
| Catalog timeout repeats | First test errors again. | Retry once. If it repeats, fix credit-page waits. Edit `core/` only if that cannot recover. |
| Implementation edits `core/` | Other dashboards can change. | Design leaves `core/` untouched. A `core/` edit makes fleet smoke required. |

**Compatibility**: No migration. Public reader names and golden shapes stay. Other dashboards keep their own page objects.

**Rollback**: Revert the credit page and the sanity skip/compare helpers. `core/` and the golden file need no rollback because they are not edited. Spec 044, spec 046, and spec 081 artifacts stay.

**Rollout**: Frame bind and live titles land first so Screen 1 readers can return data. Skip guards land next so empty reads fail. Export scroll and key fold land last. The live sanity suite runs, with one catalog retry if needed, then credit smoke.

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No `update-agent-context` script is present under `.specify/scripts/`. The marker edit is the update this command defines.

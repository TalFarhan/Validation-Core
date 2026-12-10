# Implementation Plan: Authorities Status Screen 3 YAML Sanity

**Branch**: `054-authorities-screen2-sanity` (git checkout stays; spec directory `060-authorities-screen3-sanity`) | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/060-authorities-screen3-sanity/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/059-screen3-golden-blocks`. That
slice inventories Screen 3 golden diffs and forbids an authorities Screen 3
test. This command's input is the authorities Screen 3 sanity test for
`dashboard.screen_3_reference_yaklar`, so planning created
`specs/060-authorities-screen3-sanity/` and repointed `feature.json` here.
Specs 054, 056, 057, 058, and 059 are not edited. Planning does not switch
the git checkout.

## Summary

Add Screen 3 coverage for הערכת מצב רשויות on the existing authorities page,
following Screen 2 (`test_authorities_screen2_matches_golden` and
`pages/authorities_status/page.py`).

The golden block already exists at `dashboard.screen_3_reference_yaklar` in
`data/reshuyot/db_sanity.yaml`. It has `title`, `date`, `table_data`, and
`show_as_table_summary`. It has no `filters` key today.

`AuthoritiesStatusPage` already opens the report
(`DASHBOARD_SEARCH_TERM = הערכת מצב רשויות`) and already owns
`extract_visual_as_table` / `_open_show_as_table`. The menu pattern
`הצג\s*כ?\s*טבלה` matches both `הצג טבלה` and `הצג כטבלה`, then
`_back_to_report` clicks `חזרה לדוח`. `VisualTable.read_rows` matches only
`הצג כטבלה` and `Show as a table`, so Screen 3 does not call it.

This slice adds `open_screen_3(title)`, `select_screen_3_filter`,
`wait_for_screen_3_idle`, `screen_3_section_visible`, and
`read_screen_3_metrics`. The new test
`test_authorities_screen3_matches_golden` loads the block, opens Screen 3
from `title`, applies `date` then `filters`, and walks every other key.
`title` is navigation only. Required anchors are `table_data` and
`show_as_table_summary`. Row identity in the new test recognizes `רשות`
after the Screen 2 keys.

A Screen 3 grid read keeps every visible line of a cell and folds header
whitespace to `_`. Screen 2's first-line read stays the default. The golden
file changes only inside this block, and only when the corrected export
omits a field. Empty data, `NaN`, `Error`, or a broken layout stops the slice.

## Technical Context

**Language/Version**: Python 3.11+. Golden files are PyYAML. The page is the existing Playwright page object.

**Primary Dependencies**: `pytest`, `PyYAML`, Playwright through the existing `authorities_status_dashboard` fixture (`bind_dashboard`). Layer 2 `Slicer` for a district or sub-district filter when the golden block declares one. Existing `_select_date` for the date combobox. Existing `extract_visual_as_table` for Show as a table. Existing `collect_virtualized_rows` when the main table is virtualized. No new package. No SQL client.

**Storage**: `data/reshuyot/db_sanity.yaml`, block `dashboard.screen_3_reference_yaklar`. The page does not load the file. Sibling blocks `screen_1_national_status` and `screen_2_service_targets` stay unchanged.

**Testing**:
- New test: `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`
- Marker `sanity` matches Screen 1 and Screen 2. Verbosity `-v` matches `pytest.ini` `addopts` and the Screen 2 command used by later slices.
- Screen 2 confirmation, only when a shared helper's default output changes: `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v`
- Screen 1 is not a gate and is not edited. Fleet smoke is not a gate: Layer 0, Layer 2, and the fleet page are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing sanity fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML `data/reshuyot/`. Sanity tests `tests/sanity/authorities_status_dashboard/`.

**Performance Goals**: N/A. One catalog open, one Screen 3 navigation, the declared date and filters, one main-table read, one Show-as-a-table export, and one return to the report. No new waits.

**Constraints**:

- `title` (`התייחסויות יקל"ר` in the current file, including quote variants from `_quote_spellings`) is an argument to `open_screen_3`. The walk skips it. The page does not assert it and does not embed it as a constant.
- Apply `date` when present, then `filters` in YAML key order. The current block has a date and no filters. A string is one selection. A list is one selection per item. A later call does not clear the earlier label.
- `table_data` is the visible main grid whose header identifies `רשות`, the same way Screen 2 finds the district grid by `מחוז`. Other columns are copied from the visible headers. There is no column whitelist.
- `show_as_table_summary` comes from `extract_visual_as_table(..., prefer_native=False)` so the context menu runs. The call returns through `_back_to_report`. `VisualTable.read_rows` is not used.
- Header whitespace folds to a single `_` after bidi marks are stripped. Cell text on the Screen 3 path joins every visible line. `_read_plain_grid` keeps `split("\n")[0]` for Screen 2.
- The Screen 3 test owns `_row_identity`. Order: `name`, `date`, `English_Date`, `מחוז`, `רשות`, else `title`. Screen 1 and Screen 2 helpers stay.
- No `sleep`, `wait_for_timeout`, or `networkidle`.
- No hardcoded date, filter value, municipality name, column name, or expected number in the page or the test.
- Golden edits are in-place, UTF-8, one key per line, limited to this block, and only after a corrected read shows the live export omitted the field. `NaN`, `Error`, an empty table, or a broken layout where rows are expected stop the slice.
- Do not switch git branches. Do not edit `core/`, root `conftest.py`, or specs 054, 056, 057, 058, and 059.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT | Additive Screen 3 open, select, idle, visibility, and `read_screen_3_metrics`. Reuse date, slicer, and `extract_visual_as_table`. |
| `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` | NEW | Load `screen_3_reference_yaklar`, walk keys, anchors, `רשות` identity. |
| `docs/COVERAGE_CATALOG.md` | EDIT | Add the Screen 3 block beside Screen 1 and Screen 2. Existing rows stay. |
| `data/reshuyot/db_sanity.yaml` | EDIT only inside `screen_3_reference_yaklar`, and only when the corrected export omits a field | Sibling Screen 1 and Screen 2 blocks stay. |
| `tests/sanity/authorities_status_dashboard/conftest.py` | NONE | Existing `authorities_status_dashboard` fixture. |
| `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` | NONE | |
| `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` | NONE | |
| `core/` | NONE | `VisualTable` stays limited to `הצג כטבלה`. |
| `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/`, `specs/058-extended-golden-blocks/`, `specs/059-screen3-golden-blocks/` | NONE | Closed or separately owned slices. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `AuthoritiesStatusPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. Screen 3 navigation reuses `_click_page_nav` / `_page_nav_labels`. Date reuses `_select_date`. A declared district filter composes `Slicer`. Show as a table stays on the domain helper that already accepts `הצג טבלה`.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. The Screen 3 title, `רשות`, and Hebrew menu labels stay on `pages/authorities_status/page.py` and in `data/reshuyot/db_sanity.yaml`. `core/` is not edited. Root `conftest.py` does not import the page. The page does not load the YAML.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. Screen 3 methods are additive. Screen 1 and Screen 2 public methods and their tests stay. Fleet smoke is not the gate because Layer 0, Layer 2, and the fleet page are not edited. A shared grid helper keeps Screen 2's first-line default, so Screen 2's contract stays.
- **Page object discipline (IV)**: PASS. The test calls `open_screen_3`, `select_screen_3_filter`, `wait_for_screen_3_idle`, `screen_3_section_visible`, and `read_screen_3_metrics`. Locators stay on the page.
- **Warehouse as source of truth (V)**: PASS for this slice. The work is the existing authorities sanity contract: UI versus `data/reshuyot/db_sanity.yaml`. No business SQL is added to Layer 0 or to a new client. A later warehouse slice is out of scope.
- **Observability (VI)**: PASS. The new test is a normal pytest sanity test. CSV, screenshot, and trace hooks on the shared session stay. Failure text stays `<yaml path>: ui=... golden=...`. `--reportportal` stays opt-in in `pytest.ini`.
- **Extract shared behavior only (VII)**: PASS. Screen 3 composes `Slicer`, `collect_virtualized_rows`, and the existing domain `extract_visual_as_table`. No new generic reader is added under `core/` or `tests/helpers/`. Assertion helpers stay private in the Screen 3 test. `VisualTable` is left unchanged because widening its menu tuple would be a Layer 2 edit this screen does not need.

**Post-design re-check**: PASS. Phase 1 adds no `core/` surface, no Screen 1 or Screen 2 test edit, no SQL client, and no branch switch. The contract sends Show as a table through `extract_visual_as_table` with `prefer_native=False`, skips `title`, and fails when `table_data` or `show_as_table_summary` was not checked. A golden edit is limited to a field the corrected Screen 3 export omits. Screen 2's first-line grid read remains the default.

## Project Structure

### Documentation (this feature)

```text
specs/060-authorities-screen3-sanity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── authorities-screen3-sanity.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT: open_screen_3, select_screen_3_filter, wait_for_screen_3_idle,
  #       screen_3_section_visible, read_screen_3_metrics
tests/sanity/authorities_status_dashboard/test_screen3_sanity.py
  # NEW: test_authorities_screen3_matches_golden
docs/COVERAGE_CATALOG.md
  # EDIT: Screen 3 rows under the authorities sanity section
data/reshuyot/db_sanity.yaml
  # EDIT only screen_3_reference_yaklar, and only for an omitted export field
core/                               # NOT touched
```

**Structure Decision**: Keep the compare in a new authorities Screen 3 test
that mirrors Screen 2's loader, marker, filter order, and tree walk. Keep
the reader on `AuthoritiesStatusPage`. Leave `VisualTable` and the Screen 1
and Screen 2 modules alone.

## Complexity Tracking

No constitution violations require justification.

The Screen 3 menu path stays on the domain helper because `VisualTable.read_rows`
does not offer `הצג טבלה`. That is a composition choice, not a new generic API.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — why this slice is 060, why `extract_visual_as_table` is the Show-as-a-table path, where `רשות` is recognized, and how multi-line cells and the summary mapping are read.
- [data-model.md](./data-model.md) — the loaded block and the dict `read_screen_3_metrics()` returns.
- [contracts/authorities-screen3-sanity.md](./contracts/authorities-screen3-sanity.md) — page methods, the walk, anchors, and the golden-edit rule.
- [quickstart.md](./quickstart.md) — files to touch, the pytest command, and when Screen 2 is re-run.

# Implementation Plan: Screen 7 Split Grid and Gap Tab

**Branch**: `main` (git checkout stays; spec directory `070-screen7-gap-tab-scope`) | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/070-screen7-gap-tab-scope/spec.md`, plus the `/speckit-plan` direction for two Screen 7 misses in `_read_tab_section`:

1. While Show as a table is open on `התרעות`, the split data table is in the active report frame (`< חזרה לדוח`, column `מתחילת המלחמה`, row `מטה יהודה` = `5,434`). The current lookup uses `_visuals_under_tab` and reports `visuals=` empty, then raises `header was not visible`. Read that grid, then return to the report in `try` / `finally`.
2. Immediately after `פילוח סיבות לפערי פתיחה`, and before `נתוני פתיחת מוס"ח` is clicked, read `פער` and `פער_מופיע` from the gap grid so `סיום לימודים` is `1`. Reject the institutions grid (`סה"כ` `12` or zero columns) and the lower summary cards (`כל הרשויות`, `שינוי מגמה חיובי`). On a mismatch, log that grid's column headers and the `סיום לימודים` row.

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`. The tasks file already in this directory describes the earlier gap-grid scope and the previous "call `_read_menu_rows`" alerts pass. Regenerate it before implementation so the tasks match this revision.

`.specify/feature.json` stays pinned to `specs/070-screen7-gap-tab-scope`. Spec 069 is not edited. Planning does not switch the git checkout.

## Summary

`bottom_tabs_section.alerts` is the only golden child with `time_range_filter`. `_read_tab_section` already clicks `התרעות`, waits, clicks `מתחילת המלחמה`, and waits again. `secondary_time_range` `שבוע אחרון` is confirmed with `_confirm_label`. It is not clicked.

The chart is a bar visual until Show as a table. The existing action is `_open_show_as_table`: right-click, keyboard menu, then the visual `...` button (`אפשרויות` / `More options`), including the hover that reveals a toolbar only while the pointer is over the chart. `_click_show_table_in_any_frame` clicks `הצג כטבלה` / `Show as a table`. That action stays. It is not rewritten. Screens 1–6, compliance, and the daily trend keep calling it through `_read_menu_rows` and `extract_visual_as_table`.

The miss is what happens after the view opens. The split layout paints the chart and a data table, with `< חזרה לדוח` (the leading `<` is already stripped by `_back_label_text`). That table is not a `visualContainer` under the tab title, so `_visuals_under_tab` returns `[]` and the raise is `התרעות.table_data: header was not visible (export_keys=..., visuals=)`. `_read_menu_rows` cannot fix this from the alerts branch: it reads with `_read_open_export_rows` (only `_report_frame()` and `self.page`) and calls `_back_to_report` in its own `finally` before `_read_tab_section` can see the split grid. The back control is already found through `_export_search_roots` (content frame, every other frame, then the host page). The split grid has to be resolved on those same roots, while the back control is visible.

The alerts edit is the `use_header_visual` branch of `_read_tab_section`. A grid already under the tab whose headers expose `מתחילת_המלחמה` is still read in place with `_read_header_rows`, and the menu stays closed. Otherwise call `_open_show_as_table(self._open_tab_chart(), tab_name)`, then in `try` locate the visible split `grid` / `table` / `treegrid` in the active report view and read it. `finally` calls the existing `_back_to_report` only after that read returns or raises. Do not call `_read_menu_rows` on this branch. Do not add a second menu implementation.

`gap_reasons_breakdown` has no `time_range_filter`, so it stays on the `else` branch. The loop already clicks tabs in YAML order, so the gap read already sits before the institutions click. The wrong value is the grid chosen during that iteration. A visible institutions matrix (`סה"כ` `12`, or a grid with no column headers) and the lower cards (`כל הרשויות`, `שינוי מגמה חיובי`) are in the same frame. An empty detail list then calls `_read_menu_rows(self._menu_host())` (the first visible grid) or `_read_labeled_bars`, which writes `0` for a Hebrew label that has no painted number. That is the `פער_מופיע` `0` against golden `1`.

The gap edit rejects a candidate that does not show both `פער` and `פער_מופיע` on the same grid. Zero-column grids, the institutions header set, and summary cards fail that test. They are not read. `_read_labeled_bars` does not run for this tab to invent `0`. A mismatch raises with the selected grid's column headers and the cell values on the row whose identity is `סיום לימודים`. `institutions_analysis` keeps the same branch with its own schema, so the institutions grid is legal only after `נתוני פתיחת מוס"ח` is the active tab. `_read_section` and `_read_table_rows` stay frame-wide and are not part of this rejection.

Comments added in the page stay English. `מטה יהודה`, `5434`, `5,434`, `סיום לימודים`, `1`, and `12` stay in the golden file. The page does not copy those digits into the returned measure. `yaml_screen._plain` already strips commas, so a painted `5,434` matches golden `5434`.

## Technical Context

**Language/Version**: Python 3.11+. The page is the existing Playwright page object. Golden files are PyYAML and are not edited.

**Primary Dependencies**: Playwright locators already used by `_click_named`, `_report_frame`, `_report_content_frame`, `_export_search_roots`, `_visuals_under_tab`, `_grid_matches_distinctive`, `_read_header_rows`, `_open_tab_chart`, `_open_show_as_table`, `_export_back_visible`, and `_back_to_report`. `expect` is already used inside `self.timeout`. No new package. No SQL client. `ReportShell._report_frame` is called, not replaced.

**Storage**: `data/reshuyot/db_sanity.yaml`. Screen 7 block `dashboard.screen_7_educational_institutions.bottom_tabs_section`. `alerts.tab_name` stays `התרעות`. `time_range_filter` stays `מתחילת המלחמה`. `secondary_time_range` stays `שבוע אחרון`. The first row stays `רשות: "מטה יהודה"`, `מתחילת_המלחמה: 5434`. `gap_reasons_breakdown` stays `פער: "סיום לימודים"`, `פער_מופיע: 1`. `institutions_analysis` stays `סיום לימודים` / `גליל עליון` / `סהכ` `12`. The file is not rewritten.

**Testing**:

- Gate: `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`
- Marker `sanity`. Verbosity `-v` is already in `pytest.ini` `addopts`.
- Pass means `alerts`, `gap_reasons_breakdown`, and `institutions_analysis` all match. `מטה יהודה` is under `מתחילת_המלחמה`. `סיום לימודים` has `פער_מופיע` `1` on the gap tab and `סהכ` `12` with `גליל עליון` on institutions.
- `התרעות.table_data: header was not visible` remains a failure. The message then names column headers seen in the open Show-as-a-table view, not `visuals=` from `_visuals_under_tab`.
- A gap mismatch names the selected grid's column headers and the `סיום לימודים` row.
- After Screen 7 is green, run `test_screen1_sanity.py` through `test_screen6_sanity.py` with `-m sanity -v`. Those tests share `_open_show_as_table`, `_read_menu_rows`, and `_back_to_report`, which this pass does not rewrite. They also share `_read_section` for any screen that uses it. Compliance and the daily trend on Screen 7 stay on `_read_section`.
- Fleet smoke is not a gate. `navigate` is unchanged. Layer 0, Layer 2, and the fleet page are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `authorities_status_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML `data/reshuyot/`. Sanity tests `tests/sanity/authorities_status_dashboard/`.

**Performance Goals**: The tab click, the time-range click, the menu, the split-grid wait, and the gap-grid wait stay inside `self.timeout`. They do not wait past it. No `sleep`, no `wait_for_timeout`, no `networkidle`.

**Constraints**:

- Edit `pages/authorities_status/page.py`. A new private helper on that page is allowed when it only locates the open split grid or describes a rejected gap grid. It does not move into `core/`.
- `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` changes only if the page edit cannot make the current assertions pass. The golden file, `yaml_screen.py`, and `core/` stay.
- Leave `_open_show_as_table`, `_click_show_table_in_any_frame`, `_read_menu_rows`, `_back_to_report`, `_menu_host`, `_open_tab_chart`, `_read_open_export_rows`, `_read_section`, and `_read_table_rows` unchanged. Screens 1–6 and the compliance / daily-trend grids call them.
- Do not call `_read_menu_rows` from the alerts branch. Its `finally` returns to the report before the split grid is read, and its row reader does not search `_export_search_roots`.
- Do not hardcode `מטה יהודה`, `5434`, `5,434`, `גליל עליון`, `סיום לימודים` as the returned measure, or `1`, or `12`. `סיום לימודים` may appear only in the gap mismatch diagnostic, as the identity of the row being logged.
- The tab title comes from `spec["tab_name"]`. The alerts measure comes from the schema through `_distinctive_headers`, `_header_folds`, and `_filter_role_name`. The gap pair is `פער` and `פער_מופיע` from that same schema.
- Select `מתחילת המלחמה` with the existing `_click_named` call. Do not click `שבוע אחרון` to open the table.
- Open the menu only when no grid under the alerts tab exposes the distinctive header.
- Pass `_open_tab_chart()` into `_open_show_as_table`. Do not pass `_menu_host()`.
- Return with the existing `_back_to_report` from `finally` on the alerts branch. Do not add a second back-button implementation.
- On `header was not visible`, include the column headers of the grids visible in the active report view while Show as a table is open. Collect that inventory before `finally` returns to the report. `_describe_tab_visuals` / `_visuals_under_tab` is not that inventory.
- On a gap mismatch, include the selected grid's column headers and the `סיום לימודים` row values. Do not replace the measure with `1`.
- Comments inside the page stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT | Alerts: resolve the split grid in the active report view while Show as a table is open, then `_back_to_report` in `finally`. Gap: accept only a grid that shows `פער` and `פער_מופיע`; reject the institutions grid and summary cards; log a mismatch. |
| `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` | ONLY IF NEEDED | Already compares `alerts`, `gap_reasons_breakdown`, and `institutions_analysis`. Edit only when those assertions cannot pass from the page change. |
| `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` … `test_screen6_sanity.py` | NONE | Regression after Screen 7 is green. |
| `tests/sanity/authorities_status_dashboard/yaml_screen.py` | NONE | Still calls `read_screen_7_metrics`. Comma stripping already matches `5,434` to `5434`. |
| `data/reshuyot/db_sanity.yaml` | NONE | `מטה יהודה` / `5434` and `פער_מופיע: 1` stay. |
| `core/` | NONE | The split grid and the gap grid are this report's. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `AuthoritiesStatusPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. The tab click, the chart menu, and the split-grid read stay on the domain page. No second portal shell.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. `התרעות`, `מתחילת המלחמה`, `פער`, and `פער_מופיע` stay on the authorities page. The diagnostics read texts from the live grid. They do not copy golden authorities into `core/`. `core/` does not load the golden file.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `read_screen_7_metrics` keeps its contract. `navigate` is unchanged, so the fleet smoke suite is not the gate. The authorities gate is Screen 7, then screens 1–6, because those tests share the menu helpers this pass must leave intact. A test edit is allowed only when the current assertions cannot observe a correct page read.
- **Page object discipline (IV)**: PASS. The test still calls the page. The chart, the split grid, the gap rejection, and the diagnostics stay on the page. The test does not gain a page walk.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/reshuyot/db_sanity.yaml`. No business SQL is added. `מתחילת_המלחמה` and `פער_מופיע` are read from the visual.
- **Observability (VI)**: PASS. Screenshot and trace hooks on the shared session stay. A missing menu still raises from `_open_show_as_table` and names the menu items. A missing alerts header still raises with the tab name, and the message adds the headers seen in the open view. A gap mismatch names the selected headers and the `סיום לימודים` row. Neither path invents a passing row.
- **Extract shared behavior only (VII)**: PASS. The alerts call site and the gap rejection stay on this page. The menu and the return already exist as `_open_show_as_table` and `_back_to_report`. They are reused, not copied into `core/components/` and not duplicated as a second clicker. The split-grid search is report-specific (this tab's open view) and stays on the domain page.

**Post-design re-check**: PASS. The design edits `_read_tab_section` only, plus a private locator/diagnostic on the same page if the branch would otherwise call `_visuals_under_tab` or `_read_menu_rows` for the open split view. A grid under the alerts tab that exposes `מתחילת_המלחמה` is read in place. Otherwise `_open_show_as_table(_open_tab_chart(), tab_name)` opens `הצג כטבלה`, the split grid is read from the active report view, and `_back_to_report` runs from that branch's `finally`. The gap iteration requires both gap headers on one grid and does not synthesize `0`. `_read_section`, `_read_table_rows`, `_read_menu_rows`, and the menu helpers stay. The golden file and `core/` stay. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/070-screen7-gap-tab-scope/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── screen7-alerts-show-as-table.md
│   └── screen7-gap-tab-grid.md
└── tasks.md              # /speckit-tasks — regenerate; not updated here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT: use_header_visual in _read_tab_section.
  #       After התרעות and מתחילת המלחמה, a grid under that tab
  #       that exposes the distinctive header is read with
  #       _read_header_rows.
  #       Otherwise _open_show_as_table(_open_tab_chart(), tab_name).
  #       While < חזרה לדוח is visible, the split grid is resolved
  #       in the active report view (_export_search_roots), not by
  #       _visuals_under_tab.
  #       _back_to_report runs in finally after the read.
  # EDIT: else branch for the gap tab.
  #       Require פער and פער_מופיע on the chosen grid.
  #       Reject a zero-column grid, the institutions matrix,
  #       and summary cards.
  #       A mismatch logs column headers and the סיום לימודים row.
  #       _read_section, _read_table_rows, and the menu helpers stay.
tests/sanity/authorities_status_dashboard/test_screen7_sanity.py
  # ONLY IF NEEDED
tests/sanity/authorities_status_dashboard/yaml_screen.py
  # NONE
data/reshuyot/db_sanity.yaml
  # NONE — מטה יהודה / 5434 and פער_מופיע 1 stay
core/                               # NOT touched
```

**Structure Decision**: Two call-site changes inside `_read_tab_section` on the authorities page the Screen 7 test already calls. The alerts time-range branch reads the open split grid. The no-time-range branch rejects a grid that is not the active tab's header set. The Show as a table helpers shared with screens 1–6 stay. No new module.

## Complexity Tracking

No constitution violations require justification.

`_back_to_report` is called from the alerts branch as well as from `_read_menu_rows`. That is a second call site of the existing helper. `_read_menu_rows` closes the view before this branch can read the split grid, and screens 1–6 depend on that helper's current order. A copied back-button click would be a second implementation, which this pass forbids.

The gap rejection stays in the `else` branch of `_read_tab_section`. Putting it inside `_grid_for_headers` would change compliance and the daily trend, which match on one distinctive header today.

The diagnostics stay on the authorities page because they describe this report's open view and this report's gap grid. Moving them into `core/components/` would put a report tab in Layer 2.

## Phase 0 / Phase 1 outputs

| Artifact | Role |
|----------|------|
| [research.md](./research.md) | Why `visuals=` is empty, why `_read_menu_rows` returns too early, and why the gap `0` is another grid or the labeled-bar fallback. |
| [data-model.md](./data-model.md) | Split export grid, gap grid, rejected grids, and the frozen compliance and daily-trend readers. |
| [contracts/screen7-alerts-show-as-table.md](./contracts/screen7-alerts-show-as-table.md) | When the menu opens, which frame is searched, and when `חזרה לדוח` runs. |
| [contracts/screen7-gap-tab-grid.md](./contracts/screen7-gap-tab-grid.md) | Which grid is the gap matrix, which grids are rejected, and what a mismatch logs. |
| [quickstart.md](./quickstart.md) | Screen 7 pytest command, then screens 1–6. |

# Implementation Plan: Screen 5 Targets Page and Screen 7 Alerts Table

**Branch**: `main` (git checkout stays; spec directory `069-screen5-nav-screen7-alerts`) | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/069-screen5-nav-screen7-alerts/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` stays on `specs/069-screen5-nav-screen7-alerts`.
The git checkout stays `main`. Spec 068 is not edited.

The 2026-12-10 plan kept Screen 5 on the targets page and tried to
read Screen 7 alerts by matching `מתחילת המלחמה` as a grid header.
That header walk now raises `התרעות.table_data: header was not visible`.
Under tab `התרעות` and `time_range_filter: מתחילת המלחמה` the visual
is a bar chart. This revision reads that chart with the existing
Show as a table helpers and returns to the report. Screen 5 is unchanged.

## Summary

Screen 5 still fails when `בחירת משימות מתוך יעדים` is searched while
the header caption is the export page `הזנות יקל״ר מלאות לייצוא`.
The guard runs once, at the start of applying
`בחירת_משימות_מתוך_יעדים`, before the first `search.fill`. When the
header caption quote-folds to `_block_title`, click the visible
button `לצפייה ביעדים`, wait until the caption is no longer the
export title and the task slicer host is visible, and re-apply the
date range when the header pair was cleared. The existing checkbox
search then runs only after a row for the current golden label is
visible in that host. A wait that is still on the export page raises
and names that page. Other screens do not have this slicer.

Screen 7's alerts child is `bottom_tabs_section.alerts`.
`_read_tab_section` already clicks `התרעות` and `מתחילת המלחמה`.
The branch `use_header_visual` then calls `_visual_for_headers`. The
chart does not expose `מתחילת המלחמה` as a column header, so the
branch raises `התרעות.table_data: header was not visible` and never
opens the table. The first visible grid is the compliance or
daily-trend row `גליל עליון`. That grid is not the alerts chart.

When `_visual_for_headers` already returns a grid whose headers
include the distinctive schema key `מתחילת_המלחמה`, read it with
`_read_header_rows` and do not open the menu. When it does not, pass
the alerts chart — a plot visual in the tab that was just clicked,
not `_menu_host()` — to the existing `_read_menu_rows`. That helper
calls `_open_show_as_table` (right-click, keyboard menu, and the
visual options button, then `הצג כטבלה` / `Show as a table`), waits
for the export grid inside `self.timeout`, reads with
`_read_open_export_rows`, and always calls `_back_to_report` from
`finally`. Do not copy that menu or the `חזרה לדוח` click.
`_align_record` maps the export headers onto `רשות` and
`מתחילת_המלחמה`. `מטה יהודה` and `5434` stay in the golden file.

Compliance, the daily trend, the donut, the summary, and the other
bottom tabs stay on their current readers. The non-header branch of
`_read_tab_section` stays, so a tab without `time_range_filter` is
not switched onto this chart path.

## Technical Context

**Language/Version**: Python 3.11+. The page is the existing Playwright page object. Golden files are PyYAML and are not edited.

**Primary Dependencies**: Playwright locators and `expect` already used by `wait_for_block_idle`, `_select_titled_checkbox`, `_open_show_as_table`, and `_back_to_report`. No new package. No SQL client. `ReportShell._report_frame` is called, not replaced.

**Storage**: `data/reshuyot/db_sanity.yaml`. Screen 5 block `dashboard.screen_5_tasks_and_targets`: `title` stays `הזנות יקל"ר מלאות לייצוא`, the task list stays, and `אספקת_מים_ומזון_למשק_חי` stays `100`. Screen 7 block `dashboard.screen_7_educational_institutions`: `time_range_filter` stays `מתחילת המלחמה`, and the first alerts row stays `מטה יהודה` / `5434`. Neither file is rewritten.

**Testing**:

- Gate, in this order:
  - `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`
- Marker `sanity`. Verbosity `-v` is already in `pytest.ini` `addopts`.
- Screen 5 passes only when the targets page is active before the task search, `אספקת מים ומזון למשק חי` is selected, and `table_data` plus `show_as_table_summary` still match.
- Screen 7 passes only when alerts `table_data` includes `מטה יהודה` under `מתחילת_המלחמה`, the report view is restored, and the compliance table and the daily trend still match.
- Regression, after Screen 7 is green: the surrounding authorities sanity tests that share `_open_show_as_table`, `_read_menu_rows`, and `_back_to_report` (`test_screen3_sanity.py`, `test_screen6_sanity.py`, and Screen 5's `show_as_table_summary`). They confirm the shared helpers were not rewritten.
- On a red Screen 5 run, read the assertion and `screenshot.png` before changing the slicer. The header caption at the failure is the page that was searched.
- On a red Screen 7 run, the assertion path `bottom_tabs_section.alerts.table_data` is the alerts read. `header was not visible` means the chart was not switched, or the export grid did not expose `מתחילת המלחמה`. The screenshot after the full compare is the last tab.
- Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `authorities_status_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML `data/reshuyot/`. Sanity tests `tests/sanity/authorities_status_dashboard/`.

**Performance Goals**: The targets-page wait, the context menu, and the export-grid wait stay inside `self.timeout`. They do not wait past it. No `sleep`, no `wait_for_timeout`, no `networkidle`.

**Constraints**:

- Edit only `pages/authorities_status/page.py`.
- Do not edit `test_screen5_sanity.py`, `test_screen7_sanity.py`, `yaml_screen.py`, the golden YAML, or `core/`.
- Do not hardcode `אספקת מים ומזון למשק חי`, `מטה יהודה`, `גליל עליון`, `5434`, `100`, or `חלקית`.
- The export caption compared by the guard is the opened block title (`_block_title`), quote-folded. Do not add a second copy of that sentence as the only signal.
- The targets control is the visible button `לצפייה ביעדים` on that export page. Click it only when the header caption is still the export title.
- Do not search `בחירת משימות מתוך יעדים` while that caption is the export title.
- Reuse `_open_show_as_table`, `_read_menu_rows`, and `_back_to_report`. Do not add a second context-menu or `חזרה לדוח` implementation.
- Call those helpers on the alerts chart. Do not call `_menu_host()` for this tab. That host is the first visible grid.
- If `_visual_for_headers` already matches `מתחילת_המלחמה`, read that grid and skip Show as a table.
- A grid that shares only an identity header (`רשות` included) is not the alerts grid.
- `מתחילת המלחמה` is matched from the schema key via `_filter_role_name` and `_header_folds` after the export grid is open.
- `_read_section` for compliance and the daily trend stays on its current headers. Do not special-case screen number 7 outside the alerts `time_range_filter` branch.
- Comments inside the page stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT | Before the task slicer is searched, the targets page is active. When the alerts chart has no `מתחילת המלחמה` grid, open Show as a table on that chart, read the rows, and return to the report. |
| `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py` | NONE | Already opens Screen 5 and compares the golden block. |
| `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` | NONE | Already compares alerts, compliance, and the daily trend. |
| `tests/sanity/authorities_status_dashboard/yaml_screen.py` | NONE | Still calls `open_screen_5` and `read_screen_7_metrics`. |
| `data/reshuyot/db_sanity.yaml` | NONE | The export title, the task list, and the alerts rows stay. |
| `core/` | NONE | The page caption and the alerts chart are this report's. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `AuthoritiesStatusPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. The guard clicks a report button. Show as a table stays on the domain page. Neither adds a second portal shell.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. `לצפייה ביעדים`, `בחירת משימות מתוך יעדים`, `התרעות`, and `מתחילת המלחמה` stay on the authorities page. `core/` does not load the golden file.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `open_screen_5`, `apply_block_filters`, and `read_screen_7_metrics` keep their contracts. The test bodies stay. Fleet smoke is not the gate because Layer 0, Layer 2, and the fleet page are not edited. The authorities gate is Screen 5 and Screen 7. Surrounding screen tests are the regression check for the shared menu helpers.
- **Page object discipline (IV)**: PASS. The tests still call the page. The targets button, the header caption, and the alerts chart stay on the page. The tests do not gain a page walk.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/reshuyot/db_sanity.yaml`. No business SQL is added. The task option and the alerts rows are read from the visual.
- **Observability (VI)**: PASS. Screenshot and trace hooks on the shared session stay. A guard that cannot leave the export page raises and names that page. A missing alerts header, or a menu that does not show `הצג כטבלה`, raises and names the tab. Neither path invents a passing row.
- **Extract shared behavior only (VII)**: PASS. The targets-page guard and the alerts chart choice stay on this page. The menu and the return already exist as `_open_show_as_table`, `_read_menu_rows`, and `_back_to_report`. They are reused, not copied into `core/components/` and not duplicated on the page. `_select_titled_checkbox` stays the click path; the guard only decides when it may run.

**Post-design re-check**: PASS. The design edits `pages/authorities_status/page.py` only. The task search waits until the header caption is not the export title. Dates are re-applied only when the range was cleared. The alerts read uses `_visual_for_headers` when `מתחילת המלחמה` is already a grid header. Otherwise it calls `_read_menu_rows` on the alerts chart. That helper's `finally` calls `_back_to_report`. `_menu_host()` is not the host. Compliance and the daily trend stay on `_read_section`. The tests, the golden file, and `core/` stay. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/069-screen5-nav-screen7-alerts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── screen5-targets-page.md
│   └── screen7-alerts-table.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT: before בחירת משימות מתוך יעדים is searched, the header caption
  #       is the targets page. The export caption clicks לצפייה ביעדים
  #       and waits. The task search runs in that slicer host.
  # EDIT: in the alerts time-range branch, a missing מתחילת המלחמה
  #       grid calls _read_menu_rows on the alerts chart. That helper
  #       opens הצג כטבלה and returns with חזרה לדוח. _menu_host()
  #       is not the chart.
tests/sanity/authorities_status_dashboard/test_screen5_sanity.py
  # NONE
tests/sanity/authorities_status_dashboard/test_screen7_sanity.py
  # NONE
tests/sanity/authorities_status_dashboard/yaml_screen.py
  # NONE
data/reshuyot/db_sanity.yaml
  # NONE — export title, task list, and alerts rows stay
core/                               # NOT touched
```

**Structure Decision**: Two reader fixes inside the authorities page
the tests already call. Screen 7 reuses the Show as a table helpers
other charts already call. No new module.

## Complexity Tracking

No constitution violations require justification.

The targets button stays on the authorities page because
`לצפייה ביעדים` is this report's control, and the golden title is the
export caption rather than the targets page. Moving that button into
`core/components/` would put a report label in Layer 2.

The alerts chart choice stays on the authorities page because
`התרעות` and `מתחילת המלחמה` are this report's tab and filter. The
context menu and the return stay the existing helpers. A second copy
of that menu would fork the path Screen 2, Screen 3, and Screen 5
already use.

## Phase 0 / Phase 1 outputs

| Artifact | Role |
|----------|------|
| [research.md](./research.md) | Why the export caption counts as ready, and why the alerts bar chart is read with the existing Show as a table helpers. |
| [data-model.md](./data-model.md) | Export page, targets page, task slicer, alerts chart, alerts grid, one-row stand-in. |
| [contracts/screen5-targets-page.md](./contracts/screen5-targets-page.md) | Guard before the task search. |
| [contracts/screen7-alerts-table.md](./contracts/screen7-alerts-table.md) | When the chart is switched, which helper reads it, and how the report view is restored. |
| [quickstart.md](./quickstart.md) | The two pytest gates, the surrounding regression, and the files that stay. |

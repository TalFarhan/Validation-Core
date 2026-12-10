# Implementation Plan: Marsal Dashboard YAML Sanity

**Branch**: `054-authorities-screen2-sanity` (git checkout stays; spec directory `062-marsal-dashboard-sanity`) | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/062-marsal-dashboard-sanity/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/061-authorities-screens47-sanity`.
That slice is Screens 4–7 of הערכת מצב רשויות and already has a plan.
This command's input is the Marsal dashboard (`dashboard` in
`data/marsel/db_sanity.yaml`), so planning created
`specs/062-marsal-dashboard-sanity/` and repointed `feature.json` here.
Spec 061 is not edited. Planning does not switch the git checkout.

## Summary

Add one YAML sanity test for the Marsal report. The golden source is
`data/marsel/db_sanity.yaml` under `dashboard`. The page already exists:
`pages/marsal/page.py` (`MarsalPage`) subclasses `ReportShell`, searches the
catalog for `מרס"ל`, and supplies the ready locator. The smoke test in
`tests/ui/marsal_dashboard/` calls `verify_freshness()` and stays untouched.

`yaml.safe_load` of the golden file fails today. `charts_panel` is a
sequence, and `bottom_action` is indented inside that sequence
(`ParserError` at line 239). The only golden edit moves `bottom_action`
up so it is a sibling of `charts_panel`. Its `id`, `label`, `type`, and
every other value stay. After that, the file is not edited. An empty UI
read, `NaN`, `Error`, or a different real number fails the test.

`MarsalPage` gains three methods. They take the loaded block as an
argument and do not open the YAML file:

- `apply_dashboard_filters(block)` — date range by `label`, `start_date`
  then `end_date`, then each `filters` item in order
- `wait_for_dashboard_idle()` — hide any visible spinner
- `read_dashboard(block)` — one dict in the shape of `dashboard`

The new suite is `tests/sanity/marsal_dashboard/`. The fixture is
`bind_dashboard(MarsalPage)`. The test calls `navigate`, apply, wait,
`read_dashboard`, and the local comparer, each inside `validation_step`.
The comparer lives next to the test and is not added under
`tests/helpers/`. No SQL client is added.

Dispatch follows the node shape. Locator keys are `title`, `label` (when
it names a control or visual), `id`, `chart_type`, `type`, `direction`,
`theme`, and `table_columns`. Measure keys are `value`, `total`, and
`percentage`. `KPI`, `Chart`, `Slicer`, and `VisualTable` receive the
strings from the block. `core/portal` is not edited. `core/components` is
not edited unless this report's show-as-a-table menu label is outside the
tuple `VisualTable` already accepts (`הצג כטבלה`, `Show as a table`).
No treemap or line reader is added.

The coverage catalog gains one Marsal section with the columns
`מפתח ב-YAML` | `שיטה בדף` | `טסט`. Existing rows stay.

## Technical Context

**Language/Version**: Python 3.11+. Golden file is PyYAML. The page is the existing Playwright page object.

**Primary Dependencies**: `pytest`, `PyYAML`, Playwright through `bind_dashboard(MarsalPage)`. Layer 2 `Slicer` for each filter (`role_name` is the YAML `label`, `id` is the YAML `id`). Layer 2 `KPI.number` for a `metric_card` that has `value` (the title argument is the YAML `title`). Layer 2 `Chart.read` for a visual that has `data` and no `table_columns`. Layer 2 `VisualTable.read_rows` for a visual that has `data` and `table_columns`, and as the fallback when `Chart.read` does not return the block's rows. No new package. No SQL client.

**Storage**: `data/marsel/db_sanity.yaml`, key `dashboard`. The page does not load the file. The helper does. Directory spelling stays `data/marsel` (the page directory stays `pages/marsal`).

**Testing**:

- Gate: `pytest tests/sanity/marsal_dashboard/ -m sanity -v`
- Marker `sanity`. Verbosity `-v` is already in `pytest.ini` `addopts` and is repeated on the command.
- `tests/ui/marsal_dashboard/test_dashboard_smoke.py` is not part of this gate and is not edited.
- Fleet smoke is not a gate unless `core/components/visual_table.py` changes. The planned path does not change it.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing sanity fixture.

**Project Type**: Internal validation framework. Domain page `pages/marsal/page.py`. Golden YAML `data/marsel/`. Sanity tests `tests/sanity/marsal_dashboard/`.

**Performance Goals**: N/A. One catalog open, one date range (two fields), six filter selections, one read of the blocks the file contains. A spinner wait after navigation and after each selection. No new fixed delays.

**Constraints**:

- Move `bottom_action` to a sibling of `charts_panel`. Do not change its `id`, `label`, `type`, or any other value. Do not edit the file again.
- Do not copy golden numbers, `X`, `null`, or Hebrew strings from the file into `page.py` or the tests. Pass the loaded block in.
- Apply `right_sidebar.date_range` by `label` (`start_date`, then `end_date`), then `filters` in YAML order. Skip `null`. A string is one `Slicer.select`. Do not add a skip keyword. Do not click the reset button. A later selection does not clear an earlier one.
- `title` and `label` locate. They are not compared as data. `brand.name` and `brand.subtitle` are compared as visible text.
- A `metric_card` with `value` uses `KPI` and compares `value`. `theme` is not compared.
- `items`, `breakdown`, and `metrics` match each golden row by every key other than `value`, `total`, or `percentage`. Only the measure keys are compared. Extra UI rows pass. A missing golden row fails.
- `data` plus `table_columns` uses `VisualTable.read_rows` on the visual located by `title`. Do not reimplement the menu.
- `data` without `table_columns` tries `Chart.read` by `title`. If the categories do not cover the golden row identities, call `VisualTable.read_rows`. Do not add a treemap or line reader under `core/`.
- `chart_type` with no `value`, `items`, or `data` is a presence check: `title` visible and the visual non-empty. Do not invent points, sub-districts, or municipalities.
- `has_info_icon: true` requires a visible info control inside the card. No glyph constant.
- `reset_filters_button`, each `navigation_buttons` item, and `bottom_action` require a visible control whose accessible name matches `label`. Do not click them.
- After navigation and after every date or filter selection, wait until no visible spinner remains. No `sleep`, no `wait_for_timeout`, no `networkidle`.
- Integers and floats match with thousand separators, spaces, or `%`. `percentage` is numeric. `X` means non-empty and neither `NaN` nor `Error`. `null` is not compared and not written back. Booleans compare as booleans. `"` and `״` are equal.
- A measure mismatch is `<yaml path>: ui=... golden=...`. A missing anchor is `<yaml path>: העוגן לא נמצא ולכן הבלוק לא נבדק`.
- Do not edit `core/portal`, other dashboards, their golden files, or `core/` beyond the conditional menu-label tuple. Do not switch branches.
- Keep `DASHBOARD_SEARCH_TERM` and `_report_ready_locator` as they are.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `data/marsel/db_sanity.yaml` | EDIT once | Unindent `bottom_action` so it is a sibling of `charts_panel`. Values unchanged. |
| `pages/marsal/page.py` | EDIT | `apply_dashboard_filters`, `wait_for_dashboard_idle`, `read_dashboard`. Compose `Slicer`, `KPI`, `Chart`, `VisualTable`. |
| `tests/sanity/marsal_dashboard/conftest.py` | NEW | `dashboard = bind_dashboard(MarsalPage)`. |
| `tests/sanity/marsal_dashboard/yaml_screen.py` | NEW | Load `dashboard`, compare, `X` / `null` / quote rules. |
| `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` | NEW | One thin sanity test. |
| `tests/sanity/marsal_dashboard/__init__.py` | NEW | Package marker, same as the other sanity suites. |
| `docs/COVERAGE_CATALOG.md` | EDIT | One new section, same three columns. Existing rows stay. |
| `tests/ui/marsal_dashboard/` | NONE | Freshness smoke stays. |
| `core/portal/` | NONE | |
| `core/components/` | NONE unless the menu label is missing | Only `_SHOW_TABLE` may gain the label the menu actually shows. |
| `tests/helpers/` | NONE | No new engine and no SQL client. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `MarsalPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. The test calls the existing `navigate`. The ready locator stays the search term inside the iframe. New behavior is date, filter, and visual reading on the domain page.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. Titles, filter labels, KPI titles, and button labels stay in `data/marsel/db_sanity.yaml` and are passed into the page. `core/` does not load that file and does not gain Marsal strings. Root `conftest.py` does not import `MarsalPage`. `KPI`, `Chart`, `Slicer`, and `VisualTable` receive opaque strings. The info control is found by role inside the card, not by a glyph and not by a Hebrew literal.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `navigate` and `verify_freshness` keep their contracts. The smoke module is not edited. New methods are additive. Fleet smoke is required only if `visual_table.py` changes, because that is a Layer 2 edit. The planned path does not change Layer 2. Adding a third generic menu label, if the live menu forces it, does not remove the two labels already there; the fleet gate still runs before that edit is called done.
- **Page object discipline (IV)**: PASS. The test calls `navigate`, `apply_dashboard_filters`, `wait_for_dashboard_idle`, and `read_dashboard`. Locators stay on `MarsalPage`. The helper compares and does not locate.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is the same YAML sanity contract as credit, hasbara, hosen, and authorities: UI versus a golden file under `data/<report>/`. No business SQL is added to Layer 0 or to a new client. A warehouse client for Marsal is out of scope.
- **Observability (VI)**: PASS. The test is a normal pytest sanity test. `validation_step` wraps open, apply, read, and compare. CSV, screenshot, and trace hooks on the shared session stay. Failure text is `<yaml path>: ui=... golden=...` or the Hebrew anchor sentence. `--reportportal` stays opt-in. The docstring keeps Objective / Preconditions / Test Steps / Expected Result.
- **Extract shared behavior only (VII)**: PASS. The reader stays on `MarsalPage` because the sidebar, the map, and the button row are this report. `tests/helpers/` does not gain a Marsal module. `VisualTable` is reused rather than copying the show-as-a-table menu. A treemap or line reader is not added to `core/`.

**Post-design re-check**: PASS. The design adds three methods on `MarsalPage`, one suite package, one structural YAML move, and one catalog section. It does not edit `core/portal`, the smoke test, spec 061, or any other dashboard. The only Layer 2 edit still allowed is appending a menu label to `_SHOW_TABLE` when the two existing strings are not on this report's menu. That edit is not part of the default path. Golden numbers stay in the YAML. A failed read does not write them back.

## Project Structure

### Documentation (this feature)

```text
specs/062-marsal-dashboard-sanity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── marsal-dashboard-sanity.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
data/marsel/db_sanity.yaml
  # EDIT once: bottom_action becomes a sibling of charts_panel
pages/marsal/page.py
  # EDIT: apply_dashboard_filters, wait_for_dashboard_idle, read_dashboard
tests/sanity/marsal_dashboard/conftest.py
  # NEW: bind_dashboard(MarsalPage)
tests/sanity/marsal_dashboard/yaml_screen.py
  # NEW: load dashboard, assert_dashboard_matches
tests/sanity/marsal_dashboard/test_dashboard_sanity.py
  # NEW: test_marsal_dashboard_matches_golden
docs/COVERAGE_CATALOG.md
  # EDIT: new section, existing rows unchanged
tests/ui/marsal_dashboard/          # NOT touched
core/                               # NOT touched unless _SHOW_TABLE is missing the live label
```

**Structure Decision**: One suite-local helper and one thin test, matching
`tests/sanity/authorities_status_dashboard/yaml_screen.py` without importing
it. The schema walk stays on `MarsalPage`. Spelling stays `data/marsel` and
`pages/marsal`.

## Complexity Tracking

No constitution violations require justification.

The reader is one domain method because the user required a single dict in
the shape of `dashboard`. It does not move report labels into `core/` or
`tests/helpers/`. Show as a table stays inside `VisualTable`. A third menu
label is a generic chrome string, and only if the live menu does not already
show one of the two labels in `_SHOW_TABLE`.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — why this slice is 062, the YAML parse error, and the dispatch and comparison decisions.
- [data-model.md](./data-model.md) — the `dashboard` shape and the dict `read_dashboard` returns.
- [contracts/marsal-dashboard-sanity.md](./contracts/marsal-dashboard-sanity.md) — page methods, the walk, anchors, and the golden-edit rule.
- [quickstart.md](./quickstart.md) — files to touch and the pytest command.

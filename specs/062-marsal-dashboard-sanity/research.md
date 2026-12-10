# Phase 0 Research: Marsal Dashboard YAML Sanity

No item is left as NEEDS CLARIFICATION.

## Decision: New spec directory `062-marsal-dashboard-sanity`

- **Decision**: Plan this request in `specs/062-marsal-dashboard-sanity`. Repoint `.specify/feature.json`. Leave the git checkout on `054-authorities-screen2-sanity`.
- **Rationale**: Setup resolved the pinned feature to `specs/061-authorities-screens47-sanity`. That spec is authorities Screens 4–7. Its plan, research, contracts, and tasks already exist. This command asks for the Marsal dashboard against `data/marsel/db_sanity.yaml`. Overwriting 061 would erase a different slice. The user also said not to switch branches. The same repoint, without a checkout, was used when 061 was planned on top of 060.
- **Alternatives considered**: Fill 061's existing plan (contradicts its spec and its four screen blocks). Create the spec by switching to a new git branch (the user forbade a branch switch).

## Decision: One structural edit to the golden file

- **Decision**: Move `bottom_action` from inside the `charts_panel` sequence to a sibling of `charts_panel` under `dashboard`. Keep `id: resource_consumption_over_time`, `label`, and `type: button`. Change nothing else. Do not edit the file again during implementation.
- **Rationale**: `yaml.safe_load` raises `ParserError` while parsing the block collection that starts at line 152: at line 239 it expected a sequence entry and found `bottom_action`. A sequence cannot contain a sibling mapping key. After the move, `dashboard.charts_panel` is a sequence of six visuals and `dashboard.bottom_action` is one button mapping. Empty UI text, `NaN`, `Error`, and a different real number are assertion failures. They are not a reason to replace a golden leaf.
- **Alternatives considered**: Quote or comment `bottom_action` (hides the button from the suite). Nest it as another sequence item with a dash (changes the shape the user described). Update golden numbers from the live screen (forbidden; the file is the source of truth).

## Decision: Suite package `tests/sanity/marsal_dashboard/`

- **Decision**: `conftest.py` exposes `dashboard = bind_dashboard(MarsalPage)`. `test_dashboard_sanity.py` holds `test_marsal_dashboard_matches_golden`. `yaml_screen.py` loads the file and compares. `__init__.py` matches the other sanity packages.
- **Rationale**: `tests/ui/marsal_dashboard/` is the freshness smoke test and must stay untouched. Authorities, hosen, credit, and hasbara keep YAML comparison next to the sanity tests, not under `tests/ui/` and not under `tests/helpers/`. Constitution VII limits `tests/helpers/` to the parity engine and the dashboard opener. `bind_dashboard` already calls `ReportShell.navigate` via `open_report`. The default fixture name `dashboard` does not collide with the smoke fixture because pytest loads each suite's own `conftest.py`.
- **Alternatives considered**: Add the assertion to `tests/ui/marsal_dashboard/test_dashboard_smoke.py` (mixes freshness with the golden walk and edits a file the user said to leave). Import `tests/sanity/authorities_status_dashboard/yaml_screen.py` (that helper is bound to four authorities block names and `data/reshuyot/`). Put a shared engine in `tests/helpers/` (rejected by the constitution and by the request).

## Decision: The test calls the existing open, then the page applies and reads

- **Decision**: The test body, inside `validation_step`, calls `dashboard.navigate()`, `apply_dashboard_filters(block)`, `wait_for_dashboard_idle()`, `read_dashboard(block)`, and `assert_dashboard_matches(actual, block)`. The helper loads `dashboard` and owns the comparison. The page does not load the YAML.
- **Rationale**: `MarsalPage` has no sub-screen opener. `navigate` is the existing open method. When the fixture has already opened the report, `navigate` returns on the ready locator (`reuse_open`) and does not search the catalog again. There is one screen, so a family of `open_screen_N` methods would invent navigation the block does not define. The authorities helper hides those calls because each screen has its own opener. Here the user asked the test to invoke open, apply, wait, one reader, and the assert. The docstring sections are Objective, Preconditions, Test Steps, and Expected Result. No locator, number, or Hebrew literal is written in the test.
- **Alternatives considered**: A second catalog search term (the page already uses `מרס"ל`). Clicking `dashboard.title` as a tab (this report is the catalog entry, not a page inside another report). Loading the YAML inside `MarsalPage` (the authorities page does not load its file; the helper does).

## Decision: Date, then filters, with a spinner wait and no skip keyword

- **Decision**: `apply_dashboard_filters` reads `right_sidebar.date_range` and `right_sidebar.filters` from the block. It locates the date control by `date_range.label`, writes `start_date`, waits, writes `end_date`, waits, then walks `filters` in list order. `null` skips that item. A string becomes one `Slicer.select`. Each definition is `SlicerDefinition(id=item["id"], role_name=item["label"], kind="dropdown")`. The settle hook calls `wait_for_dashboard_idle` and returns `False`. The reset control is never clicked.
- **Rationale**: The user required `label` as the control name and `selected_value` as the value, start before end, YAML order, and no reserved skip word. The current file's non-date values include the all-items label; that string is a selection, not a skip. `Slicer.select` clicks one option and does not click the clear-all button. Returning `False` from settle matches the authorities hook: `Slicer.select` still requires the option text to appear on the combobox, so a later slicer cannot silently clear an earlier one and still pass. `wait_for_dashboard_idle` uses the same spinner locator the authorities page already uses on the domain side (`[class*='spinner'], [aria-busy='true']`, visible, then `expect(...).to_be_hidden`). It is not moved into `core/`. No `sleep`, `wait_for_timeout`, or `networkidle` is added. The date control is not given a second Hebrew name: the only name is `date_range.label` from the block, and the two values go to the two inputs inside that control, first then second.
- **Alternatives considered**: Hardcode the start and end captions (those strings are not in the YAML). Skip the all-items label with a constant (the user forbade a skip keyword). Click reset before applying (clears the range the test just set, and the user forbade the click). Reuse authorities `_select_date` (that method lives on another page and knows that report's date roles).

## Decision: One shape-driven reader

- **Decision**: `read_dashboard(block)` walks the block. It does not compare. Dispatch, in order, on each mapping:
  1. Keys `reset_filters_button`, `navigation_buttons`, and `bottom_action`: a visible `button` (or link) whose accessible name matches `label`. Include the node only when that control is visible. Do not click.
  2. Key `brand`: visible text for `name` and `subtitle`. Return both strings.
  3. `chart_type == metric_card` and `value` is present: `KPI.number(title)`. On `ValueError`, return the raw `KPI.read_text` so an empty, `NaN`, or `Error` card stays a failed measure. Do not return `theme`.
  4. `items`, `breakdown`, or `metrics` present: also read `value`, `total`, and `percentage` on the parent when those keys exist, locating the parent by `title`. Each child row is located by every key other than `value`, `total`, or `percentage`.
  5. `data` and `table_columns`: `VisualTable.read_rows` on the container located by `title`. Reshape each row so the golden identity key receives the first column named by `table_columns`, and the golden measure key receives the other column.
  6. `data` and no `table_columns`: `Chart.read(title)`. Accept it only when every golden identity value is among the category labels (quote-folded, numeric identity allowed). Otherwise `VisualTable.read_rows` on that same title.
  7. `chart_type` and none of `value`, `items`, or `data`: `title` visible and the container non-empty. Return the node without a `data` list.
  8. `has_info_icon: true`: a visible button or image inside the card located by `title`, with an accessible name, that is not the title text. No glyph constant and no Hebrew literal. Return the boolean.
  9. Any other mapping or list: walk the children.
- **Rationale**: The block mixes KPI cards, icon rows, a map, a stacked bar with no data, bar charts with and without `table_columns`, a treemap, a line chart, and buttons. The user defined the dispatch from those shapes and forbade new treemap and line readers in `core/`. `Chart.read` already returns `ChartReading.categories` for bar and column visuals and returns `state="empty"` with no categories when it cannot see marks. That empty or incomplete reading is the signal to fall back. `VisualTable.read_rows` already opens the menu, reads header-to-cell strings, and returns to the report. `KPI.number` raises `ValueError` on an empty card (`_to_number`), so the raw text must be what the comparer sees; coercing empty to `0` would hide a failed read. `theme` is on the collaborations card and is a dispatch hint, not a measure.
- **Alternatives considered**: A reader per visual id (hardcodes the catalog and duplicates the walk). Adding `Chart` support for treemap and line (the user forbade new `core/` readers for this dashboard). Treating `chart_type: line` as presence-only (the node has `data`, so the rows are in scope). Inventing map points for `filled_map` (the node has no `data`).

## Decision: `VisualTable` menu labels stay unless the live menu uses a third string

- **Decision**: Call `VisualTable.read_rows`. Do not copy `_click_show_as_table` onto the page. `_SHOW_TABLE` is `("הצג כטבלה", "Show as a table")`. Extend that tuple only when this report's menu item is a different string. The added string is the menu's accessible name, not a Marsal title. If the tuple changes, `pytest tests/ui/fleet_dashboard/` must pass before the slice is done.
- **Rationale**: The user allowed exactly one `core/` exception, and only when the label is genuinely missing. Authorities Screens 4–7 avoided `VisualTable` because their menu also uses `הצג טבלה` (no כ) and their page already has `_open_show_as_table`. Marsal has no such helper. Reimplementing the menu on `MarsalPage` would fork Layer 2. The default plan does not guess a third label before the test runs.
- **Alternatives considered**: Prepend `הצג טבלה` now (a Layer 2 edit the screen may not need, and a fleet-smoke gate). Copy the authorities menu helper into `pages/marsal/page.py` (a second implementation of the same chrome).

## Decision: Comparison matches the authorities helper, with this block's skip set

- **Decision**: `yaml_screen.py` implements the walk locally. It does not import the authorities helper. Skip `title`, `label`, `id`, `chart_type`, `type`, `direction`, `theme`, and `table_columns` as data. Compare `value`, `total`, and `percentage` as numbers (thousand separators, spaces, `%` stripped). Compare booleans with `is`. A golden string `X` requires a non-empty value whose folded text is not `nan` or `error`. `null` returns without comparing. Other strings compare after folding ASCII quotes and Hebrew gershayim (`"` and `״`, including U+05F4) and after dropping bidi marks. A row's identity is every key on that golden row except `value`, `total`, and `percentage`, quote-folded, with numeric tokens compared as numbers so a week number matches its painted digits. Extra UI rows are ignored. A missing data key, a missing button node, or a missing golden row raises `AssertionError` whose text includes `העוגן לא נמצא ולכן הבלוק לא נבדק` and whose path starts with `dashboard`. A found node whose measure differs raises `<path>: ui=... golden=...`.
- **Rationale**: The user required the same rules as the existing YAML sanity tests, and quoted the Hebrew sentence already used in `tests/sanity/authorities_status_dashboard/yaml_screen.py`. That file's skip set is the authorities one (`title`, `screen_number`, `view_mode`, `type`, `tab_name`, `active_tab`). Marsal's locator keys are different, so the skip set is the one in this request. Copying the authorities module would also couple the suites and would look up `screen_4_protection_and_activation` rather than `dashboard`.
- **Alternatives considered**: One shared comparer in `tests/helpers/` (rejected). Assert `title` against the heading (the user said title locates and is not a data value). Require the literal `X` (the user said any non-empty value other than `NaN` or `Error`).

## Decision: Read filters and dates back into the dict

- **Decision**: After apply, `read_dashboard` includes `start_date`, `end_date`, and each `selected_value` from the control's displayed text. `label` is not compared. If the applied token is not contained in the control text, the returned value is the displayed text, and the comparer fails with `ui=` / `golden=`. The reader does not copy the golden token into the dict when it is absent on screen.
- **Rationale**: The user asked for a dict in the shape of the YAML block and for an assert against golden. `start_date`, `end_date`, and `selected_value` are values, not locator keys. Reading them back is also the check that a later selection did not clear an earlier one. `Slicer.select` confirms each dropdown once; the read-back confirms the whole set still shows those tokens at the end.
- **Alternatives considered**: Omit `date_range` and `filters` from the dict (a cleared slicer would pass as long as the KPI numbers happened to match). Echo the golden string without reading the control (a false pass).

## Decision: Coverage catalog section uses the existing three columns

- **Decision**: Add a Marsal section after the authorities section. Columns are `מפתח ב-YAML`, `שיטה בדף`, and `טסט`. Do not edit existing rows. Do not renumber the ReportPortal section.
- **Rationale**: Sections 9 through 12 use those three columns for golden-file sanity. The user asked for a new Marsal row in that layout and for every existing row to stay. Appending a section leaves section 13's heading and table untouched.
- **Alternatives considered**: A new column for chart type (breaks the "exact columns" rule). Inserting Marsal as section 13 and renumbering ReportPortal (rewrites an existing heading).

## Decision: No SQL client

- **Decision**: Do not add `db/clients/marsal.py` or any comparison engine under `tests/helpers/`.
- **Rationale**: The user named `data/marsel/db_sanity.yaml` as the source of truth and forbade a SQL client. The catalog sections for credit, hasbara, hosen, and authorities already record UI-versus-golden sanity without a warehouse client. Principle V still holds for this slice: Layer 0 gains no business SQL.
- **Alternatives considered**: A read-only Marsal client that the test does not call (unused surface, and the request forbids it). Comparing UI to SQL and to YAML (a second source the file is not).

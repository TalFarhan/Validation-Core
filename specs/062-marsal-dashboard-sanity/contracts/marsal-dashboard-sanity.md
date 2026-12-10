# Contract: Marsal Dashboard YAML Sanity

**Feature**: `062-marsal-dashboard-sanity` | **Date**: 2026-12-08

Authorities, hosen, hasbara, credit, alerts, fleet, and `core/portal` stay
unchanged. Root `conftest.py` stays. Spec 061 stays. The Marsal smoke module
stays a freshness check.

Spelling: golden file `data/marsel/db_sanity.yaml`, page `pages/marsal/page.py`,
suite `tests/sanity/marsal_dashboard/`.

## Golden file

One edit. `bottom_action` leaves the `charts_panel` sequence and becomes a
sibling of `charts_panel` under `dashboard`. `id`, `label`, `type`, and every
other leaf stay. `yaml.safe_load` then returns the `dashboard` mapping.

No later edit. A failed read does not write the file.

## Page

`pages/marsal/page.py`

Class `MarsalPage` inherits `ReportShell`. Existing surface, unchanged:

| Rule | Value |
|------|--------|
| `DASHBOARD_SEARCH_TERM` | `מרס"ל` |
| `_report_ready_locator()` | iframe phrase of that search term |
| Open | inherited `navigate` |
| Freshness | inherited `verify_freshness()` |

The page does not load the YAML. Methods below take the loaded `dashboard`
mapping. Strings used as locators come from that mapping. Quote variants of a
passed string (ASCII `"` and Hebrew gershayim) are generated from the
argument. They are not a table of titles.

`core/components/visual_table.py` stays on the default path. `_SHOW_TABLE` is
`("הצג כטבלה", "Show as a table")`. Extend that tuple only when the menu item
on this report is neither string. Do not add a treemap or line reader.
`core/components/kpi.py`, `chart.py`, and `slicer.py` stay. The page may call
`KPI.number`, `KPI.read_text`, `Chart.read`, `Slicer.select`, and
`VisualTable.read_rows` with arguments taken from the block.

## Fixture

`tests/sanity/marsal_dashboard/conftest.py`

```python
from pages.marsal.page import MarsalPage
from tests.helpers.dashboard_fixture import bind_dashboard

dashboard = bind_dashboard(MarsalPage)
```

`bind_dashboard` calls `navigate` through `open_report`. The smoke fixture in
`tests/ui/marsal_dashboard/conftest.py` is a different file and is not edited.

## Methods (additive)

### `wait_for_dashboard_idle(self) -> None`

In the report iframe, if a visible spinner matches
`[class*='spinner'], [aria-busy='true']`, wait until it is hidden
(`expect(...).to_be_hidden` with the page timeout). Then require
`_report_ready_locator()` to be visible.

No `sleep`, no `wait_for_timeout`, no `networkidle`.

The `Slicer` settle hook calls this on `after_select` and returns `False`,
so `Slicer.select` still requires the option text on the combobox.

### `apply_dashboard_filters(self, block: dict) -> None`

1. Read `block["right_sidebar"]["date_range"]`. Locate the control by
   `label`. Write `start_date` into the first input, then
   `wait_for_dashboard_idle`. Write `end_date` into the second input, then
   wait again. Do not invent a second Hebrew name for either input.
2. Walk `block["right_sidebar"]["filters"]` in list order. Skip an item
   whose `selected_value` is `null`. A string is one selection.
3. Build `SlicerDefinition(id=item["id"], role_name=item["label"], kind="dropdown")`
   and call `Slicer.select(id, selected_value)`. After each item, wait.
4. Do not click `reset_filters_button`. Do not call clear-all. Do not treat
   any string, including the all-items label, as a skip word.
5. If the date control or a filter control is not visible, raise
   `AssertionError` whose path is the YAML path of that node and whose text
   includes `העוגן לא נמצא ולכן הבלוק לא נבדק`.

### `read_dashboard(self, block: dict) -> dict`

Return one mapping in the shape of `dashboard`. Do not compare. Do not load
the file. Dispatch is the table in [data-model.md](../data-model.md).

Rules that are easy to get wrong:

- `metric_card` with `value`: `KPI.number(title)`. If that raises
  `ValueError`, return `KPI.read_text(title)` as `value`. Do not turn empty
  into `0`. Do not return `theme`.
- `items` / `breakdown` / `metrics`: parent measures when present (`value`,
  `total`, `percentage`), then each golden row by its identity fields. The
  identity values are the arguments. Extra on-screen rows may be included;
  the helper ignores them.
- `data` and `table_columns`: locate the visual by `title`, call
  `VisualTable.read_rows(container, name=title)`. Map columns by
  `table_columns` onto the golden row's identity key and measure key.
- `data` without `table_columns`: `Chart.read(title)`. Use the categories
  only when every golden identity value is present (quote-folded; numeric
  identity matches digits). Otherwise `VisualTable.read_rows` for that title.
  Do not add a reader for `treemap` or `line`.
- `chart_type` and no `value`, `items`, or `data`: include the node only
  when `title` is visible and the visual container has content other than
  that title. Do not add `data`.
- `has_info_icon: true`: include `True` only when a visible button or image
  inside the card has an accessible name and is not the title. No glyph
  constant. If the card is missing, omit the node.
- `brand.name` and `brand.subtitle`: the visible strings.
- `reset_filters_button`, each `navigation_buttons` item, `bottom_action`:
  include the node only when a visible control's accessible name matches
  `label`. Do not click.
- `start_date`, `end_date`, and `selected_value`: the text shown on the
  control. If the applied token is absent, return the displayed text, not
  the golden token.

## Test

`tests/sanity/marsal_dashboard/test_dashboard_sanity.py`

```python
@pytest.mark.sanity
def test_marsal_dashboard_matches_golden(dashboard):
    block = load_dashboard()
    with validation_step("Open the Marsal report"):
        dashboard.navigate()
    with validation_step("Apply the golden date range and filters"):
        dashboard.apply_dashboard_filters(block)
        dashboard.wait_for_dashboard_idle()
    with validation_step("Read the dashboard from the UI"):
        actual = dashboard.read_dashboard(block)
    with validation_step("Compare the reading to the golden dashboard"):
        assert_dashboard_matches(actual, block)
```

Docstring sections, in order: Objective, Preconditions, Test Steps, Expected
Result. Objective names `dashboard` in `data/marsel/db_sanity.yaml`. Steps
are the four stages above. Expected result states that locator keys are not
data, `null` is skipped, measures match, and a missing anchor fails closed.
The module imports `dashboard` from the local conftest and the two helpers
from `yaml_screen.py`. It contains no locator and no golden leaf.

`tests/ui/marsal_dashboard/test_dashboard_smoke.py` is not modified.

## Comparison

`tests/sanity/marsal_dashboard/yaml_screen.py`

`load_dashboard()` reads `data/marsel/db_sanity.yaml` with `yaml.safe_load`
and returns `["dashboard"]`. It does not read any other file.

`assert_dashboard_matches(actual, expected)` walks `expected`.

| Case | Behavior |
|------|----------|
| Key is `title`, `label`, `id`, `chart_type`, `type`, `direction`, `theme`, or `table_columns` | Not compared. |
| Value is `null` | Not compared. Not written back. |
| Value is a boolean | `actual is expected`, or `ui=` / `golden=`. |
| Value is the string `X` | Fail unless the UI text is non-empty and not `NaN` or `Error`. Do not require the character `X`. |
| Value is int or float (not bool) | Parse the UI text after removing commas, spaces, `%`, and non-breaking spaces. Compare the number. `percentage` uses this path. |
| Other string | Equal after bidi removal and after `"` and `״` are folded together. |
| List of rows | Match each golden row by its identity. Extra UI rows pass. A missing golden row is a missing anchor. |
| Node omitted from `actual`, including a button or a presence-only visual | `AssertionError`: `<path>: העוגן לא נמצא ולכן הבלוק לא נבדק`. |
| Measure or string differs | `AssertionError`: `<path>: ui=... golden=...`. |

Paths start with `dashboard`. List items that have `id` use that id
(`dashboard.top_kpis[total_supplied_resource_items].value`). A data row uses
its identity
(`dashboard.charts_panel[resources_by_category].data[category=...]`).

Button nodes and presence-only visuals have no measure. The node must still
be present in `actual`. Field comparison then skips the locator keys.

The helper does not catch a mismatch and continue. The first failure is the
test failure. It does not open a browser and does not call a page method
except through the test, which already did.

## Catalog

`docs/COVERAGE_CATALOG.md` gains one section after the authorities sanity
section. The table columns are exactly `מפתח ב-YAML`, `שיטה בדף`, `טסט`.
Existing rows, including section 13, stay.

Rows, all tested by `test_marsal_dashboard_matches_golden`:

| מפתח ב-YAML | שיטה בדף |
|-------------|----------|
| `title`, `direction` | Not walked. Open is `navigate`. |
| `right_sidebar.brand` | `read_dashboard` visible text |
| `right_sidebar.reset_filters_button` | Visible by `label`. Not clicked. |
| `right_sidebar.date_range` | `apply_dashboard_filters` start then end, then read back |
| `right_sidebar.filters` | `apply_dashboard_filters` in YAML order, skip `null`, then read back |
| `right_sidebar.navigation_buttons` | Visible by `label`. Not clicked. |
| `top_kpis` | `read_dashboard` (`KPI`, presence, or `items`) |
| `requests_status_panel` | `read_dashboard` |
| `charts_panel` | `read_dashboard` (`VisualTable.read_rows`, or `Chart.read` then `VisualTable.read_rows`) |
| `bottom_action` | Visible by `label`. Not clicked. |

The code-mapping list names `pages/marsal/page.py`,
`tests/sanity/marsal_dashboard/conftest.py`,
`tests/sanity/marsal_dashboard/yaml_screen.py`,
`tests/sanity/marsal_dashboard/test_dashboard_sanity.py`,
`data/marsel/db_sanity.yaml`, and the untouched smoke file
`tests/ui/marsal_dashboard/test_dashboard_smoke.py`.

## Out of scope

- Editing `tests/ui/marsal_dashboard/`.
- Editing any other dashboard, its golden file, or its tests.
- Adding `db/clients/` for Marsal or a helper under `tests/helpers/`.
- Clicking reset, the navigation buttons, or `bottom_action`.
- Switching the git branch.
- Rewriting golden leaves from the UI.

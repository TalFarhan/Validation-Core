# Contract: Marsal sidebar filter dropdown

**Surface**: `MarsalPage.apply_dashboard_filters(block)` for each mapping in `block["right_sidebar"]["filters"]`.

**Caller**: `tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden`. The test does not locate the dropdown.

The golden file is not an input to the page. `block` is the `dashboard` mapping the helper already loaded.

## Resolve

For a filter whose `selected_value` is a string:

1. Read `id`, `label`, and `selected_value` from that mapping.
2. Find a visible `span.textRun` whose folded text equals `label`. Use `_quote_variants` and `_fold`. The comparison is exact.
3. From that span, walk ancestors until one contains exactly one visible `div.slicer-dropdown-menu[role="combobox"][data-testid="slicer-dropdown"]` with an `aria-label` other than `SlicerDate`.
4. Read that `aria-label`. Strip bidi marks with the page's existing plain-text helper. That string is the `Slicer` `role_name`.
5. Bind `Slicer` to the frame where a combobox with that name is visible, using the page's existing frame lookup.

District's `label` is `מחוז`. The `aria-label` read for that caption on the current report is `MahoznamePQR`. The method reads the attribute. It does not contain that literal.

Skip a `span.textRun` that has no one-dropdown ancestor. Skip `מחוז דן` and `מחוזות` when the label is `מחוז`.

## Apply

Build `Slicer` with one `SlicerDefinition`: `id` from the YAML, `role_name` from the `aria-label`, `kind="dropdown"`. The settle hook remains `wait_for_dashboard_idle` after select.

`control(id)` must be visible. When the control's text does not already contain `selected_value` under the existing fold, call `select(id, selected_value)`, press Escape, and call `wait_for_dashboard_idle`.

`Slicer.select` clicks the combobox and the option. This contract does not add a second click sequence.

## Failure

When the caption is missing, the one-dropdown ancestor is missing, the `aria-label` is empty, or `control(id)` is not visible, raise:

`dashboard.right_sidebar.filters[<id>]: העוגן לא נמצא ולכן הבלוק לא נבדק`

`<id>` is the YAML `id` (`district` for the reported failure). Do not build a `Slicer` whose `role_name` is the Hebrew `label`.

## Unchanged

- `data/marsel/db_sanity.yaml` leaves, including `label: מחוז` and `selected_value: מחוז דן`.
- The date-range writer and any control whose `aria-label` is `SlicerDate`.
- `read_dashboard`, `yaml_screen.py`, and the test body, unless the page lookup cannot satisfy the current comparison.
- `core/components/slicer.py` and `core/portal/page.py`.
- `navigate` and the report ready locator.

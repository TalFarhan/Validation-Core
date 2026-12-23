# Contract: Next-filter settle and toolbar dismiss

**Surface**: `MarsalPage.apply_dashboard_filters(block)` on `pages/marsal/page.py`.

**Caller**: `tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden`. The test does not locate filters.

`core/` is not part of this contract.

## Sequence

For each sidebar filter whose `selected_value` is a string, in YAML order:

1. Wait until that filter's YAML `label` caption and its dropdown are visible and actionable, within `self.timeout`.
2. Bind with `_slicer_for(slicer_id, label)`.
3. Require the control to be visible. When the shown text does not contain `selected_value`, call `Slicer.select`.
4. After `Slicer.select`, press Escape, move the mouse to a neutral point off the visual, and call `wait_for_dashboard_idle`.

The wait in step 1 uses the YAML `label` already in the loop. It does not hardcode `מחוז`, `נפה`, or a field `aria-label`.

`wait_for_dashboard_idle` remains the spinner and ready-locator wait. It is not a substitute for step 1.

## Actionable

A filter is actionable when:

- a visible `span.textRun` matches the YAML `label` after the existing fold
- the paired filter dropdown is visible
- that dropdown's `aria-label` is non-empty
- `_filter_dropdown_name` can return that name

## Pointer

The neutral point is off the report visual, for example the page corner `(8, 8)`. The move does not click. The Power BI toolbar must be able to hide before the next filter is bound.

## Failure

If the next filter never becomes actionable before the deadline, raise:

`dashboard.right_sidebar.filters[<id>]: העוגן לא נמצא ולכן הבלוק לא נבדק`

Keep the last lookup error as the cause.

## Unchanged

- `Slicer.select` remains the click path
- Date-range writer and `SlicerDate`
- `data/marsel/db_sanity.yaml`
- Test body and `yaml_screen.py`

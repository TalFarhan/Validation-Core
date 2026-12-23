# Contract: Screen 1 district select and read

Authorities Screen 1 only. `core/` is not part of the contract.

## Signatures

```text
select_screen_1_filter("district", value: str) -> None
read_screen_1_metrics() -> dict
```

`value` is the golden district `מחוז חיפה`. `read_screen_1_metrics()["filters"]["district"]` returns the live district label, or `""` when nothing is selected.

## Select

1. Resolve the live `בחירת מחוז` control on Screen 1.
2. Open the list from the dropdown chevron, or from a click point away from any clear or eraser icon.
3. Choose `מחוז חיפה` from the open list. Scroll that list when the row is not in the first viewport.
4. After settle, the live control must show `מחוז חיפה`.
5. A placeholder `בחירת מחוז`, an empty chip, or a combobox that still lacks `מחוז חיפה` is an unsuccessful apply. Raise with the shown value and `מחוז חיפה`.

`Slicer.select` may still be used to click a named option. Its return is not success unless the live district control shows the requested label.

A later `sub_district` selection does not clear `מחוז חיפה`.

## Read

1. Prefer a sandbox chip for `בחירת מחוז` when a chip is present.
2. Otherwise read the `בחירת מחוז` combobox text.
3. Return `מחוז חיפה` when that is the shown label.
4. Return `""` only when the live control has no selected district.

The Screen 1 test keeps comparing `filters.district` to the golden string. Locators stay on the page.

## Evidence

Run `20261220_084406` applied date `15/06/2025` and then read `district=""`. The screenshot showed empty district and sub-district dropdowns and national counts `241` / `259`.

## Out of scope

- Changing `Slicer.select` for every report
- Editing `data/reshuyot/db_sanity.yaml`
- Screen 2 district read, which already falls back to combobox text

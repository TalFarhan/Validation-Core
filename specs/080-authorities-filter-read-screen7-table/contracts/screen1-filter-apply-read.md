# Contract: Screen 1 filter apply and read

Authorities Screen 1 only. `core/` is not part of the contract.

## Signatures

```text
select_screen_1_filter("district", value: str) -> None
select_screen_1_filter("sub_district", value: str) -> None
select_screen_1_filter("date", value: str) -> None
wait_for_screen_1_idle() -> None
read_screen_1_metrics() -> dict
_live_filter_labels(slicer_id: str) -> list[str]
```

Golden values on this slice: district `מחוז חיפה`, sub-district `נפת גדור`, date `15/06/2025`.

## Apply

1. Apply `district` first.
2. Wait until the live district label contains `מחוז חיפה` and Screen 1 is idle.
3. Apply `sub_district`.
4. Wait until the live sub-district label contains `נפת גדור`, the district label is still `מחוז חיפה`, and Screen 1 is idle.
5. Apply any remaining non-date filters in golden key order.
6. Apply the date last.
7. Wait until Screen 1 is idle and the live district and sub-district labels are present again.

A later date apply does not clear `מחוז חיפה` or `נפת גדור`. If those labels disappear during the date refresh, the wait continues until they return or the bounded timeout ends.

## Read

1. Read `filters.district` from the live district control.
2. Read `filters.sub_district` from the live sub-district control.
3. Read `date` last.
4. Prefer a matching SmartFilter chip. Fall back to combobox text only when that text is a selected label.
5. Return `מחוז חיפה` and `נפת גדור` when those are the shown labels.
6. Return `""` or `[]` only when the live control has no selected label after the wait.

A placeholder `בחירת מחוז` or `בחירת נפה` is not a selected label. The Screen 1 test keeps comparing the golden strings. Locators stay on the page.

## Current failure

Run `20261223_095449` applied district, then sub-district, then date, then read `district=""`. The screenshot paints `מחוז חיפה` and `נפת גדור`. Run `20261223_091057` read `sub_district=[]` on the same painted view.

## Out of scope

- Changing `Slicer.select` for every report
- Reordering Screen 2 or Screen 3 apply
- Editing `data/reshuyot/db_sanity.yaml`

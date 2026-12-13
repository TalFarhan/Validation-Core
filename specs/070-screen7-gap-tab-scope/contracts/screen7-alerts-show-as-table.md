# Contract: Screen 7 Alerts Show as a Table

**Feature**: `070-screen7-gap-tab-scope` | **Date**: 2026-12-13

Marsal, Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged.
Root `conftest.py` stays. Spec 069 stays.
`data/reshuyot/db_sanity.yaml` stays, including
`bottom_tabs_section.alerts.table_data` first row
`רשות: "מטה יהודה"`, `מתחילת_המלחמה: 5434`.
A painted `5,434` matches that golden cell because `yaml_screen._plain`
strips commas. The page does not rewrite the digits.
`yaml_screen.py` stays.
`tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` stays
unless the page edit cannot make this contract observable.

The gap-tab contract is
[screen7-gap-tab-grid.md](./screen7-gap-tab-grid.md). This contract does
not choose the gap grid.

## Page

`pages/authorities_status/page.py`

Class `AuthoritiesStatusPage` inherits `ReportShell`.

| Rule | Value |
|------|--------|
| Screen entry | `read_screen_7_metrics` still returns `read_block_metrics`. |
| Tab dispatch | `bottom_tabs_section` still uses `_read_tab_section`. |
| Click | `התרעות` is clicked, then `מתחילת המלחמה`, each followed by `wait_for_block_idle`. |
| Secondary range | `שבוע אחרון` is confirmed. It is not clicked. |
| Order | `expected.items()` stays YAML order. |
| Compliance and daily trend | `_read_section` stays. |
| Menu helpers | `_open_show_as_table`, `_click_show_table_in_any_frame`, `_read_menu_rows`, `_read_open_export_rows`, `_back_to_report`, `_menu_host`, and `_open_tab_chart` stay byte-for-byte. Screens 1–6 keep calling them. |

`core/components/` stays. The chart choice and the split-grid search stay
on the domain page.

## When the grid is already under the tab

After the time-range click, for the child whose `time_range_filter` is set:

1. Take `spec["tab_name"]` and the schema of `table_data[0]`.
2. Build the distinctive header set with `_distinctive_headers`. For alerts that set is the fold of `מתחילת_המלחמה`. `רשות` and the null leaf are outside it.
3. Search grids inside `_visuals_under_tab(tab_name)` with `_grid_matches_distinctive`.
4. On a match, read `_read_header_rows` and do not open Show as a table.

A grid elsewhere in the report frame does not satisfy step 3. An empty
`_visuals_under_tab` list is not a failure yet. It means the menu may
open.

## When the split table must open

1. Call `_open_show_as_table(self._open_tab_chart(), str(spec["tab_name"]))`.
2. That helper's own order is the menu: right-click, keyboard context menu, then the visual `...` button (`אפשרויות` / `More options`), including the hover that reveals a toolbar drawn only on pointer-over.
3. The helper clicks `הצג כטבלה` or `Show as a table` through `_click_show_table_in_any_frame`.
4. Do not call `_read_menu_rows`. That helper returns to the report before this branch can see the split grid, and its reader does not search `_export_search_roots`.

`_menu_host()` is not an argument. The branch does not implement its own
menu and does not implement its own back-button click.

## While the view is open

Inside `try`, after the menu returns:

1. Require `< חזרה לדוח` (or `Back to report`) visible, using the existing back-control check. The leading `<` is already ignored by `_back_label_text`.
2. Search the active report view: the roots `_export_search_roots` returns (content frame, every other frame, then the host page).
3. Accept a visible `grid`, `table`, or `treegrid` whose headers expose the distinctive measure (`מתחילת המלחמה`).
4. Do not use `_visuals_under_tab` or `_describe_tab_visuals` as this search. An empty `visuals=` string is the miss this contract closes.
5. Read the accepted grid with `_read_header_rows`, then keep rows `_rows_with_measure` accepts, then `_align_record` onto the schema.
6. A grid that only shares `רשות` is not the split table.

## Return

`finally` calls `_back_to_report(tab_name)` after the read returns or the
header failure is assembled. The return does not run before extraction
finishes. The next tab click happens only after the report view is back.

If `_open_show_as_table` raises before the view opens, `finally` still
must not click a back control that is not there. The existing
`_back_to_report` already treats a missing control as a clean return
when the export grid is gone.

## Failure

`use_header_visual` and an empty detail list still raise:

```text
{tab_name}.table_data: header was not visible
```

The message includes the column headers of the grids visible in the
active report view while Show as a table is open. Those headers are
collected inside the `try`, before `finally` leaves the view. The
message does not use `visuals=` from `_visuals_under_tab`.

The inventory does not click and does not invent a row. A failure
inside `_open_show_as_table` still names the open menu items and is not
replaced by this message.

## Out of scope

- Rewriting `_open_show_as_table` so hover runs before right-click.
- Editing `_read_menu_rows` or `_read_open_export_rows`.
- Clicking `שבוע אחרון` to reveal the table.
- Editing `_read_section` or `_read_table_rows`.
- Hardcoding `מטה יהודה`, `5434`, or `5,434`.
- Editing the golden file, `yaml_screen.py`, or `core/`.

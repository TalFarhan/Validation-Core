# Contract: Screen 5 table view and report return

Authorities Screen 5 and `open_screen_by_title` only. `core/` is not part of the contract.

## Signatures

```text
read_screen_5_metrics(block: dict) -> dict
_read_summary_record(key: str, schema: dict, block: dict) -> dict
_export_grid_open() -> bool
_back_to_report(name: str) -> None
open_screen_by_title(title: str) -> None
```

Screen 5 golden `view_mode` is `הצג טבלה`. `show_as_table_summary` is the totals mapping. `title` stays navigation-only.

## Already-open table

1. If compact `חזרה לדוח` is visible, Show as a table is open.
2. That check holds when the open grid has a `רשות` column.
3. `_read_summary_record` then reads the open export grid, table, or pivot.
4. The context menu is not reopened. `_open_show_as_table` is not called.
5. When `view_mode == "הצג טבלה"`, the summary comes from that visible table or pivot.

A normal Screen 3 grid with `רשות` and no `חזרה לדוח` is not treated as Show as a table.

## Return to the report

1. Screen 5 summary read runs the table read inside `try`.
2. `finally` calls the existing return path so `חזרה לדוח` is clicked even when the read raises.
3. `_read_wide_menu_rows` must not leave `_open_show_as_table` outside that `finally` when Screen 5 still uses it.
4. After Screen 5, screen navigation titles are visible.

## Screen open

1. `open_screen_by_title` first clicks visible `חזרה לדוח`.
2. Only then it searches for the screen navigation control named by `title`.
3. Screens 6 and 7 use this same opener.

## Evidence

Run `20261222_094125` Screen 5 failed with `'הצג כטבלה' was not in the context menu` and hierarchy items `הצג את הרמה הבאה` / `הרחב לרמה הבאה`. The screenshot already showed `חזרה לדוח`. Screens 6 and 7 failed because that control was still visible.

## Out of scope

- Editing `core/`
- Editing `data/reshuyot/db_sanity.yaml`
- Changing Screen 3 or Screen 4 readers
- Treating every `רשות` grid as an export view

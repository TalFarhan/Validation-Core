# Contract: Screen 7 alerts Show as a table

Authorities Screen 7 alerts tab only. `core/` is not part of the contract. Screens 1–6 keep calling the shared helpers. A helper change must keep those callers working.

## Signatures

```text
read_screen_7_metrics(block: dict) -> dict
_read_tab_section(expected: dict, block: dict) -> dict
_open_show_as_table(visual: Locator, name: str) -> None
_back_to_report(name: str) -> None
_open_tab_chart() -> Locator
```

Golden tab: `התרעות`. Golden time range: `מתחילת המלחמה`. Golden measure: `מתחילת_המלחמה`.

## When the measure grid is already under the tab

1. Click `התרעות`, then `מתחילת המלחמה`.
2. Wait until the tab is idle.
3. Search `_visuals_under_tab("התרעות")` for a grid whose headers include `מתחילת המלחמה`.
4. On a match, read that grid and do not open Show as a table.

A grid whose headers are `סה"כ אירועים` is not that match. An empty search is not a failure yet. It means the menu may open.

## When Show as a table must open

1. Call `_open_show_as_table` on the alerts chart.
2. A plot right-click may open `הצג את הרמה הבאה` / `הרחב לרמה הבאה`. That menu is a miss.
3. Dismiss the hierarchy menu.
4. Retry from the visual header, keyboard context menu, or `אפשרויות` / more-options control.
5. Click `הצג כטבלה` or `Show as a table` when it is present.
6. Confirm the export view with visible `חזרה לדוח` or the export grid.

The helper does not treat a hierarchy-only menu as success.

## Return

`finally` calls `_back_to_report("התרעות")`.

- If Show as a table opened, `חזרה לדוח` must leave table view.
- If Show as a table never opened, dismiss leftover menus. A closed export grid is a clean return.
- A compact-back hit with `export_grid=False` after a menu miss is not a table-view failure.
- The original `_open_show_as_table` error stays the failure.

## Current failure

Run `20261223_095449` missed `הצג כטבלה` on a hierarchy menu, then raised:

```text
התרעות: 'חזרה לדוח' did not leave Show as a table (back_visible=True, export_grid=False)
```

The screenshot shows the hierarchy menu, the alerts chart, and a table with `סה"כ אירועים`. Screen 7 passed in run `20261223_094703`.

## Out of scope

- Editing `data/reshuyot/db_sanity.yaml`
- Clicking `שבוע אחרון`
- Changing Screen 5 table-view detection except as needed to keep `חזרה לדוח` working
- Editing `core/`

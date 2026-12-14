# Contract: Screen 7 Alerts Table for `מתחילת המלחמה`

**Feature**: `069-screen5-nav-screen7-alerts` | **Date**: 2026-12-13

Marsal, Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged.
Root `conftest.py` stays. Spec 068 stays.
`data/reshuyot/db_sanity.yaml` stays, including
`bottom_tabs_section.alerts.time_range_filter: "מתחילת המלחמה"` and the
first `table_data` row `רשות: "מטה יהודה"`, `מתחילת_המלחמה: 5434`.
`tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` and
`yaml_screen.py` stay.

## Page

`pages/authorities_status/page.py`

Class `AuthoritiesStatusPage` inherits `ReportShell`. Existing surface, unchanged:

| Rule | Value |
|------|--------|
| Screen entry | `read_screen_7_metrics` still returns `read_block_metrics`. |
| Tab dispatch | `bottom_tabs_section` still uses `_read_tab_section`. |
| Time range | `time_range_filter` is still clicked before the table read. `secondary_time_range` is still confirmed and does not add rows. |
| Compliance | `pikud_haoref_compliance` still uses `_read_section`. |
| Daily trend | `daily_trend_summary` still uses `_read_section`. |
| Screen 3 zip | `_read_screen3_visible` stays the columnheader zip for grids that already match that way, including the Screen 3 authority table. |
| Menu | `_open_show_as_table`, `_read_menu_rows`, and `_back_to_report` stay the only Show as a table implementation. This pass calls them. It does not copy them. |

`core/components/` stays. The alerts chart stays on the domain page.

## When the grid is already visible

For the alerts `table_data` schema, after `התרעות` and `מתחילת המלחמה` are clicked:

1. Build the folded forms with `_header_folds` and `_filter_role_name`. Identity keys, including `רשות`, do not make a grid eligible. The null leaf `סהכ_מוסדות_חינוך_סגורים_ופתוחים_חלקית` is not required.
2. `_visual_for_headers` matches `columnheader` text, a group or merged header, `aria-label`, or `title`.
3. The visual is inside the tab that `_read_tab_section` just clicked. A match on the compliance card or the daily trend does not qualify.
4. When that grid has rows, `_read_header_rows` reads them. Show as a table is not opened.
5. A visual whose only overlap is `רשות` is not eligible.

`מתחילת המלחמה` is not a new literal. It arrives as the schema key `מתחילת_המלחמה`.

## When the visual is still a chart

This is the live path. The chart does not paint the header, and the current branch raises `התרעות.table_data: header was not visible`.

1. The host is the alerts chart in the tab that was just clicked: a plot visual (`_chart_host`, `_largest_plot`, or `_chart_candidates` scoped to that tab). It is not `_menu_host()`.
2. Call `_read_menu_rows(chart, tab_name)`.
3. That helper calls `_open_show_as_table`, which right-clicks the visual, tries the keyboard context menu and the options button, and clicks `הצג כטבלה` or `Show as a table`.
4. It waits for the export grid with `_export_back_visible(self.timeout)`. No `sleep`, no `wait_for_timeout`.
5. Rows come from `_read_open_export_rows`.
6. `finally` calls `_back_to_report`, which clicks `חזרה לדוח` and waits until that control is gone. The return runs when the menu opened, including when the row read fails.
7. If the menu opened and the grid still has no distinctive header, raise an assertion that names the tab. Do not call `_menu_host()` and do not call `_read_labeled_bars` for this branch.

## Rows

From the chosen grid, native or export:

1. `_align_record` copies cells onto the golden schema. The authority is `רשות`. The measure is `מתחילת_המלחמה`.
2. `מטה יהודה` and `5434` are not hardcoded. They are present because they are the first golden row of this visual.
3. A null golden leaf (`סהכ_מוסדות_חינוך_סגורים_ופתוחים_חלקית`) is not required to match a header and is not compared.

## What stays green

- `pikud_haoref_compliance.table_data` still returns the `גליל עליון` compliance row, chosen by its own headers. That visual is not right-clicked for alerts.
- `daily_trend_summary.table_data` still returns the `גליל עליון` trend row, chosen by its own headers.
- Tabs without `time_range_filter` stay on the existing `_read_tab_section` branch.
- The donut, `summary`, the policy filter, and the other bottom tabs stay on their current readers.
- Screen 2, Screen 3, and Screen 5 keep calling the same Show as a table helpers. Those helpers are not rewritten.

## Out of scope

- Rewriting the alerts golden rows.
- Editing `_read_screen3_table` or the Screen 3 authority grid.
- A second context-menu or `חזרה לדוח` implementation.
- Treating the institutions-analysis tab's `גליל עליון` row as the alerts result. That tab is painted later. The assertion path is `bottom_tabs_section.alerts.table_data`.
- Fleet smoke.

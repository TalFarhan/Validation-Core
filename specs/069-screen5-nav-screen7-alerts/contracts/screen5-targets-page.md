# Contract: Screen 5 Targets Page Before the Task Slicer

**Feature**: `069-screen5-nav-screen7-alerts` | **Date**: 2026-12-10

Marsal, Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged.
Root `conftest.py` stays. Spec 068 stays.
`data/reshuyot/db_sanity.yaml` stays, including
`dashboard.screen_5_tasks_and_targets.title` and the task list under
`filters.בחירת_משימות_מתוך_יעדים`.
`tests/sanity/authorities_status_dashboard/test_screen5_sanity.py` and
`yaml_screen.py` stay.

## Page

`pages/authorities_status/page.py`

Class `AuthoritiesStatusPage` inherits `ReportShell`. Existing surface, unchanged:

| Rule | Value |
|------|--------|
| Screen entry | `open_screen_5` still calls `open_screen_by_title` with the golden title. |
| Filter entry | `apply_block_filters` still applies `date`, then each non-null filter, in YAML order. |
| Other screens | `open_screen_4`, `open_screen_6`, and `open_screen_7` do not click `לצפייה ביעדים`. |
| Checkbox click | `_select_titled_checkbox` remains the click. The guard decides when it may run for this key. |
| Read | `read_screen_5_metrics` still returns `read_block_metrics`, including `table_data` and `show_as_table_summary`. |

`core/components/` stays. The targets button and the export caption stay on the domain page.

## Guard

Runs at the start of the `בחירת_משימות_מתוך_יעדים` value, before the first option is searched:

1. Read the report header's current page caption. Fold quotes the way `_fold_quotes` already folds them.
2. Compare that caption to `_block_title`. A rail label or a `get_by_text` hit is not the caption.
3. When they differ, the targets page is already active. Do not click `לצפייה ביעדים`.
4. When they match, click the visible button `לצפייה ביעדים`.
5. Wait until the header caption no longer matches `_block_title` and the task slicer host is visible. The bound is `self.timeout`. Use `expect`. Do not call `sleep`, `wait_for_timeout`, or `networkidle`.
6. If the header date pair is no longer the block's two dates, call `_select_date_range` with those dates.
7. For each golden label, wait until a row in that host shows the label, then call the existing select path. The search field is the one inside the host.
8. If step 5 is still the export caption at the end of the bound, raise. Name the caption and `לצפייה ביעדים`. Do not fill the search.

The label text is the YAML item. `אספקת מים ומזון למשק חי` is not a literal in the page.

## After the guard

`table_data` and `show_as_table_summary` are still read by `read_screen_5_metrics`. `view_mode` is still not compared. A targets view that hides the detail table is a failed read of those keys, not a skipped compare.

## Out of scope

- Rewriting `dashboard.screen_5_tasks_and_targets.title`.
- Editing `_click_page_nav` for Screens 1–4, 6, or 7.
- Editing `_select_titled_checkbox` for slicers other than this task key.
- Fleet smoke.

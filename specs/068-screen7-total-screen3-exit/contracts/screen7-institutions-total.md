# Contract: Screen 7 Institutions Total Column

**Feature**: `068-screen7-total-screen3-exit` | **Date**: 2026-12-10

Marsal, Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged.
Root `conftest.py` stays. Specs 066 and 067 stay.
`data/reshuyot/db_sanity.yaml` stays, including
`dashboard.screen_7_educational_institutions.educational_institutions.סך_הכל: 12`
and `אחוז_פתיחה: 100.0`.
`tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` and
`yaml_screen.py` stay.

## Page

`pages/authorities_status/page.py`

Class `AuthoritiesStatusPage` inherits `ReportShell`. Existing surface, unchanged:

| Rule | Value |
|------|--------|
| Screen entry | `read_screen_7_metrics` still returns `read_block_metrics`. |
| Donut dispatch | An English `type: donut` key still calls `_donut_measure_blob` and `_read_donut_measures`. |
| Hebrew donuts | Screen 4's titled donuts still use `status`, `count`, and `percentage` in `_read_typed_visual`. They do not call this totals column. |
| Percent leaf | A label that contains `אחוז` still uses `_percent_near_label`. |
| Breakdown | `פירוט` still uses `_metric_near` once per leaf. |
| Shared pairing | `_metric_near`, `_zipped_metrics`, `_adjacent_number`, and `_measure_text` stay. The totals leaf does not call them. |
| Callout | `_donut_callout_number` stays off `סך_הכל`. Its percent lookahead stays. |

`core/components/` stays. The institutions captions stay on the domain page.

## `סך_הכל`

After the donut host text is in hand:

1. Do not look up the spaced key `סך הכל`. It is not painted.
2. Do not look up the card title `מוסדות חינוך`. That title sits on the center percent.
3. Find the `סה"כ` caption in the donut host, outside a grid, table, or column header. Quote marks are folded the way `_fold_quotes` already folds them.
4. Read the measure above that caption, the one nearer to it than to `נפתחו פיזית באופן מלא`, `מקוון`, `קפסולות`, `סגורים`, or `סיום לימודים`.
5. Ignore a node that contains `%`.
6. Store that node's text on `סך_הכל`. Do not replace it with `_metric_near` or `_donut_callout_number`.
7. `0` in that column stays `0`. `1,234` and `1 234` stay the whole text. `""` stays `""`.

The current screen's `סה"כ` column is `12`. The four status captions are `0`. The center `100.0%` is `אחוז_פתיחה`.

## Compare

`_assert_value` stays. An integer golden still strips grouping commas, spaces, NBSP, narrow NBSP, and a `%` from whatever string the reader returned. This pass makes the totals string the `סה"כ` column, so the compare sees `12` rather than `0`.

The Screen 7 test still applies the golden date and `מדיניות_התגוננות` before the read, then compares every non-null data key.

## Out of scope

- Changing `_zipped_metrics` or `_metric_near` for `פירוט`.
- The Screen 7 policy chip (`specs/064-screen7-filter-read`).
- The percent-prefix callout fix (`specs/067-screen7-donut-total`). That leaf no longer uses the callout. This pass does not put it back.
- Rewriting golden `12` or `100.0`.
- A second live portal case for a zero total or a comma-grouped total. Those are column rules.

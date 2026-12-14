# Contract: Screen 7 Donut Total Count

**Feature**: `067-screen7-donut-total` | **Date**: 2026-12-10

Marsal, Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged.
Root `conftest.py` stays. Spec 066 stays.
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
| Hebrew donuts | Screen 4's titled donuts still use `status`, `count`, and `percentage` in `_read_typed_visual`. They do not call `_read_donut_measures`. |
| Percent leaf | A label that contains `אחוז` still uses `_percent_near_label`. |
| Breakdown | `פירוט` still uses `_metric_near` once per leaf. |
| Shared pairing | `_metric_near`, `_zipped_metrics`, `_adjacent_number`, and `_measure_text` stay. This pass calls them. |

`core/components/` stays. The institutions captions stay on the domain page.

## `סך_הכל`

After the visual text is in hand:

1. Do not look up the spaced key `סך הכל`. It is not painted.
2. Do not look up the card title `מוסדות חינוך`. That title is the line above the center percent.
3. Read `_metric_near` with the caption `סה"כ`. Quote marks are folded the way that helper already folds them.
4. Store that string on `סך_הכל`. Do not replace it with `_donut_callout_number`.
5. `0` stays `0`. `1,234` and `1 234` stay the whole line. `""` stays `""`.

The current screen's `סה"כ` measure is `12`. The center `100.0%` is `אחוז_פתיחה`.

## Callout number

`_donut_callout_number` is not the totals reader. Where it still runs, a match that is only the integer prefix of a percent is not a number. All of these fail the number pattern:

- `100.0%`
- `75.5%`
- `0%`
- `0.0%`

A following slice's count is not promoted to `סך_הכל`.

## Compare

`_assert_value` stays. An integer golden still strips grouping commas, spaces, NBSP, narrow NBSP, and a `%` from whatever string the reader returned. This pass makes the totals string the count, so the compare sees `12` rather than `100`.

The Screen 7 test still applies the golden date and `מדיניות_התגוננות` before the read, then compares every non-null data key.

## Out of scope

- Screen 3 Show as a table (`specs/066-screen3-table-back`).
- The Screen 7 policy chip (`specs/064-screen7-filter-read`). That read already returns `חלקית` on the run that then fails at `סך_הכל`.
- Rewriting golden `12` or `100.0`.
- A second live portal case for a zero total or a comma-grouped total. Those are reader rules, checked by the pairing `_metric_near` already implements.

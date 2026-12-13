# Phase 1 Data Model: Screen 7 Institutions Total and Screen 3 Table Exit

This slice adds no stored schema and no new Python type. The entities are
the Screen 7 institutions total column, the Screen 3 leave control, and
the export grid that is not the authority table.

The page does not load `data/reshuyot/db_sanity.yaml`. The sanity tests
load the blocks and compare. This pass does not change those tests.

## Golden block (`dashboard.screen_7_educational_institutions`)

| Key | YAML type | Read | Compare |
|-----|-----------|------|---------|
| `title` | string | navigation only (`open_screen_7`) | skipped |
| `date` | string | existing date read | unchanged |
| `filters.מדיניות_התגוננות` | string | existing filter read | unchanged |
| `summary` | mapping | existing summary read | unchanged |
| `educational_institutions` | donut mapping | `_read_donut_measures` | this pass, totals leaf only |
| `pikud_haoref_compliance` | table | existing table read | unchanged |
| `daily_trend_summary` | tab section | existing tab read | unchanged |
| `bottom_tabs_section` | tab section | existing tab read | unchanged |

The checked-in donut is `סך_הכל: 12`, `אחוז_פתיחה: 100.0`, and `פירוט`
of `12 / 0 / 0 / 0 / 0`. Those literals stay in the YAML. They are not
copied into the page. The date `10/06/2026` and the policy `חלקית` stay.

The summary table on the same screen (`סיכום פתיחת מוסדות חינוך`) also
shows `סה"כ` `12`. That table is not this leaf. `סך_הכל` is the legend
column on the donut card.

## Donut leaves (`educational_institutions`)

| YAML key | Painted source | Owns |
|----------|----------------|------|
| `type` | locator only | not compared |
| `סך_הכל` | measure in the `סה"כ` column | the count (`12` today) |
| `אחוז_פתיחה` | donut center percent | `100.0%` compared as the float `100.0` |
| `פירוט.נפתחו_פיזית_באופן_מלא` | that slice caption | that slice's count |
| `פירוט.מקוון` | that slice caption | that slice's count |
| `פירוט.קפסולות` | that slice caption | that slice's count |
| `פירוט.סגורים` | that slice caption | that slice's count |
| `פירוט.סיום_לימודים` | that slice caption | that slice's count |

`סך הכל` (the spaced YAML key) is not a painted caption. `מוסדות חינוך`
is the card title beside the percent. It is not a leaf and it is not
the totals lookup.

## Totals column

| Field | Rule |
|-------|------|
| Caption | A short node whose folded text is `סה"כ`, inside the donut host, and not inside a `grid`, `table`, or `columnheader`. |
| Quotes | `_fold_quotes` already maps `"` and `״`, and `'` and `׳`, to one form. |
| Measure | The measure node above that caption whose horizontal center is nearer to this caption than to `נפתחו פיזית באופן מלא`, `מקוון`, `קפסולות`, `סגורים`, or `סיום לימודים`. |
| Not a measure | Any node that contains `%`, including `100.0%`. |
| Neighbor zero | A `0` whose nearest caption is a status label. It is not `סך_הכל` when the `סה"כ` column has another measure. |
| Zero total | The `סה"כ` column's own `0` is the total. |
| Grouping | The whole node text, including `1,234` and `1 234`. The assertion strips commas and spaces. |
| Missing | `""`. A status `0` and the center percent do not replace it. |

## Golden block (`dashboard.screen_3_reference_yaklar`)

| Key | YAML type | Read | Compare |
|-----|-----------|------|---------|
| `title` | string | navigation only | skipped |
| `date` | string | `_read_date` | unchanged |
| `filters` | mapping | existing filter read | unchanged |
| `table_data` | list of one authority row | `_read_screen3_table` | unchanged |
| `show_as_table_summary` | mapping | `_read_show_as_table_summary` | unchanged tree compare |

The checked-in summary is `ציון_סופי: 100`. That literal stays in the
YAML. It is not copied into the page.

Screen 5, unchanged as data, still has `view_mode: "הצג טבלה"` and its
own `show_as_table_summary`. It is the regression surface for the
shared exit, not a second golden edit.

## Leave control

| Field | Rule |
|-------|------|
| Labels | `חזרה לדוח` or `Back to report` |
| Compact | Plain text length at most 32 after bidi marks and a leading `<` are removed. Box at least 8×8. Width at most 360. Height at most 48. |
| Frames | Report iframe, every other `page.frames` entry, and the host page. |
| Wait | The existing click, then at most 4s more across those same roots. |
| Already closed | No compact control and no non-authority export grid. Return. |
| Still open | A non-authority export grid remains and no compact control appears. Raise. |

## Export grid

| Name | What it matches | Used for |
|------|-----------------|----------|
| `_visible_export_grid` | First visible grid, table, or treegrid with a cell, including the Screen 3 authority table | Not the `export_grid` flag in the leave error |
| `_export_grid_open` / `_non_authority_export_grid` | A visible data grid whose box is not the authority table | The still-open decision and the error flag |

The authority table is on screen in the failure screenshot. It is not
evidence that Show as a table is open.

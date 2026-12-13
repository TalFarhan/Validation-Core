# Phase 1 Data Model: Screen 7 Donut Total Count

This slice adds no stored schema and no new Python type. The entities are
the Screen 7 institutions donut, the painted totals caption, and the
percent the total must not absorb.

The page does not load `data/reshuyot/db_sanity.yaml`. The Screen 7 test
loads the block and compares. This pass does not change that test.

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
This pass does not refresh either value.

Screen 4 donuts, unchanged as data, still use Hebrew keys and
`status` / `count` / `percentage`. They are not a second golden edit.
They do not use this reader.

## Donut leaves (`educational_institutions`)

| YAML key | Painted source | Owns |
|----------|----------------|------|
| `type` | locator only | not compared |
| `סך_הכל` | measure paired with `סה"כ` | the count (`12` today) |
| `אחוז_פתיחה` | donut center percent | `100.0%` compared as the float `100.0` |
| `פירוט.נפתחו_פיזית_באופן_מלא` | that slice caption | that slice's count |
| `פירוט.מקוון` | that slice caption | that slice's count |
| `פירוט.קפסולות` | that slice caption | that slice's count |
| `פירוט.סגורים` | that slice caption | that slice's count |
| `פירוט.סיום_לימודים` | that slice caption | that slice's count |

`סך הכל` (the spaced YAML key) is not a painted caption. `מוסדות חינוך`
is the card title and a subject on the summary row. It is not a leaf
and it is not the totals lookup.

## Totals caption

| Field | Rule |
|-------|------|
| Token | `סה"כ` |
| Quotes | `_fold_quotes` already maps `"` and `״`, and `'` and `׳`, to one form. The lookup uses that caption once. |
| Measure | The line `_metric_near` already pairs with the caption: the measure run above it, or the next line when the previous line is not a measure. |
| Not a measure | A line that contains `%`, including `100.0%`, `75.5%`, and `0%`. `_measure_text` rejects those. |
| Zero | The line `0` is the total. It is not an empty read. |
| Grouping | The whole line, including `1,234` and `1 234`. The assertion strips commas and spaces. |
| Missing | `""`. The center percent does not replace it. |

## What the callout is not

`_donut_callout_number` scans for a short Hebrew token followed by a
number. On this card the first such token is `חינוך` in the title, and
the following text is `100.0%`. That scan is not the source of
`סך_הכל`. A percent, including its integer prefix, is not a count for
any leaf that still uses the scan.

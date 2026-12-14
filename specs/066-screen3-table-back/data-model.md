# Phase 1 Data Model: Screen 3 Back to Report After Show as a Table

This slice adds no stored schema and no new Python type. The entities are
the Screen 3 summary the export must return, the leave control that proves
the export is open, and the two failure states the reader must not mix.

The page does not load `data/reshuyot/db_sanity.yaml`. The Screen 3 test
loads the block and compares. This pass does not change that test.

## Golden block (`dashboard.screen_3_reference_yaklar`)

| Key | YAML type | Read | Compare |
|-----|-----------|------|---------|
| `title` | string | navigation only (`open_screen_3`) | skipped |
| `date` | string | `_read_date` | unchanged |
| `table_data` | list of one authority row | `_read_screen3_table` | unchanged |
| `show_as_table_summary` | mapping | `_read_show_as_table_summary` | unchanged tree compare |

The checked-in summary is `ציון_סופי: 100`. That literal stays in the YAML.
It is not copied into the page. The authority row stays
`רשות: "גליל עליון"` with its current cells. This pass does not refresh
either value.

Screen 5, unchanged as data, still has `view_mode: "הצג טבלה"` and its own
`show_as_table_summary`. It is the regression surface for the shared exit,
not a second golden edit.

## Leave control

| Field | Rule |
|-------|------|
| Labels | `חזרה לדוח` or `Back to report` |
| Normalization | Strip bidi marks (`U+200E`, `U+200F`, `U+202A`–`U+202C`) and a leading `<`. Collapse whitespace. |
| Compact | Plain text length at most 32. Box at least 8×8. Width at most 360. Height at most 48. |
| Not the control | A menu item, a paragraph, or the Screen 3 authority grid. |
| Frames | Report iframe (`_report_frame`), every other `page.frames` entry, and the host page. |

## Export grid

A visible `grid`, `table`, or `treegrid` that has a data cell and is not
the locator `_screen3_authority_grid` returns. It can confirm the view
when the leave control is not yet the thing the search found. It is not
proof by itself if it is the authority table from the normal report.

## Summary mapping

`_summary_mapping` is unchanged.

| Input | Result |
|-------|--------|
| No folded rows | `{}`, then the existing no-summary-row error after the view is closed |
| One row | that row, with a short totals caption promoted onto the single number |
| Several rows | the last totals-style row that has no `רשות` value, else the last row |

The Screen 3 golden compare then expects `ציון_סופי` equal to `100`.

## State

| State | What is on screen | What the reader does |
|-------|-------------------|----------------------|
| Normal report | Authority table may be visible. No compact leave control. No export grid beyond that table. | Do not call `_back_to_report`. Error: Show as a table view did not open. |
| Menu only | Context menu is up, possibly with `הצג כטבלה`. The report is still the normal view. | Not an open view. Escape between probes. Try the next point or fail as did-not-open. |
| Export open | Compact leave control, or an export grid that is not the authority table. | Read rows, build the summary, then `_back_to_report`. |
| Exit missed | The view was confirmed, then the leave control cannot be clicked. | Exit error. Include whether an export grid remains. |
| Exit stuck | The click ran and the compact control is still painted. | Existing stayed-visible error. |
| Back on report | Leave control is gone. | Return the summary mapping. |

Open and exit are different states. The normal-report screenshot is the
open state. `_back_to_report` runs only from Export open.

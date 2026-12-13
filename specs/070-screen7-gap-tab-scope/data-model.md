# Data Model: Screen 7 Split Grid and Gap Tab

**Feature**: `070-screen7-gap-tab-scope` | **Date**: 2026-12-13

The golden file is the data. This pass does not add a table, a column,
or a package. The entities below are the readers and the visuals
`_read_tab_section` walks.

## Alerts tab

Bottom-tab child `bottom_tabs_section.alerts`.

| Field | Source | Rule |
|-------|--------|------|
| `tab_name` | Golden | `התרעות`. Clicked with `_click_named`, then `wait_for_block_idle`. |
| `time_range_filter` | Golden | `מתחילת המלחמה`. Clicked the same way. This is the filter, not the menu. |
| `secondary_time_range` | Golden | `שבוע אחרון`. Confirmed with `_confirm_label`. Not clicked. |
| `table_data` | Golden rows | Identity `רשות`. Measure `מתחילת_המלחמה`. Null leaf `סהכ_מוסדות_חינוך_סגורים_ופתוחים_חלקית` is not a required header. |

The first golden row is `רשות` `מטה יהודה`, `מתחילת_המלחמה` `5434`.
The painted cell may be `5,434`. Those literals stay in the YAML. The
page receives them only as schema keys and as cells read from the grid.

Relationship: one alerts tab has one selected time range and one table.
The table is either the grid already under the chart or the split grid
opened from that chart.

## Alerts chart visual

The bar visual under the tab that was just clicked.

| Field | Rule |
|-------|------|
| Locator | `_open_tab_chart`. Lowest visible `visualContainer` that is not already a `grid`, `table`, or `treegrid`, at least 280 by 160. |
| When it is used | Only after the under-tab search finds no grid that exposes the distinctive header. It is the argument to `_open_show_as_table`. |
| When it is skipped | A matching grid is already under the tab. The menu stays closed. |

`_menu_host` is a different visual: the first visible grid in the frame.
It is not the alerts chart and it is not the split grid.

## Distinctive header

| Field | Rule |
|-------|------|
| Schema key | `מתחילת_המלחמה` |
| Painted label | Folded with `_header_folds` and `_filter_role_name` to `מתחילת המלחמה` |
| Match | `_distinctive_headers` plus `_grid_matches_distinctive` |
| Ignored | `רשות` alone. The null leaf. A header on a grid that is not the open split table and not under the tab. |

## Already-visible grid

A `grid`, `table`, or `treegrid` inside a visual returned by
`_visuals_under_tab(tab_name)` whose headers include the distinctive
header.

State: present, before Show as a table. Read with `_read_header_rows`.
The menu stays closed.

## Open split view

The layout after `_open_show_as_table` succeeds.

| Field | Rule |
|-------|------|
| Back control | Visible text matching `חזרה לדוח` or `Back to report`. The painted label may be `< חזרה לדוח`. `_back_label_text` strips one leading `<`. |
| Scope | The active report view: roots from `_export_search_roots` (content frame, other frames, host page). Not `_visuals_under_tab`. |
| Split grid | Visible `grid`, `table`, or `treegrid` in that scope whose headers expose the distinctive measure. |
| Read | `_read_header_rows` on that grid, then `_rows_with_measure` and `_align_record`. |
| Leave | `_back_to_report` in `finally`, after the read or the header raise is built. |

State transitions:

```text
click התרעות
  → wait_for_block_idle
  → click מתחילת המלחמה
  → wait_for_block_idle
  → grid under the tab exposes מתחילת_המלחמה?
       yes → _read_header_rows → align → table_data
       no  → _open_show_as_table(_open_tab_chart())
             → < חזרה לדוח visible
             → split grid in the active report view
             → read rows
             → finally חזרה לדוח
             → rows carry the measure?
                  yes → align → table_data
                  no  → raise header was not visible
                        + column headers from the open view
```

`שבוע אחרון` is not a state in this chain.

## Gap tab

Bottom-tab child `bottom_tabs_section.gap_reasons_breakdown`. No
`time_range_filter`.

| Field | Source | Rule |
|-------|--------|------|
| `tab_name` | Golden | `פילוח סיבות לפערי פתיחה`. Clicked, then `wait_for_block_idle`, before the institutions tab is clicked. |
| Identity | Schema | `פער` |
| Measure | Schema | `פער_מופיע` |
| Accepted grid | Active tab | One grid that shows both headers. `סיום לימודים` is `1` because that cell is `1`. |

The other eight golden labels stay `0` when that is the cell. The page
does not write either digit.

## Rejected grids

Visible during the gap iteration. Not the gap matrix.

| Candidate | Why it fails |
|-----------|----------------|
| Institutions grid | Headers are the institutions schema (`סה"כ` and the status columns), a visible `12` without `פער` and `פער_מופיע`, or zero column headers. It becomes legal only when `נתוני פתיחת מוס"ח` is the active tab. |
| Summary cards | `כל הרשויות` and `שינוי מגמה חיובי`. No gap column headers. |
| First visible grid | `_menu_host()` when it fails the gap header pair. Not opened as Show as a table for this tab. |
| Labeled bars | `_read_labeled_bars` writes `0` for a Hebrew label with no number. It does not supply `פער_מופיע` for this tab. |

A mismatch records the selected grid's column headers and the values on
the row whose identity text is `סיום לימודים`.

## Institutions tab

Same `else` branch, after the gap read has finished.

| Field | Rule |
|-------|------|
| `tab_name` | `נתוני פתיחת מוס"ח` |
| Identity | `סיבות_לפערי_פתיחה` and `רשות` |
| Measure | `סהכ` and the status columns |
| Golden row | `סיום לימודים` / `גליל עליון` / `סהכ` `12` |

Its grid is the one that covers that schema. The gap rejection does not
run against it.

## Frozen readers

These stay on their current code paths.

| Entity | Path | Golden check that must stay |
|--------|------|------------------------------|
| Compliance | `_read_section` | `גליל עליון` on its own headers |
| Daily trend | `_read_section` | `גליל עליון` on its own headers |
| Screens 1–6 Show as a table | `_read_menu_rows`, `_open_show_as_table`, `_back_to_report` | Unchanged call order |

Tab order stays `alerts`, then `gap_reasons_breakdown`, then
`institutions_analysis`.

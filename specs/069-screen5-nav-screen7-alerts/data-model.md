# Phase 1 Data Model: Screen 5 Targets Page and Screen 7 Alerts Table

This slice adds no stored schema and no new Python type. The entities are
the Screen 5 export page, the targets page, the task slicer, the Screen 7
alerts chart, the alerts grid that Show as a table opens, and the one-row
table that must not be selected.

The page does not load `data/reshuyot/db_sanity.yaml`. The sanity tests
load the blocks and compare. This pass does not change those tests.

## Golden block (`dashboard.screen_5_tasks_and_targets`)

| Key | YAML type | Read | Compare |
|-----|-----------|------|---------|
| `title` | string | navigation, then the export-page check | skipped by `yaml_screen` |
| `view_mode` | string | Show as a table during the read | skipped |
| `date` | list of two strings | existing date-range read | unchanged |
| `filters` | mapping | `apply_block_filters` | the task list is selected, not compared as text |
| `table_data` | list of rows | `read_screen_5_metrics` | unchanged |
| `show_as_table_summary` | mapping | `read_screen_5_metrics` | unchanged |

`filters.בחירת_משימות_מתוך_יעדים` is a list. Null filters are skipped.
The list includes `אספקת מים ומזון למשק חי`. Those strings stay in the
YAML. They are not copied into the page as the only accepted option.

The date pair is `01/10/2026` and `08/12/2026`. `אספקת_מים_ומזון_למשק_חי`
on the detail row and on the summary is `100`.

## Export page and targets page

| Field | Rule |
|-------|------|
| Export caption | The report header's current page name. Quote-folded, it equals `_block_title` for Screen 5. Today that title is `הזנות יקל"ר מלאות לייצוא`. |
| Not the export caption | A page-nav label or an export visual that merely contains the same words. `_block_ready_locator` matching `get_by_text` is not the active page. |
| Targets control | The visible button `לצפייה ביעדים` while the header caption is the export caption. |
| Targets page | The view after that button, whose header caption is not the export caption, and whose task slicer host is visible. |
| Already there | A header caption that is not the export caption. The button is not clicked. |
| Dates | After the view change, the header pair must still be the block's two dates. Otherwise `_select_date_range` runs again before the search. |

## Task slicer

| Field | Rule |
|-------|------|
| Key | `בחירת_משימות_מתוך_יעדים`, role name with underscores as spaces. |
| When | Once, before the first option of this key is searched. Other keys are unchanged. |
| Host | The visual that carries this filter title. The search field is inside that host. |
| Row | A visible slicer row whose folded text matches the golden label about to be selected. |
| Click | The existing `_select_titled_checkbox` path, after the row is visible. |
| Miss | The header caption is still the export caption when `self.timeout` elapses. Raise. Name the caption and `לצפייה ביעדים`. Do not search. |

## Golden block (`dashboard.screen_7_educational_institutions`)

| Key | YAML type | Read | Compare |
|-----|-----------|------|---------|
| `title` | string | navigation only | skipped |
| `date` | string | existing date read | unchanged |
| `filters.מדיניות_התגוננות` | string | existing filter read | unchanged |
| `summary` | mapping | existing summary read | unchanged |
| `educational_institutions` | donut mapping | existing donut read | unchanged |
| `pikud_haoref_compliance` | table | `_read_section` | unchanged |
| `daily_trend_summary` | tab section | `_read_section` | unchanged |
| `bottom_tabs_section.alerts` | tab plus table | this pass | alerts rows |
| Other bottom tabs | tab plus table | existing tab read | unchanged |

The alerts child keeps `tab_name: "התרעות"`, `secondary_time_range: "שבוע אחרון"`, and `time_range_filter: "מתחילת המלחמה"`. The first `table_data` row is `רשות: "מטה יהודה"` and `מתחילת_המלחמה: 5434`. Those literals stay in the YAML.

## Alerts chart and alerts grid

| Field | Rule |
|-------|------|
| Tab | Clicked before the read, from `tab_name` (`התרעות`). |
| Time range | Clicked before the read, from `time_range_filter` (`מתחילת המלחמה`). |
| Chart | The bar-chart visual in that tab. It is the host for Show as a table. It is not `_menu_host()` and not the compliance or daily-trend grid. |
| Already a grid | `_visual_for_headers` finds a grid whose headers include `מתחילת_המלחמה`. `_read_header_rows` reads it. Show as a table is not opened. |
| Switch | `_read_menu_rows(chart, tab_name)`. That calls `_open_show_as_table` and `_back_to_report`. The menu labels stay `הצג כטבלה` / `Show as a table`. The leave label stays `חזרה לדוח`. |
| Wait | The export grid and the context menu wait inside `self.timeout` through the existing helpers. No sleep. |
| Return | `_back_to_report` runs from `_read_menu_rows`'s `finally` whenever the menu opened, including when the row read fails. |
| Distinctive header | `מתחילת_המלחמה`, folded to `מתחילת המלחמה`. The null `סהכ_מוסדות_חינוך_סגורים_ופתוחים_חלקית` leaf is not required to match. |
| Rows | `_read_open_export_rows`, then `_align_record` onto the golden schema. `רשות` is the authority. `מתחילת_המלחמה` is the measure. |
| Not eligible | A grid whose overlap with the schema is only identity keys. `רשות` alone is not enough. |
| Miss | The alerts chart does not open a grid with that header. Raise. Name the tab. Do not read `_menu_host()`. |

## One-row stand-in

| Table | Identity it returns | Why it is not the alerts table |
|-------|---------------------|--------------------------------|
| `pikud_haoref_compliance.table_data` | `גליל עליון` | Headers are the compliance columns. It does not match `מתחילת המלחמה`. |
| `daily_trend_summary.table_data` | `גליל עליון` | Headers are the trend columns. It does not match `מתחילת המלחמה`. |
| `institutions_analysis.table_data` | `גליל עליון` | It is a later tab. The failure screenshot shows it because the compare runs after every tab. |

A one-row alerts table remains valid when its non-identity header matches. The reject rule is the missing header, not the row count.

## State

```text
Screen 5
  opened by title
  → header caption is the export title
  → click לצפייה ביעדים
  → header caption is the targets page
  → dates still the golden pair, or applied again
  → task row visible
  → existing checkbox select
  → read_screen_5_metrics

Screen 7 alerts
  click התרעות
  → click מתחילת המלחמה
  → grid already shows מתחילת המלחמה?
       yes → _read_header_rows, do not open the menu
       no  → _read_menu_rows on the alerts chart
             → הצג כטבלה
             → export grid
             → finally חזרה לדוח
  → rows aligned onto רשות and מתחילת_המלחמה
  → no header after that: raise, do not read the first grid
```

Compliance and the daily trend do not enter the alerts state. They stay on `_read_section`.

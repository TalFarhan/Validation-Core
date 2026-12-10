# Phase 1 Data Model: Authorities Status Screens 4–7 YAML Sanity

This slice adds no database schema. The entities are one golden YAML block as loaded by PyYAML and the dict `read_block_metrics(block)` returns. The page returns display text and booleans. The assertion helper applies the integer rule when the golden node is an `int`, the float rule when it is a `float`, the boolean rule when it is a `bool`, the `X` rule when the golden string is `X`, and the plain-string rule otherwise.

`date` and non-null `filters` are inputs, then checked results when those keys are in the block. Every `title` is stored in the YAML and is passed to navigation or to a section locator. The walk skips it. The reader does not return it.

`dashboard.screen_1_national_status`, `dashboard.screen_2_service_targets`, and `dashboard.screen_3_reference_yaklar` are sibling blocks in the same file. This slice does not load them and does not rewrite them.

## Golden record (`data/reshuyot/db_sanity.yaml`)

Root key: `dashboard`. Checked blocks, one per test file:

| Block | Test file | Date key | Non-null filters |
|-------|-----------|----------|------------------|
| `screen_4_protection_and_activation` | `test_screen4_sanity.py` | absent | none (`filters` values are all `null`) |
| `screen_5_tasks_and_targets` | `test_screen5_sanity.py` | absent | `בחירת_משימות_מתוך_יעדים` is a list; the other filter values are `null` |
| `screen_6_yaklar_attendance` | `test_screen6_sanity.py` | present | `בחירת_מחוז` is a string; the other filter values are `null` |
| `screen_7_educational_institutions` | `test_screen7_sanity.py` | present | `מדיניות_התגוננות` is a string; the other filter values are `null` |

The checked-in file holds the live golden values. This plan does not copy those numbers, names, or dates into Python. Shapes below use empty strings and zeros as the schema.

### Locator keys (not compared)

| Key | Where it appears | What the page does with it |
|-----|------------------|----------------------------|
| `title` | block, or nested (compliance section) | click or locate; never a compared cell |
| `tab_name` | each bottom-tab object | click that tab |
| `active_tab` | `daily_trend_summary` | click that tab before `table_data` |
| `view_mode` | Screen 5, value is the show-as-a-table menu label | choose the menu reader |
| `type` | donut, gauge, or card mapping | choose the visual reader |
| `screen_number` | Screen 4 | ignored metadata |

`available_tabs`, `secondary_tab`, and `secondary_time_range` are confirmed as visible controls. They are not tables.

### `date` and `filters`

| Field | YAML type | Apply | Match |
|-------|-----------|-------|--------|
| `date` | string, only when the key exists | `_select_date` before filters | selected label |
| `filters.<key>` | `null` | skip | skip |
| `filters.<key>` | string | one selection | that selected label |
| `filters.<key>` | list of strings | one selection per item, none cleared | every golden label is selected |

The accessible name is `<key>` with `_` replaced by a space. Order is YAML key order.

### Summary and nested leaves

A mapping that is not a donut, gauge, card, table section, or tab section is a summary. Each leaf is read by the label formed from its key (`_` becomes a space). A key that already contains a trailing space keeps that space. Nested mappings walk the same way. A list of strings matches by membership: every golden string is visible, and extra UI strings do not fail.

Screen 4 `summary` uses this shape: scalar counts, one fraction object (`מונה`, `מכנה`, `שמות_הרשויות`), and that name list. Screen 7 `summary` uses the same walker, including the fraction object and the policy strings.

### Donut, gauge, and card

```yaml
<section or visual key>:
  type: donut          # not compared
  status: ""
  count: 0
  percentage: 0
  <breakdown key>:     # optional nested mapping, Screen 7 פירוט
    <slice key>: 0
```

```yaml
<visual key>:
  type: gauge          # not compared
  min: 0
  value: 0
  max: 0
```

```yaml
<visual key>:
  type: card           # not compared
  value: 0
```

When the YAML key contains Hebrew, that key with `_` replaced by a space is the visual title. Gauge `min` / `max` are `KPI.scale` `minimum` / `maximum`. Only keys present beside `type` are returned and compared. Screen 4 `kpis` and `optimal_protection` are mappings of these visuals, and their keys are the visual titles.

Screen 7 `educational_institutions` is one donut whose key is not a visual title. The container heading is the visual title. The leaves are measures inside that visual:

| Leaf | Where it is painted | Compared value |
|------|---------------------|----------------|
| `סך_הכל` | total callout inside the donut | the callout's number |
| `אחוז_פתיחה` | percent caption inside the same visual | the percent number |
| `פירוט.<slice key>` | slice caption inside the same visual | that slice's count |

The first Hebrew leaf is not a page-wide title search. After this donut is returned, the walk continues to `pikud_haoref_compliance`, `daily_trend_summary`, and `bottom_tabs_section`.

### Tables

```yaml
table_data:
  - <identity keys...>: ""
    <header folded to _>: 0
total:                   # optional sibling, not a row of table_data
  <header folded to _>: 0
show_as_table_summary:   # one mapping
  <header folded to _>: 0
  סך_הכל: 0
```

Identity on a golden row is the tuple of whichever of these keys that row has, in this order: `רשות`, `פער`, `אזור_הנחייה`, `role`, `name`, `date`, `English_Date`, `מחוז`, `סיבות_לפערי_פתיחה`. `תפקיד_נוסף` is appended when present. Numbers and booleans are measures, not identity.

Screen 5 `table_data` is identified by `רשות`. Its `show_as_table_summary` is the totals mapping and includes `סך_הכל`. Screen 7 compliance rows use `רשות`. Daily-trend rows use `אזור_הנחייה` plus `רשות`. Gap rows use `פער`. Institution rows use `סיבות_לפערי_פתיחה` plus `רשות`, and `total` sits beside `table_data`.

A native grid whose folded headers cover the golden columns is read in place, including virtualized rows. Otherwise the menu path fills `table_data`. `show_as_table_summary` always uses the menu path. Detail rows and the totals mapping may come from one export: rows that carry the detail identity stay in `table_data`; the row or the single mapping that carries the totals field becomes the summary.

On that summary record, each column key is the header's full painted text after format characters are removed and whitespace is folded to `_`. Columns from later horizontal viewports join the same row by `aria-colindex`. A golden numeric field with no folded header is returned as an empty UI value and fails. The golden number stays in the file.

### Role cards (Screen 6 `roles`)

```yaml
roles:
  - role: ""            # card heading; also the list identity
    summary:
      התייצבו: 0
      לא_התייצבו: 0
      לא_מאויש: 0
    municipalities:
      - רשות: ""
        תפקיד_נוסף: ""  # optional; part of the row identity when present
        התייצב: true    # check indicator true, cross indicator false
```

`role` matches the card when the header's own normalized label equals that string. A longer header that only contains the role is a different card. `summary` leaves are the keys the YAML lists, read inside that card. Municipality identity is `רשות`, plus `תפקיד_נוסף` when the row has it, so repeated authorities stay distinct. `התייצב` is the check or cross indicator on that municipality row. The reader does not check that `התייצבו` equals the number of `true` rows. Both are compared to the UI on their own. The role string stays in the YAML.

### Tab sections (Screen 7)

```yaml
daily_trend_summary:
  active_tab: ""        # clicked; not a cell
  table_data: []
  secondary_tab: ""     # control must exist; no rows are invented

bottom_tabs_section:
  available_tabs: []    # each label is a visible tab
  <tab key>:
    tab_name: ""        # clicked
    time_range_filter: ""    # selected before the read, when not null
    secondary_time_range: "" # other option exists; not the required selection
    table_data: []
    total: {}           # present only on the institutions tab today
```

`time_range_filter` is a value to select, not a column header. The table under that tab is read after the selection. A bottom tab that is not a native grid uses the show-as-a-table helper.

### Placeholder and empty

| Golden | UI | Result |
|--------|----|--------|
| `"X"` | non-empty text, not `NaN` or `Error` | pass |
| `"X"` | empty, missing, `NaN`, or `Error` | fail |
| `null` filter | anything | not applied, not compared |
| `null` data cell | anything | not compared, YAML unchanged |
| real number or sentence | empty, `NaN`, or `Error` | fail, YAML unchanged |
| real number or sentence | a different real value | fail, YAML unchanged |
| key absent from the corrected export | n/a | that key may be removed from this block only |

## Returned dict

`read_screen_N_metrics(block)` returns `read_block_metrics(block)`.

The dict contains the data keys of that block. It omits `title`, `screen_number`, `view_mode`, `type`, `tab_name`, and `active_tab`. It includes `date` when the block has `date`. It includes `filters` with only the non-null keys. It includes each section the block has (`summary`, `kpis`, `optimal_protection`, `table_data`, `show_as_table_summary`, `roles`, `educational_institutions`, `pikud_haoref_compliance`, `daily_trend_summary`, `bottom_tabs_section`), shaped like the golden node with locator hints removed.

A data key that is in the block and missing from this dict fails the walk.

# Phase 1 Data Model: Authorities Status Screen 3 YAML Sanity

This slice adds no database schema. The entities are the golden YAML block as loaded by PyYAML and the dict `read_screen_3_metrics()` returns. The page returns display text. The test applies the integer rule when the golden node is an `int`, the float rule when it is a `float`, and the string rule otherwise.

`date` and `filters` are inputs when present, then checked results when those keys are in the block. `title` is stored in the YAML and is passed to `open_screen_3`. The walk skips it. The reader does not return it.

`dashboard.screen_1_national_status` and `dashboard.screen_2_service_targets` are sibling blocks in the same file. This slice does not load them and does not rewrite them.

## Golden record (`data/reshuyot/db_sanity.yaml`)

Root key: `dashboard`. Checked block: `screen_3_reference_yaklar`.

Shape of the checked-in block:

```yaml
dashboard:
  screen_3_reference_yaklar:
    title: ""                 # passed to open_screen_3; walk skips it
    date: ""                  # selected date label; applied first when present
    table_data:               # list of mappings; identity is רשות
      - רשות: ""
        <header folded to _>: ""
    show_as_table_summary:    # one mapping, not a list
      <header folded to _>: 0
```

The empty strings and the zero are the schema. The checked-in file holds the live golden values, including the current date, the authority row, and the summary numbers. This plan does not copy those values into Python.

There is no `filters` key in the current block. When a later edit adds one, it sits beside `date` and uses the same slicer ids as Screen 2 (`district`, `sub_district`). A string is one label. A list is one label per item.

### `title`

| Field | YAML type | UI | Match |
|-------|-----------|-----|--------|
| `title` | string | page-navigation control | not compared |

The page clicks a visible tab, button, menuitem, option, or link whose accessible name equals the title or the trailing segment after ` - `. `_quote_spellings` supplies the gershayim variant. The ready locator is that page-name text.

### `date` and `filters`

| Field | YAML type | UI reading | Match |
|-------|-----------|------------|--------|
| `date` | string | selected `בחירת תאריך` label | exact display text after bidi and outer whitespace are removed |
| `filters.<id>` | string or list | selected label for that id | exact display text; a list matches item-wise in YAML order |

`date` is applied only when the key is present and non-empty. Filters are applied only when the key is present. The reader returns `filters` even when the golden block omits it. The walk ignores that extra key.

### `table_data`

A list of mappings. The current rows include `רשות`. Other keys are the visible column headers with internal whitespace folded to `_`.

| Rule | Value |
|------|--------|
| Identity | `רשות` when that key is on the first golden object |
| Extra UI rows | ignored |
| Extra UI columns | ignored |
| Missing golden row | fail at `dashboard.screen_3_reference_yaklar.table_data[רשות=<value>]` |
| Missing golden column | fail at that field path |
| Multi-line cell | all visible lines, joined with a single space |
| Integer cell | grouped digits parse to the golden int |
| Float cell | the displayed number parses to the golden float |
| String cell | `_plain` equality |

The main table is the visible grid whose header contains `רשות`. A virtualized grid is collected with `collect_virtualized_rows`. This read does not open Show as a table.

### `show_as_table_summary`

One mapping. Keys are folded export headers. Values are that row's cells.

| Rule | Value |
|------|--------|
| Source | `extract_visual_as_table(..., prefer_native=False)` |
| Menu | `הצג טבלה` or `הצג כטבלה`, then `חזרה לדוח` |
| One export row | that row is the summary |
| Several export rows | the row with no `רשות` value, when other rows have `רשות` |
| Host | the Screen 3 visual that is not the authority grid used for `table_data` |
| Shape | flat dict, matching the golden mapping |

`רשות` is not required on the summary. The current golden summary has no authority name.

## Reader dict

`read_screen_3_metrics()` returns:

```text
{
  "date": str,
  "filters": dict,
  "table_data": list[dict],
  "show_as_table_summary": dict,
}
```

`title` is absent. Numbers may be strings as painted; the test parses them when the golden node is an int or a float. `selected` is omitted unless the Screen 3 grid marks a row, and the walk ignores it unless the golden row also has `selected`.

## Row identity

The Screen 3 helper inspects the first golden object:

1. `name`
2. `date`
3. `English_Date`
4. `מחוז`
5. `רשות`
6. else `title`

Screen 2's helper is a different function and still ends at `מחוז`, then `title`.

## State transitions

1. Report open on Screen 1 (existing fixture).
2. `open_screen_3(title)` → Screen 3 page name visible.
3. `select_screen_3_filter("date", date)` when `date` is present → idle.
4. One `select_screen_3_filter` per filter label when `filters` is present → idle after each.
5. `wait_for_screen_3_idle`.
6. Read the `רשות` grid into `table_data`.
7. `extract_visual_as_table` → Show-as-a-table grid → summary mapping → `חזרה לדוח` hidden.
8. Walk golden keys except `title`.

A spinner that stays visible, a missing navigation control, or a Show-as-a-table grid that never appears raises `AssertionError` and does not write the golden file.

## Validation rules

- UTF-8. Hebrew preserved. A string that contains a quote or a colon stays quoted if the golden block is edited.
- One field per line. Sequence dashes under `table_data` keep the indent already used in that block.
- An in-place golden edit does not dump the document and does not touch sibling blocks.
- Empty `table_data`, `NaN`, `Error`, or a broken layout where the block expects a row stops the slice. Those states are not stored.

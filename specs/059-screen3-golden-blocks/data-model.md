# Data Model: Screen 3 Golden Block Validation

**Feature**: `059-screen3-golden-blocks` | **Date**: 2026-12-07

On 2026-12-07 no Screen 3 key is added or value-edited. The model below is the block the only single Screen 3 test already loads. Values stay on disk until a later diff names paths inside this block. The page does not load the file.

Source file, when a future diff touches it: `data/hosen/db_sanity.yaml`.

The authorities file `data/reshuyot/db_sanity.yaml` has no Screen 3 entity. Its Screen 2 entities stay in feature 058. The Hasbara block `hasbara_dashboard.screen_3_satisfaction_feedback` is a second Screen 3 document and is clean. It is not modeled here because the diff does not select it. If a later diff selects it, the same rules apply to the keys that diff names, under the tests that already load that block.

## Loaded document

```text
hosen_dashboard.screen_3_geographic_investigation
  title: str                              # unchanged unless the diff edits it
  date_range
    start: str                            # applied when both ends are present
    end: str
  filters
    level_selected: str                   # applied when not null
    district: str
    subdistrict: str
    authority: null                       # skipped by the test; stays null unless the diff edits it
  graphs
    final_resilience_score
      title: str
      legend: str
      data: list[ChartPoint]              # row identity date
    categories: list[CategoryChart]       # row identity title
```

A new key from a later diff is added inside this mapping. A second `data`, `filters`, or `graphs` key at the same indent as the existing one replaces that sibling and fails the parse gate.

## ChartPoint

| Field | Type | Rule |
|-------|------|------|
| `date` | string | Row identity. `_row_key` returns `date` for a path that ends in `.data`. It stays even when other fields are dropped. |
| `score` | string | Display text, including a percent sign. The existing `assert_value` does not parse it into a number. Replace it only when this path is in the diff and the corrected read returned it. |

## CategoryChart

| Field | Type | Rule |
|-------|------|------|
| `title` | string | Row identity for the `categories` list. Quote spellings of `"` and `״` already compare as equal in the test. Do not rename the key. |
| `data` | list[ChartPoint] | Same point rules as the final-score series. |

## Fields a later diff may introduce

| Kind | Rule |
|------|------|
| Filter | Nested under the existing `filters` mapping unless the diff shows a new mapping. Applied only when the test already applies that key. A `null` value stays skipped. |
| Summary card | Its own key on its own line under the Screen 3 block. Values come from the corrected read. |
| Main table row | A list item. The identity key is the one the test already uses for that list. On this Hosen test that is `date` or `title`, not a municipality name, unless the test's identity function already returns that name. |
| Map state | Its own key. An empty map, `NaN`, or `Error` where the block expects a state stops the slice. |
| `view_mode` | Kept only when the diff added it. The reader the test already calls performs that transition and returns to the report. This slice does not invent the key. |

## Value rules for an allowed edit

- One field per line. Sequence dashes use the indent of the lists already in this block.
- UTF-8. Hebrew characters stay. A string that contains a quote or a colon is quoted.
- A fractional numeric field the reader returns as a number is a YAML float. A whole number is an int. Display text, including `85%` and multi-line Hebrew, stays a string.
- `NaN`, `Error`, an empty list where the golden block expects rows, and a broken layout are not legal golden values. They stop the slice.
- Do not copy a date, a filter label, a municipality name, a column name, or a score from this document into Python.

# Contract: Other authorities screens keep current filter order

This slice inventories Screens 2–7. It does not reorder their apply helpers unless a live run shows the same empty-filter read as Screen 1.

## Current apply order

| Screen | Apply path | Date order | Latest relevant result |
|---|---|---|---|
| 1 | `test_screen1_sanity.py` | date last in the working tree | `20261223_095449` empty district read |
| 2 | `test_screen2_sanity.py` | date first, then slicers | passed in `20261223_091057` |
| 3 | `test_screen3_sanity.py` | date first, then slicers | passed in `20261223_091057` |
| 4–7 | `yaml_screen.py` → `apply_block_filters` | date first, then non-null filters | Screen 7 `20261223_095449` failed on alerts table |

## Rule

1. Do not change Screen 2 or Screen 3 apply order in this slice.
2. Do not change `apply_block_filters` date-first order in this slice.
3. Screen 7 stays gated on `_open_show_as_table` and `_back_to_report`.
4. If a later live run shows Screens 2–7 reading empty filter labels after date apply, that is a new slice.

## Out of scope

- Rewriting `yaml_screen.py` apply order
- Editing golden dates or filters

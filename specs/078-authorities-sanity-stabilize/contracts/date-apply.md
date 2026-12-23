# Contract: Authorities date apply

Authorities status page only. `core/` is not part of the contract.

## Signatures

```text
select_screen_1_filter("date", value: str) -> None
select_screen_2_filter("date", value: str) -> None
select_screen_3_filter("date", value: str) -> None
apply_block_filters(block: dict) -> None
_select_date(value: str, settle=...) -> None
_pick_open_date(control, value: str) -> None
```

`value` is a golden `DD/MM/YYYY` string. Current failing values are Screen 2 `10/03/2026` and Screen 7 `10/06/2026`. Nearby passing values include Screen 1 `15/06/2025` and Screen 6 `09/06/2026`.

## Open and pick

1. Resolve the visible `בחירת תאריך` combobox on the current screen.
2. Open the list. Wait until a date row is painted.
3. If the requested row is visible, click it.
4. If it is not visible, scroll the open listbox or popup scroller. After each scroll, wait until the last visible date row changes.
5. Stop scrolling when the target row is visible, the last visible row does not change, or the bounded budget ends.
6. Click the target row when it becomes visible.

A first-viewport date does not require a full-list walk.

## Verify

After the click, the combobox text must contain the requested date. A leftover value such as `09/06/2026` after a `10/06/2026` apply is not success. Retry the visible row once. A second mismatch raises `AssertionError` with the shown combobox text and the requested date.

Escape is not success by itself. Success is the combobox text.

## Miss

If the target row is still absent after the list stops moving, raise `AssertionError` with the requested date and the rows then visible. Do not edit the golden date.

## Callers

| Caller | When |
|---|---|
| Screen 1 test | Golden `15/06/2025` before district |
| Screen 2 test | Golden `10/03/2026` after `open_screen_2` |
| Screen 3 test | Golden `10/06/2026` |
| `apply_block_filters` | Screens 4–7 when the block has a scalar `date` |
| Screen 7 test | Golden `10/06/2026` on a tab left at `09/06/2026` |

## Out of scope

- `Slicer.select` option lookup in `core/`
- Public inquiries, Hosen, population, and alerts date helpers
- Editing `data/reshuyot/db_sanity.yaml`

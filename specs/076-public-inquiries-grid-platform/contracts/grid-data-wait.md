# Contract: Grid data wait

Public inquiries page only. Screen 2 and Screen 4 share this wait. `core/` is not part of the contract.

## Signature

```text
_poll_grid_data(node, timeout_ms=4000) -> None
```

`node` is a Playwright `Locator` for the grid host or the Show-as-a-table export. The method returns nothing. Callers keep using the return value of `_read_grid`.

## Wait

The implementation calls `node.evaluate` with the current cell predicate.

The predicate is true when any of these has text:

- `[role='gridcell']`, `[role='cell']`, or `td` inside the host
- `.pivotTableCellWrap` inside `.mid-viewport` when that viewport is present

Each pass calls `evaluate` on `node` again. The method does not call `wait_for_function` on `node`. It does not keep an element handle for the next pass.

The loop ends when the predicate returns true or when `timeout_ms` elapses. The default remains 4000. A Playwright error on one pass does not end the loop early. When the budget ends, the method returns.

`AttributeError` is not an outcome of this method.

## Callers

| Caller | Node | After the wait |
|---|---|---|
| `_read_grid` | On-canvas grid host | Classify headers and data cells. A header-only body can still be empty. |
| `_read_via_show_as_table` | Export grid, or the host when no export grid exists | Read rows only when the later grid-state check finds data. |

## Out of scope

- `collect_virtualized_rows` and its animation-frame wait.
- `VisualTable.read_rows` and its data-cell expectation after Show as a table.
- `LOAD_TIMEOUT_MS` and `DEFAULT_TIMEOUT`.

# Contract: Feedback grid readiness

Public inquiries page only. Screen 4 feedback rows. `core/` is not part of the contract.

## Signature

```text
read_feedback_rows() -> list[dict]
```

The return shape stays a list of dictionaries keyed by the YAML field names. Blank cells stay `''`.

## Wait

The reader runs after the YAML range is active.

The host is the visible `visual-tableEx` that contains `שליחת הסקר`.

Readiness is a non-empty data cell on that host:

- `[role='gridcell']`, `[role='cell']`, or `td`
- `.pivotTableCellWrap` inside `.mid-viewport` when that viewport is present

The wait calls `evaluate` on the live host locator. It does not call `wait_for_function` on a `Locator`. A replaced host is resolved on the next pass.

The Screen 4 feedback budget is `self.timeout`. Headers alone are not ready.

## Failure

When the budget ends with headers and no data cell, and the caller is the Screen 4 feedback read, raise `AssertionError`. The message names:

- step: `read_feedback_rows`
- selector: the survey-sent `visual-tableEx` host
- active range: `read_date_range()`
- cause: header-only body after the YAML range

The method does not return `[]` for that header-only body.

## Callers

| Caller | After the wait |
|---|---|
| `test_hasbara_screen4_feedback_rows_match_golden` | `_assert_feedback_rows` against `feedback_investigation_table_data` |

## Out of scope

- `_wait_until_ready("screen_4")` stays on the survey-sent header.
- Screen 2 `_poll_grid_data` stays best-effort at 4000 ms.
- `collect_virtualized_rows` and `VisualTable.read_rows`.
- `LOAD_TIMEOUT_MS` and `DEFAULT_TIMEOUT` defaults in settings.

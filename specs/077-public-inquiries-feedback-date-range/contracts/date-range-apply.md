# Contract: Date-range apply

Public inquiries page only. `core/` is not part of the contract.

## Signatures

```text
apply_date_range(date_range: str) -> None
read_date_range() -> str
```

`date_range` is the YAML `dashboard_info.date_range` string. The current Screen 4 value is `01/10/2026 - 31/10/2026`. `read_date_range` returns `DD/MM/YYYY - DD/MM/YYYY` from the two live inputs, or `""` when they are locked.

## Apply

1. Normalize the argument to `DD/MM/YYYY - DD/MM/YYYY`. A different shape raises `ValueError`.
2. When `read_date_range()` already equals that string, settle the report and return.
3. When either input is hidden or disabled, click the visible period toggle once. The toggle is the action button labeled `כלל התאריכים` or `יום נוכחי`. Wait until both inputs are visible and enabled.
4. Fill start, commit with Enter, fill end, commit with Enter. Each fill resolves the visible enabled input again. A replaced node is not reused.
5. After settle, `read_date_range()` must equal the normalized YAML string. A mismatch retries the fill once with newly resolved inputs. A second mismatch raises `AssertionError` with the shown range and the YAML range.
6. `כלל התאריכים`, `יום נוכחי`, and a current-day pair such as `19/12/2026 - 19/12/2026` are unsuccessful applies.

A second toggle click is not part of recovery.

## Callers

| Caller | When |
|---|---|
| `_apply_screen` | After `open_screen`, for every public inquiries screen whose golden block has a date range |
| Screen 4 rows test | Asserts `read_date_range()` against the YAML range before `read_feedback_rows()` |
| Screen 1–4 filter tests | Already assert `read_date_range()` after `_apply_screen` |

## Out of scope

- `Slicer.select`
- Hosen, Authorities, population, and alerts date helpers
- Editing `data/hasbara/db_sanity.yaml`

# Data Model: Public Inquiries Feedback Date Range

No new stored entity. The golden file remains `data/hasbara/db_sanity.yaml`. This slice decides which live period is active and when the feedback grid is ready to read.

## YAML date range

| Field | Meaning |
|---|---|
| Path | `hasbara_dashboard.screen_4_feedback_investigation.dashboard_info.date_range` |
| Current value | `01/10/2026 - 31/10/2026` |
| Shape | `DD/MM/YYYY - DD/MM/YYYY` |
| Consumer | `_apply_screen` passes the string to `apply_date_range`. The rows test asserts `read_date_range()` against the same string. |

A missing range skips apply. A present range that the inputs do not show is a failed apply.

## Period control

| Field | Meaning |
|---|---|
| Toggle labels | `כלל התאריכים`, `יום נוכחי` |
| Start input | Visible enabled `input[aria-label^='תאריך התחלה']` or `Start date` |
| End input | Visible enabled `input[aria-label^='תאריך סיום']` or `End date` |
| Active range | `read_date_range()` when both inputs match `DD/MM/YYYY` |
| Default examples | Toggle still labeled `כלל התאריכים`, or inputs showing the current day such as `19/12/2026 - 19/12/2026` |

State of the period control:

1. **Locked** — inputs hidden or disabled. One toggle click unlocks them.
2. **Default** — inputs visible, values are not the YAML range. Fill start and end.
3. **Applied** — `read_date_range()` equals the YAML range. Feedback rows may be read.
4. **Rejected** — after fill and settle, the live range is still not the YAML range. Raise. Do not read rows.

A replaced input is resolved again before the next fill or value check.

## Feedback grid readiness

| Field | Meaning |
|---|---|
| Host | Visible `visual-tableEx` that contains `שליחת הסקר` |
| Navigation ready | Survey-sent header visible. Headers alone can be the default view. |
| Data ready | Non-empty `[role='gridcell']`, `[role='cell']`, `td`, or `.pivotTableCellWrap` on that host |
| Wait | Live-locator `evaluate` loop already used by `_poll_grid_data` |
| Budget after apply | `self.timeout` for the Screen 4 feedback read |
| Header-only after wait | Raise with step, selector, active range, and cause when golden rows exist |

## Feedback row

| Field | Meaning |
|---|---|
| `request_id` | Match key when the id is non-empty and unique |
| `phone_number` | Match key when `request_id` is blank or repeated |
| Other golden fields | Compared with `assert_value` after the row is found |

The compare stays `_assert_feedback_rows`. Extra UI rows do not fail. `ui=[]` is valid only when the golden list is empty.

## Relationships

- One Screen 4 open has one period control and one feedback host.
- One YAML range is applied to that period control.
- One applied range unlocks one data-ready wait on the feedback host.
- One data-ready host produces many feedback rows for the golden compare.

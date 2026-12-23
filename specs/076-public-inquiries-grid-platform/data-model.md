# Data Model: Public Inquiries Grid Wait and Platform Visual

No new stored entity. The golden file remains `data/hasbara/db_sanity.yaml`. This slice decides which live node is read.

## Grid paint wait

| Field | Meaning |
|---|---|
| Locator | The grid host or the Show-as-a-table export passed by the page. Re-resolved on every check. |
| Predicate | True when a visible data cell, `td`, or `.pivotTableCellWrap` inside `.mid-viewport` has text. |
| Budget | 4000 ms. Unchanged. |
| Result | Returns when the predicate is true, or when the budget ends. Does not raise for a header-only body. |

Used by Screen 2 investigation rows and Screen 4 feedback rows. Both call `_read_grid`, which calls this wait before it classifies the on-canvas grid.

## Chart host

| Field | Meaning |
|---|---|
| Requested aliases | Titles for one chart key. Platform aliases are `פילוח פלטפורמות` and `פלטפורמות`. |
| Displayed title | Heading, visual-title node, or accessible name from `displayed_title_text`. |
| Body text | Visible text of the candidate host. |
| Other titles | Chart titles from the other keys, length 8 or more, that are not aliases of the requested chart. |
| Text known | False when the body could not be read. That candidate is skipped. |
| Geometric | True when the candidate is the chart-sized visual directly under the requested title. |

Acceptance is pure. A Playwright locator is not part of the decision.

State of a candidate:

1. **Unread** — body text could not be read. Skip.
2. **Neighbor** — body contains another chart title, or the displayed title is another chart's title. Skip. The Screen 3 parent that contains `פילוח פלטפורמות` and `האם המידע שהתקבל סייע` is this state.
3. **Match** — displayed title equals a requested alias, or the candidate is the geometric chart under that title, and the body has no other chart title. This host is passed to `read_rows`.

When every candidate is Unread or Neighbor, selection raises. It does not fall back to the parent.

## Platform breakdown row

| Field | Meaning |
|---|---|
| `platform` | Category label from the platform visual. Golden values include `מוקד טלפוני`, `Whatsapp`, `Messenger`, `SMS`. |
| `count` | Display count from that row. |
| `percentage` | Display percent from that row when the table or the canvas has one. |

The message-reception row (`level`, `count`, `percentage` with `במידה רבה`, `במידה בינונית`, `במידה מועטה`) stays on `message_reception`. It is not a platform row.

## Relationships

- One chart key has many aliases and one selected host.
- One selected host is passed once to `read_rows`.
- `read_rows` returns many table rows. The page maps those rows onto platform breakdown rows.
- The grid paint wait does not produce rows. `_read_grid` reads rows after the wait returns.

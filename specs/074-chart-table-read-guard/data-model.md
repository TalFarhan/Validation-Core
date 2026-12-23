# Data Model: Chart Show-as-a-Table Read Guard

No persisted store. These are the values the read passes between the page and `VisualTable`. Golden YAML is an input the test already loads. This slice does not change its shape.

## Click target

The locator `read_rows` will right-click.

| Field | Rule |
|---|---|
| Locator | Caller-supplied. Hosen uses an `svg` or `canvas` inside the host, or the host when no plot qualifies. |
| Visible | Required before the click. |
| Box | `bounding_box()` with width > 0 and height > 0. |
| Containment | `target_within_bounds` against the intended visual, slack 8px. |

A hidden target, a missing box, or a box outside the visual has no click.

## Intended visual

The chart body the target must occupy.

| Field | Rule |
|---|---|
| Locator | `bounds` when the caller passes it. Otherwise the click target itself. |
| Hosen host | The marked chart host (`_host_has_plot` already requires a plot and rejects a page-sized group). |
| Fleet | `chart_section(chart_key)`, which is the visual that owns that title and excludes sibling charts. |

The Hebrew title is not a field on this object. The page uses it only to find the host.

## Show-as-table command

| Field | Rule |
|---|---|
| Labels | Exact `הצג כטבלה`, then exact `Show as a table`. |
| Roots | Report iframe, then the outer page. Unchanged. |
| Ready | Visible and enabled before the click. |
| Click result | The item is hidden, or Back to report is visible, or a data grid is visible. |

## Data grid

| Field | Rule |
|---|---|
| Roles | `grid`, `table`, or `treegrid`. |
| Present | Required before `_collect_rows`. |
| Data cell | The existing visible gridcell / cell / td wait, after Scroll down when the body is virtualized. |
| Rows | `list[dict[str, str]]`. Header text maps to cell text. An empty list is valid only after this grid check passes. |

## Read failure

Raised and logged together. Not stored on the chart dict.

| Field | Rule |
|---|---|
| name | Opaque caller string. Hosen passes `final_resilience_score` or `category_<index>`. |
| step | One of `right_click_target`, `context_menu`, `show_as_table_click`, `read_grid`. |
| target | Locator string, plus the box when one was read. Menu and grid steps also name the role selector that was queried. |
| cause | The original exception. Chained with `raise ... from cause`. |

## Chart block (Hosen, unchanged shape)

`read_screen_3_metrics` still returns `graphs.final_resilience_score` as:

| Field | Rule |
|---|---|
| title | Visible title line when the read succeeds. |
| legend | Geography line beside the chart, when present. |
| data | Date and score rows from the grid. |

When the section is not on screen, the block may be `title: ""`, `legend: ""`, `data: []`. When the section is on screen and the read fails, this block is not returned. The read failure propagates instead.

## State

```text
target checked
  -> menu open and item actionable
    -> item clicked and outcome seen
      -> grid in the DOM
        -> rows collected
```

Any arrow that fails becomes a read failure and stops the chain. Cleanup may press Escape when the table did not open. Cleanup does not clear the failure.

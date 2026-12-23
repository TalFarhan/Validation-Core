# Contract: Interaction guard

Layer 2 visual open, plus the Hosen date commit. Report titles and date labels stay on the caller.

## Signature

```text
read_rows(container, *, name="visual", bounds=None) -> list[dict[str, str]]
click_point_action(kind: str, hit: str) -> "click" | "overlay" | "reject"
```

`bounds` omitted means `container` is the intended visual. `read_rows` does not take a load-budget argument. Its timeout stays the action budget.

## Hit decision

`click_point_action` is pure. It does not call Playwright.

| Probe | Action |
|---|---|
| `kind=clear` | `click` |
| `kind=covered` and `hit` contains `tooltip-overlay` | `overlay` |
| `kind=child` | `reject` |
| `kind=outside` or `kind=none` | `reject` |
| Any other cover | `reject` |

## Steps

The reader performs these in order. It does not start a later step after an earlier one fails.

| Step | Inspect | Pass | Fail |
|---|---|---|---|
| `right_click_target` | Target visible and inside bounds. Each sample is inside that box. | Unforced right-click on `click`. In-bounds overlay may be dismissed and reprobed, then right-clicked, `force=True` allowed only for that overlay point. | No click on `reject`. No document scan. |
| `context_menu` | Visible menu contains exact `הצג כטבלה` or exact `Show as a table`, visible and enabled | Item may be clicked | No click on the item. Message includes the hit label. |
| `show_as_table_click` | That item | Item hides, or Back to report is visible, or a data grid is visible | Do not collect rows |
| `read_grid` | Attached visible `grid`, `table`, or `treegrid` | `_collect_rows` runs. One detach re-resolves inside the action budget. | Second detach raises. Do not return `[]`. |

## Hosen target

The page passes an `svg` or `canvas` from the chart host, or the host body when that host is visible and already contains a plot. The plot box is inside the host, overlaps the title horizontally, and sits below the title. The page does not query the document for plots.

## Hosen date commit

```text
resolve textbox -> click -> fill -> Enter
on TimeoutError or detached node: resolve once more -> Enter on the new node
assert the value on a newly resolved textbox
```

Enter uses the action budget. A visible textbox whose value does not match raises with the label, the shown value, and the cause. It does not return `""`.

## Visible chart

When the chart title is on screen, a failed target, menu, click, or grid read propagates. The page does not return `title: ""` for that chart. When the title is not on screen, the absent-section object is unchanged.

## Success

Return value is the header-to-cell rows `read_rows` already builds. A grid that passed `read_grid` and contains no data rows returns `[]`.

## Failure

Log at ERROR with the logger for `core.components.visual_table`:

```text
step=<step> name=<name> target=<locator or selector> cause=<error>
```

Then raise:

```text
AssertionError("<name>: <step> failed; target=<target>; cause=<cause>")
```

The original error is chained. Cleanup after a failed open does not replace this error.

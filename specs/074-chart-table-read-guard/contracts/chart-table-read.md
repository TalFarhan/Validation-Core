# Contract: `VisualTable.read_rows`

Layer 2 chart and visual table open. Report titles stay on the caller.

## Signature

```text
read_rows(container, *, name="visual", bounds=None) -> list[dict[str, str]]
```

`bounds` omitted means `container` is the intended visual. Existing keyword `name` stays. Positional `container` stays.

## Steps

The reader performs these in order. It does not start a later step after an earlier one fails.

| Step | Inspect | Pass | Fail |
|---|---|---|---|
| `right_click_target` | Target visibility and bounding box; `target_within_bounds` against `bounds` or the target, slack 8px | Unforced `click(button="right")` | No click |
| `context_menu` | Visible `role=menu`, or a visible exact menuitem / text node `הצג כטבלה` or `Show as a table` | Item is visible and enabled | No click on the item |
| `show_as_table_click` | That item, clicked without `force` | Item hides, or `חזרה לדוח` / `Back to report` is visible, or a data grid is visible | Do not collect rows |
| `read_grid` | `role=grid`, `role=table`, `role=treegrid`, then the existing data-cell wait and Scroll down | `_collect_rows` runs | Do not return `[]` for this miss |

## Success

Return value is the header-to-cell rows `read_rows` already builds. A grid that passed `read_grid` and contains no data rows returns `[]`.

## Failure

Log at ERROR with the logger for `core.components.visual_table`:

```text
step=<step> name=<name> target=<locator or selector> cause=<error>
```

Include the bounding box on `right_click_target` when Playwright returned one.

Then raise:

```text
AssertionError: <format_read_failure(name, step, target, cause)>
```

chained from the underlying error. The message includes the step name, the target or selector string, and the cause text. The reader does not return `""` or `[]` for this failure.

`format_read_failure` and `target_within_bounds` are pure. They do not import a report page or a golden file.

## Hosen chart call

`_read_chart` calls:

```text
read_rows(target, name=name, bounds=host)
```

`target` is an `svg` or `canvas` whose box lies inside `host`, or `host` when it is visible and already passes `_host_has_plot`. The plot query is rooted at the host. A visible `final_resilience_score` that fails this call raises the read failure. It does not produce `title: ""`.

## Out of scope

- Golden YAML edits.
- A third menu label.
- Pages that catch `AssertionError` and return an empty list.
- `core/portal` navigation.

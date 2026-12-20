# Contract: Platform visual selection

Public inquiries page. The table reader and the title reader stay in Layer 2 and keep their current signatures.

## Signature

```text
chart_host_matches(
    own_title,
    requested_aliases,
    body_text,
    other_titles,
    *,
    text_known,
    geometric,
) -> bool
```

Pure. No Playwright object.

`displayed_title_text(container)` supplies `own_title`. The page supplies the aliases for the chart key. For `platforms_breakdown` those aliases are `פילוח פלטפורמות` and `פלטפורמות`.

## Decision

| Candidate | Result |
|---|---|
| `text_known` is false | `False` |
| Body contains another chart title (length 8 or more, not a requested alias) | `False` |
| Displayed title equals another chart's title | `False` |
| Displayed title equals a requested alias, and the body has no other chart title | `True` |
| Displayed title is empty, `geometric` is true, and the body has no other chart title | `True` |
| Displayed title is empty, the body contains the longest requested alias, and it has no other chart title | `True` |

Whitespace is collapsed before comparison. A requested alias that is only a substring of another chart's title does not accept that other chart.

The Screen 3 parent whose body contains `פילוח פלטפורמות` and `האם המידע שהתקבל סייע` is `False`.

## Selection

`_chart_visual_container` walks the existing host candidates, including the chart under a detached title. It keeps the smallest matching chart-sized host. A candidate that does not match is skipped. The method does not return the original ancestor after a failed match.

When no candidate matches, the page raises `AssertionError` and includes the requested title. That error is the missing-chart path `_read_category_chart` already turns into an empty list when the title is on screen and no host qualifies. A title that is not on screen still returns an empty list before selection.

The accepted container is passed to:

```text
read_rows(container, *, name=<requested title>, bounds=None)
```

`read_rows` is not given a new parameter. Rows are still mapped with the existing platform header aliases (`פלטפורמה`, `מדיה`, `ערוץ`, `Platform`).

## Out of scope

- `Chart._container` and `Chart.read`.
- The `clearCatcher` / `tooltip-overlay` rule in `VisualTable`.
- Golden values in `data/hasbara/db_sanity.yaml`.

# Contract: Rescue screen reader

**Page**: `pages/rescue_capabilities/page.py` (`RescueCapabilitiesPage`)  
**Caller**: `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py`

The page subclasses `ReportShell`. `DASHBOARD_SEARCH_TERM` stays
`כשירויות חילוץ במרחב האזרחי`. `_report_ready_locator` stays that title
inside the report iframe. `navigate` is not overridden.

The page does not read `data/rescue/db_sanity.yaml`.

Waits use the page timeout and the existing visual-load timeout. This
path does not call `wait_for_timeout`, `sleep`, or `networkidle`.

## Methods

### `wait_for_dashboard_idle()`

Returns when visible spinners and skeletons in the report iframe are
gone, using the existing visual-load timeout. No fixed sleep.

### `apply_screen_filters(screen: dict) -> None`

For each entry in `screen["filters"]`, in mapping order:

- `value is None`: leave that slicer as it is.
- otherwise: select `value` in the sandbox `ul.TokensContainer`
  identified by `label`. Both strings are the arguments from the
  block. The page does not embed them.

Selection copies `pages/hosen_status/page.py` `_select_smart_filter`
and `pages/authorities_status/page.py` `_select_sandbox`. No icon,
svg, chevron, parent click, or coordinate probe.

1. In a sandbox frame, find `input[placeholder]` using
   `_quote_variants(label)`. The shell is
   `ancestor::ul[contains(@class, 'TokensContainer')]`. If the input
   is absent, use the `ul.TokensContainer` whose visible text contains
   `label`.
2. Accept that shell only when its bounding box is one field:
   `width <= 450` and `height <= 80`. A missing box is rejected. A
   taller box is the filter column. Do not click it, and do not click
   its parent. Prefer the input's ancestor when it passes the guard.
   Otherwise use the first single-field shell whose text contains
   `label`. If none matches, fail with `stage=input` and do not click.
3. If the shell text already contains `value` (`_contains_value`),
   continue to the next filter.
4. Click that shell. Then force-click `shell.locator("input").first`.
   The `ul` intercepts an ordinary click. If that input is absent
   after the shell click, press Escape and fail with `stage=input`.
   `fill` the input with `value` (`force=True`) and press Enter.
   `fill` is the search, and it runs after the shell click.
5. If the shell text still does not contain `value`, look for a
   visible `li` whose text equals `value`
   (`li` + exact text, visible), as `_select_sandbox` does. If no
   matching visible `li` exists, press Escape and fail with
   `stage=option`, including the clicked shell box as
   `x,y,width,height`. Otherwise click that `li`. A popup opened
   while this shell has no active input is not a valid list.
6. Press Escape, call `wait_for_dashboard_idle`, and require the
   shell text to contain `value` before the next filter. If it still
   lacks `value`, fail with `stage=chip`.

Clicks stay inside the accepted shell's `<=450` by `<=80` box.

`Slicer.select` is not called. A miss keeps the current `_filter_error`
text:

`dashboard.filters.<id>: expected=<value> actual=missing stage=<input|option|chip> label=<label>`

`expected` and `label` stay `repr`. `stage=option` appends the clicked
shell box. `stage=input` means no single-field shell, or no inner
input after the shell click. `stage=option` means Enter did not apply
the chip and no matching visible `li` was found. `stage=chip` means
the matching `li` was clicked, or Enter had applied the chip, and the
shell text still lacks `value`.

### `read_screen(screen: dict, section: str) -> dict`

`section` is `summary_cards`, `tabs.<tab_key>`, or
`event_breakdown.<graph_key>`.

- `summary_cards`: read each golden card key through `KPI`.
- `tabs.<key>`: click `label`, then read the measures, the chart
  through `Chart`, and the table through `VisualTable` when
  `has_table` is true. The returned table uses `rows` plus UI
  `drilldown` and `total` nodes. It does not echo `kind`, `parts`, or
  `join`.
- `event_breakdown.<key>`: read `year`, `legend`, `percentage`, and
  `representation_table`.

Returned keys match the golden section. Captions used to find a visual
come from the block that was passed in (`title`, `label`, and card
keys). The page does not keep a second copy of the expected numbers.

## Test order

1. `navigate`.
2. `apply_screen_filters` for the screen under test.
3. `read_screen` for the parametrized section.
4. Hand both trees to the comparer with context
   `{screen, tab, filters}`.

Filter application happens once per screen. A `-k` run that selects
one tab still applies that screen's filters first.

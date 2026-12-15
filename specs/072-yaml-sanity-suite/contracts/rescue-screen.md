# Contract: Rescue screen reader

**Page**: `pages/rescue_capabilities/page.py` (`RescueCapabilitiesPage`)  
**Caller**: `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py`

The page subclasses `ReportShell`. `DASHBOARD_SEARCH_TERM` stays
`כשירויות חילוץ במרחב האזרחי`. `_report_ready_locator` stays that title
inside the report iframe. `navigate` is not overridden.

The page does not read `data/rescue/db_sanity.yaml`.

## Methods

### `wait_for_dashboard_idle()`

Returns when visible spinners and skeletons in the report iframe are
gone, using the existing visual-load timeout. No fixed sleep.

### `apply_screen_filters(screen: dict) -> None`

For each entry in `screen["filters"]`:

- `value is None`: leave that slicer as it is.
- otherwise: build a `Slicer` from `core.components.slicer` with
  `SlicerDefinition(id=key, role_name=label, kind="dropdown")` and
  select `value`. The settle hook calls `wait_for_dashboard_idle`.

A slicer that is not visible raises with the filter path
`dashboard.<screen>.filters.<id>` and `actual=missing`.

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

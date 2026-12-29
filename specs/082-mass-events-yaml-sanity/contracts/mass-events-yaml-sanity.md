# Contract: Mass Events Dashboard YAML Sanity

**Feature**: `082-mass-events-yaml-sanity` | **Date**: 2026-12-23

Other dashboards, `core/portal`, and `core/components` stay unchanged.
Root `conftest.py` stays. Spec 081 stays. The Mass Events smoke module
stays a freshness check.

Spelling: golden file `data/mass_events/dashboard_mass_events.yaml`,
page `pages/mass_events/page.py`, suite
`tests/sanity/mass_events_dashboard/`.

## Golden file

No edit. `yaml.safe_load` already returns `dashboard`. A failed read
does not write the file.

## Page

`pages/mass_events/page.py`

Class `MassEventsPage` inherits `ReportShell`. Existing surface:

| Rule | Value |
|------|--------|
| `DASHBOARD_SEARCH_TERM` | `תמ"צ אירועים המוניים` (`צ`) |
| `_report_ready_locator()` | iframe exact text of that search term |
| Open | inherited `navigate` |
| Freshness | inherited `verify_freshness()` |
| Secondary auth | `bypass_secondary_auth` |

Required repair: `self.url` is indented inside `__init__`.

The page does not load the YAML. Methods below take strings and
mappings from the loaded block.

### `open_screen(self, title: str) -> None`

Open the report page named by `title`. Wait until that title is
visible. Do not treat the title as a KPI.

### `wait_for_screen_idle(self, title: str) -> None`

If a visible spinner matches `[class*='spinner'], [aria-busy='true']`,
wait until it is hidden. Then require the screen title to be visible.
No `sleep`, no `wait_for_timeout`, no `networkidle`.

### `apply_screen_filters(self, block: dict) -> None`

1. Apply `block["date"]` when present.
2. Walk `block["filters"]` in key order.
3. A list is one selection per item, in order.
4. `participants_min` and `participants_max` set the range.
5. After every selection, wait for idle.
6. Do not click reset. Do not treat all-items labels as skips.
7. Resolve each YAML key to a control through a map on this page.

### `read_screen(self, block: dict) -> dict`

Return one mapping in the shape of the screen block. Do not compare.
Read filters back from the controls. Read KPIs, category labels,
descriptions, counts, `visible_rows_count` when present, and listed
rows. Truncated golden strings are matched later by the helper.

### `read_notice(self) -> str`

Painted notice text.

### `read_map_legend(self) -> dict`

Painted legend labels. If a marker cannot be queried, return the text
and leave the marker absent so the helper can mark that check
`Blocked`.

## Fixture

`tests/sanity/mass_events_dashboard/conftest.py`

```python
from pages.mass_events.page import MassEventsPage
from tests.helpers.dashboard_fixture import bind_dashboard

dashboard = bind_dashboard(MassEventsPage)
```

## Tests

Each screen test, inside `validation_step`:

1. `dashboard.navigate()` if the fixture has not already opened the
   report.
2. `open_screen(block["title"])`.
3. `apply_screen_filters(block)`.
4. `wait_for_screen_idle(block["title"])`.
5. `read_screen(block)`.
6. Compare to the golden screen.
7. Run derived rules on the reading.
8. On Screen 1, also compare notice and legend.

Docstring sections: Objective, Preconditions, Test Steps, Expected
Result. No locator, number, or Hebrew literal in the test body.

## Compare

- Integers match grouped digits.
- Strings match after bidi strip and quote fold.
- Golden `...` matches a painted prefix.
- `null` is skipped.
- Extra UI rows on a non-empty golden list do not fail.
- A missing golden row fails.
- A category `count` of `0` with a painted data row fails.
- Failure text: `<yaml path>: ui=... golden=...`
- Missing visible anchor: `<yaml path>: העוגן לא נמצא ולכן הבלוק לא נבדק`

## Classification

A live mismatch is classified in the run notes:

1. App/UI Bug — painted value disagrees with the snapshot, or a control
   is missing.
2. Source Data Anomaly — painted value matches the snapshot and the
   snapshot itself breaks a derived rule (the Screen 2 time inversion
   is the current example).
3. Display/UX Limitation — truncation, pagination, or an unqueryable
   map marker.

## Out of scope

- Rewriting golden leaves from a live dump.
- Inventing the 83 unlisted Screen 1 rows.
- Filter values that are not in the YAML.
- Warehouse SQL.
- Editing the smoke test.

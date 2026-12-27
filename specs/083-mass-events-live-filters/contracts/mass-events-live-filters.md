# Contract: Mass Events Live Filter Sanity

**Feature**: `083-mass-events-live-filters` | **Date**: 2026-12-27

Other dashboards, `core/portal`, and `core/components` stay unchanged.
Root `conftest.py` stays. Spec 082 stays. The Mass Events smoke module
stays a freshness check.

Spelling: configuration file `data/mass_events/dashboard_mass_events.yaml`,
page `pages/mass_events/page.py`, suite
`tests/sanity/mass_events_dashboard/`.

## Configuration file

Edit allowed. Keep required keys. Replace live counts with `null`.
Keep titles, labels, descriptions, filters, and participant bounds.
Do not store `90`, `7`, or Screen 2 event count `1` as expected
values. A failed read does not write live numbers back into the file.

`date` is a dynamic token (`today`) or `null` on the default path.
A specific `DD.MM.YYYY` value is used only when a check names that
day.

## Page

`pages/mass_events/page.py`

Class `MassEventsPage` inherits `ReportShell`. Existing surface stays:
`DASHBOARD_SEARCH_TERM`, `navigate`, `verify_freshness`, ArcGIS bypass,
`open_screen`, `wait_for_screen_idle`, `read_screen`.

The page does not load the YAML.

### Date selection

`apply_screen_filters` MUST NOT send the date through
`_select_dropdown` exact-string search.

Default path:

1. Read the painted date control.
2. If the block date is `today`, `null`, or already matches the
   painted current start date, leave the control unchanged.
3. Record the painted value.

Explicit day path:

1. Parse `DD.MM.YYYY` from the requested value, ignoring a trailing
   `ומעלה` if present.
2. Open `בחר תאריך התחלה`.
3. If the open calendar month is not the target month, navigate.
4. Click the cell whose accessible name matches
   `יום <weekday>, <day> ב<month> <year>`.
5. Confirm the calendar is closed.
6. Confirm the displayed value contains that day.
7. Wait until idle.

A miss raises. It does not fall back to searching for
`23.12.2026 ומעלה`.

### Filter apply order

1. Settle date as above.
2. Allow an unfiltered read across all instruction areas.
3. Apply `filters` in YAML key order. `guidance_area` `אילת` is a
   real selection.
4. After Eilat, wait until idle.
5. Read `guidance_area` back and require `אילת`.

The page may keep `apply_screen_filters(block)` as the full path and
add a date-only or filters-only entry so tests can capture the
unfiltered reading. Tests still call page methods only.

### `read_screen(self, block: dict) -> dict`

Return the live reading in the screen-block shape for the keys that
remain. Include summary counts because those keys stay in the YAML.
Include `visible_rows_count` when that key remains on the group.
Do not compare.

## Fixture

`tests/sanity/mass_events_dashboard/conftest.py` stays
`bind_dashboard(MassEventsPage)`.

## Tests

Each screen test, inside `validation_step`:

1. `dashboard.navigate()`.
2. `open_screen(block["title"])`.
3. Settle the default current date. Record the painted date.
4. Read the unfiltered screen.
5. Apply YAML filters, including `אילת`.
6. Wait until idle. Confirm `אילת`.
7. Read the filtered screen.
8. Assert filter effect, card consistency, and visible-row rules.
9. If the calendar mapper can select an earlier day, assert the
   earlier-range count is `>=` the later-range count.
10. On Screen 1, also compare notice and legend static text.

Docstring sections: Objective, Preconditions, Test Steps, Expected
Result. No locator and no hardcoded live count in the test body.
The Eilat label may be read from the YAML filter list.

## Compare

- Static strings match after bidi strip and quote fold.
- `null` live leaves are skipped by exact compare.
- Integers from the UI must parse. They are not matched to YAML
  snapshot numbers.
- Failure text for a broken rule names the screen path and the two
  live values.
- Missing visible anchor: `<yaml path>: העוגן לא נמצא ולכן הבלוק לא נבדק`

## Out of scope

- Dashboard title `תמ"ץ` / `תמ"צ`.
- `אלי"ן` / `איל"ן`.
- Missing space in `"פעילות מלאה /שגרה"`.
- Reversed start/end times.
- Map legend colors.
- Smoke test.
- Warehouse SQL.
- Dashboard UI code.
- Mocking the live test.

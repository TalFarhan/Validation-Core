# Contract: Screen 2 YAML Repair and Remaining Readers

**Feature**: `056-screen2-yaml-coverage` | **Date**: 2026-12-03

Screen 1, smoke, other dashboards, `core/`, root `conftest.py`, Hosen, and the coverage catalog stay unchanged. Specs `054-authorities-screen2-sanity` and `055-reportportal-launch-enrichment` stay unchanged. The git checkout stays `054-authorities-screen2-sanity`.

## Golden file

`data/reshuyot/db_sanity.yaml`

`yaml.safe_load` MUST return a document. Under `dashboard.screen_2_service_targets`:

| Key | Required shape after repair |
|-----|-----------------------------|
| `grade_trends` | `null`. Its indent relative to the sibling `data` list is not changed. |
| `data` | The existing list of `{date, scores}` through 23/06/2025. Same values. |
| `final_grade_trend` | Mapping. Child `data` is the list of `{English_Date, ציון_רשותי}` rows from 14/06/2025 through 27/06/2025. The 23/06/2025 row still has `selected: true`. The 27/06/2025 score is still the string `ללא ציון`. |
| `table_data` | List under this block. Current row identity `מחוז: מחוז דרום`. Column `סניטצייה` is unchanged. |

Indent target, matching the `service_targets` list style already in the file:

```yaml
    final_grade_trend:
      data:
      - English_Date: "14/06/2025"
        ציון_רשותי: 93
    table_data:
    - מחוז: "מחוז דרום"
      ציון סופי: 94
```

No other key in the file moves.

## Page

`pages/authorities_status/page.py` class `AuthoritiesStatusPage`.

Unchanged public behavior:

| Method | Contract that stays |
|--------|---------------------|
| `open_screen_2(title)` | Navigation target only. Does not assert `title`. |
| `select_screen_2_filter(slicer_id, value)` | Date, district, sub-district. Does not clear prior labels. |
| `wait_for_screen_2_idle()` | Spinner hidden, Screen 2 ready locator visible. No `sleep`, `wait_for_timeout`, or `networkidle`. |
| Screen 1 methods | `select_screen_1_filter`, `wait_for_screen_1_idle`, `read_screen_1_metrics`, `section_anchor_visible` |

### `screen_2_section_visible(self, section: str) -> bool`

Existing branches stay. Add:

- `final_grade_trend`: true when that visual's heading or a host distinct from `מגמת ציון מחוזי` and `יעדי השירות` is visible.
- `table_data`: true when that visual's heading is visible, or a visible grid/matrix has a `מחוז` column and a `ציון סופי` column.
- `title` and `grade_trends`: still false.
- A locator error returns false and does not raise.
- No golden number, date, or authority name is embedded.

Headings copied from the live report go in `_SCREEN_2_SECTION_LABELS`. Column roles may be used to tell hosts apart. They are not golden metric values.

### `read_screen_2_metrics(self) -> dict`

Still returns `date`, `filters`, `sector_profile`, `protection_data`, `service_targets`, `grade_trends` (`None`), and `data`.

Also returns:

- `final_grade_trend`: `{"data": [row, ...]}`. Each row has `English_Date` (`DD/MM/YYYY` from the export) and `ציון_רשותי` (display text, including `ללא ציון`). At most one row has `selected: True`, taken from the chart's selected or emphasized point. Read that signal before `VisualTable.read_rows` if the table view clears it. Do not use the slicer date. Do not hardcode `23/06/2025`.
- `table_data`: list of dicts keyed by `מחוז`. Other keys are the displayed headers, including `סניטצייה` when that is the header. Prefer a visible grid. Otherwise `VisualTable.read_rows` on that host.

`VisualTable` is constructed the same way as `_read_grade_trends`: `VisualTable(self.page, self._report_frame(), timeout_ms=self.timeout)`. The page does not edit `core/components/visual_table.py`. Host markup attributes are removed in a `finally` block, as the trend reader already does.

Empty host: return `{"data": []}` for the series and `[]` for the table. A visible anchor plus an empty read fails in the test.

### Optional toggle

Add a page method only if the live Screen 2 page hides one of the visuals behind a tab or a view control. The method clicks that visible control and calls `wait_for_screen_2_idle`. The test calls it after filters and before the read. Show-as-a-table is not this method; it stays inside `VisualTable.read_rows`.

## Test

`tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`

Keep `test_authorities_screen2_matches_golden`, the fixture, the marker, the load path, the apply order, and the `ui=` / `golden=` message template.

`_row_identity` order:

1. `name` when the first golden object has it (`service_targets`)
2. `date` when it has it (sibling `data`)
3. `English_Date` when it has it (`final_grade_trend.data`)
4. `מחוז` when it has it (`table_data`)
5. else `title`

After the walk, for each of `final_grade_trend` and `table_data`, if that key is in the golden block and not in `checked`:

```text
AssertionError: dashboard.screen_2_service_targets.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק
```

No other assertion copy changes. The test does not import Screen 1 or Hosen. The test body does not add locators.

## Checks

1. `yaml.safe_load` of `data/reshuyot/db_sanity.yaml` succeeds. `grade_trends is None`. `data[0]` has `date` and `scores`. `final_grade_trend["data"][0]` has `English_Date` and `ציון_רשותי`. `table_data[0]["מחוז"]` is `מחוז דרום`.
2. `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v` passes, and both new keys are in `checked`.

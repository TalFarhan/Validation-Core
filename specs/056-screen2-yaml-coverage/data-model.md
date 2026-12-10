# Data Model: Screen 2 Golden YAML Repair and Remaining Readers

**Feature**: `056-screen2-yaml-coverage` | **Date**: 2026-12-03

Source file: `data/reshuyot/db_sanity.yaml`. The Screen 2 test loads `dashboard.screen_2_service_targets` only. The page does not load this file.

## Loaded document

```text
dashboard.screen_2_service_targets
  title: str                          # navigation only; anchor false
  date: str                           # applied, then read back
  filters
    district: str
    sub_district: str
  sector_profile: mapping             # unchanged
  protection_data: mapping            # unchanged
  service_targets: list[{name, score}]
  grade_trends: null                  # indent preserved; anchor false
  data: list[{date, scores}]          # sibling of grade_trends; unchanged values
  final_grade_trend
    data: list[FinalGradePoint]
  table_data: list[DistrictScoreRow]
```

`grade_trends` and `data` stay siblings. `final_grade_trend.data` is a different list. A loader that still sees two sibling `data` keys is the unrepaired file.

## FinalGradePoint

| Field | Type | Rule |
|-------|------|------|
| `English_Date` | string `DD/MM/YYYY` | Row identity. Not renamed to `date`. |
| `ציון_רשותי` | int or string | Integers stay unquoted numbers in YAML. `ללא ציון` stays a string. The reader may return display text; the walk parses integers and floats. |
| `selected` | bool, optional | Present and `true` only on the 23/06/2025 golden row. The reader sets it only from the UI selection signal, on at most one row. |

The series runs 14/06/2025 through 27/06/2025. Those dates and scores are not copied into Python.

## DistrictScoreRow

Identity field: `מחוז`.

Other fields are the golden columns, compared by exact key. The sanitation column is `סניטצייה` in this list. The trend `scores` map uses `סניטציה`. The repair does not rename either. The current file has one row, `מחוז דרום`. Extra UI rows are ignored. A later golden row with another `מחוז` matches on that field.

Score columns on the current row: `ציון סופי`, `מידע והנחיות`, `הגנה`, `חוק וסדר`, `חילוץ והצלה`, `חינוך ורווחה`, `מחסה הולם`, `סניטצייה`, `תשלומים`, `שירותי דת`, `קבלת החלטות`, `פגיעה בסביבה`, `שירותי רפואה`, `תנועה ותחבורה`, `אספקת מים ומזון`.

## Reader dict

`read_screen_2_metrics()` returns:

| Key | Value |
|-----|--------|
| `date` | selected Screen 2 date label |
| `filters` | `district` string, `sub_district` string |
| `sector_profile` | existing six fields |
| `protection_data` | existing four shelter blocks |
| `service_targets` | `{name, score}` rows |
| `grade_trends` | `None` |
| `data` | `{date, scores}` rows from the municipal trend visual |
| `final_grade_trend` | `{"data": [FinalGradePoint, ...]}` |
| `table_data` | `[DistrictScoreRow, ...]` |

`title` is not returned.

## Compare rules

Unchanged from the Screen 2 test except row identity and the not-skipped check:

| Golden shape | Rule |
|--------------|------|
| mapping | Every golden key must be present. Empty actual fails when the golden mapping has entries. |
| list of objects | Match on `name`, else `date`, else `English_Date`, else `מחוז`, else `title`. Extra UI rows are ignored. |
| int | Parse grouped digits from the display text. |
| float | Parse the displayed number. |
| bool | `actual is expected`. |
| string | Equal after bidi marks are stripped. |
| `null` | `grade_trends` has no anchor, so it is not compared. |

`final_grade_trend` and `table_data` are in the golden block. If either anchor is false, the test raises rather than skipping that key. Any other missing anchor still skips. If every checked block were skipped, `pytest.skip` still applies.

Failure text stays `<yaml path>: ui=... golden=...`, except the not-skipped failure:

`dashboard.screen_2_service_targets.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק`

## Anchors

| Section | Visible when |
|---------|----------------|
| `date`, `filters`, `sector_profile`, `protection_data`, `service_targets`, `data` | Unchanged from feature 054 |
| `final_grade_trend` | Its heading is visible, or its host is a chart distinct from `מגמת ציון מחוזי` and `יעדי השירות` |
| `table_data` | Its heading is visible, or a grid/matrix with `מחוז` and `ציון סופי` is visible |
| `title`, `grade_trends`, anything else | false |

## State

There is no new persisted state. Selection of the final-grade point is read once per `read_screen_2_metrics()` call and not stored on the page. A tab toggle, if a live run requires one, is a click followed by `wait_for_screen_2_idle` and does not change slicer definitions.

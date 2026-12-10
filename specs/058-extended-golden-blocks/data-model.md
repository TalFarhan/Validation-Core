# Data Model: Extended Golden Block Validation

**Feature**: `058-extended-golden-blocks` | **Date**: 2026-12-07

Source file: `data/reshuyot/db_sanity.yaml`. The Screen 2 test loads `dashboard.screen_2_service_targets` only. The page does not load this file. Values below the two added keys may be replaced from the live read. Every other key keeps the value already on disk.

## Loaded document

```text
dashboard.screen_2_service_targets
  title: str                          # unchanged; navigation only
  date: str                           # unchanged; applied, not rewritten
  filters
    district: str                     # unchanged; applied, not rewritten
    sub_district: str                 # unchanged; applied, not rewritten
  sector_profile: mapping             # unchanged
  protection_data: mapping            # unchanged
  service_targets: list[{name, score}]  # unchanged; indent reference
  grade_trends: null                  # unchanged
  data: list[{date, scores}]          # sibling of grade_trends; unchanged values
  final_grade_trend
    data: list[FinalGradePoint]       # added path; values may change
  table_data: list[DistrictScoreRow]  # added path; values may change
```

`final_grade_trend.data` and the sibling `data` list are different keys. A load that shows one `data` list whose rows have `English_Date` and no `scores` means the sibling list was overwritten. That load fails the parse gate.

## FinalGradePoint

| Field | Type | Rule |
|-------|------|------|
| `English_Date` | string | Row identity. The test already selects this key when `date` is absent. It stays even when other fields are dropped. The reader maps the export's date cell onto this key. Do not rename it to `date`. |
| other fields | int, float, or string | Only columns the corrected read returns. One key per line. A fractional display is a YAML float. A whole number is an int. Non-numeric text stays a string. |

The current file has no `selected` key. Add `selected` only when the corrected read returns it for that row. Do not copy a date or a score from this document into Python.

## DistrictScoreRow

| Field | Type | Rule |
|-------|------|------|
| `מחוז` | string | Row identity. The test already selects this key when `name`, `date`, and `English_Date` are absent. It stays. |
| other fields | int, float, or string | Header text the corrected export returns, one key per line. A field the export does not return is removed. A visible column the reader dropped is restored in the reader first, then written here from that read. |

Extra UI rows stay ignored by the existing walk. This slice does not add a golden row the read did not return, and it does not delete the identity key to make a short read pass.

## Reader dict

`read_screen_2_metrics()` returns the keys it already returns. For this slice the two that must agree with the golden extension are:

| Key | Value |
|-----|--------|
| `final_grade_trend` | `{"data": [FinalGradePoint, ...]}` |
| `table_data` | `[DistrictScoreRow, ...]` |

A reader fix may change how those two values are mapped. It does not change the public method's name, and it does not stop returning the unchanged keys the test already walks. The page still does not embed a golden date, filter label, or expected number.

## Indent

Lists in this block put the sequence dash in the same column as the parent key and put each field on its own line, two spaces past the dash. `table_data` follows that. `final_grade_trend.data` follows it under the nested `data` key. Value edits keep that shape. A dumper rewrite of the file is not a valid edit.

## State of a path

| State | Meaning |
|-------|---------|
| Unchanged | Not in the value diff. Frozen for this slice. |
| Added | Present only on the working-tree side of the diff. Eligible for a value update from the live read. |
| Value-edited | Same path, different scalar. Eligible for a value update. A newline-only repair of an existing scalar is not this state. |
| Dropped field | A non-identity golden field the export does not return. Removed from the added row. |
| Reader defect | A visible column dropped, shifted, or truncated by the reader. Fixed on the page before the golden value is copied. |

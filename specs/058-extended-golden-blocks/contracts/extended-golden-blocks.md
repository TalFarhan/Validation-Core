# Contract: Extended Golden Block Validation

**Feature**: `058-extended-golden-blocks` | **Date**: 2026-12-07

Screen 1, other dashboards, `core/`, root `conftest.py`, and specs 054, 056, and 057 stay unchanged. The git checkout stays `054-authorities-screen2-sanity`. The Screen 2 test module is not rewritten.

## Diff inventory

`data/reshuyot/db_sanity.yaml`

Before any value edit, list every added or value-edited key path from `git diff`. The current extension is under `dashboard.screen_2_service_targets`:

| Path | Diff state on 2026-12-07 |
|------|--------------------------|
| `final_grade_trend` | Added mapping. Child `data` is the series. |
| `final_grade_trend.data[]` | Added rows. Identity field `English_Date`. |
| `table_data` | Added list. Identity field `מחוז`. |

A trailing newline on the last sibling `scores` scalar is not a value edit. If the diff at implementation time has moved, the diff wins and this table is refreshed. Paths absent from the diff are frozen.

## Parse

`yaml.safe_load` of `data/reshuyot/db_sanity.yaml` succeeds both before the live run and after the golden edit.

Under `dashboard.screen_2_service_targets`:

- `grade_trends is None`.
- `data` is a non-empty list and `data[0]` has `date` and `scores`.
- `final_grade_trend` is a mapping whose only required child is `data`, a non-empty list.
- `final_grade_trend.data[0]` has `English_Date`.
- `table_data` is a non-empty list and `table_data[0]` has `מחוז`.
- Each field is one key on its own line. Sequence dashes match the `service_targets` list in this block.

The check does not assert a date, a filter label, a district name, a column set beyond the identity key, or a number.

## Test

`tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`

Unchanged for this slice:

| Item | Contract that stays |
|------|---------------------|
| `load_sanity_data` | Loads this file and returns the `dashboard` mapping. |
| `test_authorities_screen2_matches_golden` | Marker `sanity`. Fixture `authorities_status_dashboard`. |
| Filter order | `date` first when present, then `filters` in YAML key order. No other slicer. |
| Walk | Visible sections only. `final_grade_trend` and `table_data` still fail when they are in the golden block and were not checked. |
| Messages | `<yaml path>: ui=... golden=...`, including `ui='missing'`. |
| `_row_identity` | `name`, else `date`, else `English_Date`, else `מחוז`, else `title`. |
| `validation_step` wrappers | Stay as they are in the working tree. |

Command, used once to diagnose and once to report:

```text
pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v
```

## Reader

`pages/authorities_status/page.py` method `read_screen_2_metrics`.

It already returns `final_grade_trend` as `{"data": [...]}` and `table_data` as a list of dicts. This slice does not change that shape.

A page edit is allowed only when the diagnostic run shows that, for an added block, the reader dropped, shifted, or truncated a column that is visible on that block.

| Evidence | Action |
|----------|--------|
| `ui='missing'` and the raw export has the header | Fix the mapper so the header is kept. |
| The visual shows the column and the export does not, or cells sit under the wrong header, or cell text is cut off | Fix extraction on the page. |
| Export and visual both omit a non-identity golden field | Delete that field from the golden row. Do not edit the page. |
| The identity key is absent from a visible table | Fix the reader. Do not delete `English_Date` or `מחוז`. |
| The reader raises before the walk | Fix the reader so the visible columns are returned. Do not delete the golden block. |

The fix must not add a date, a filter label, a column whitelist, or an expected number. No `sleep`, `wait_for_timeout`, or `networkidle`. `core/` stays untouched.

## Golden update

After the diagnostic run, and after a reader fix when the table above required one, set the added paths from the corrected `read_screen_2_metrics()` value for the filters the golden block already declares.

- Keep the identity key on every row.
- Write only columns that read returned.
- Fractional displays are YAML floats. Whole numbers are ints. Other cells are strings.
- Do not add a field the read did not return.
- Edit the file in place. Do not dump the document.
- Do not change `title`, `date`, `filters`, `sector_profile`, `protection_data`, `service_targets`, `grade_trends`, or sibling `data`.

## Report

The second pytest command is the result. Report:

1. The command.
2. Pass or fail.
3. The YAML paths whose columns or values changed.

If the second run fails on a frozen path, report the failure. Do not start a third run and do not edit that path.

# Contract: Screen 3 Golden Block Validation

**Feature**: `059-screen3-golden-blocks` | **Date**: 2026-12-07

Authorities Screen 2, `core/`, root `conftest.py`, and specs 054, 056, 057, and 058 stay unchanged. The git checkout stays `054-authorities-screen2-sanity`. No Screen 3 test module is rewritten.

## Diff inventory

Before any value edit, list every added or value-edited key path under a Screen 3 block from `git diff` of:

- `data/reshuyot/db_sanity.yaml`
- `data/hosen/db_sanity.yaml`
- `data/hasbara/db_sanity.yaml`

| Path | Diff state on 2026-12-07 |
|------|--------------------------|
| Screen 3 keys | None. |
| `dashboard.screen_2_service_targets.final_grade_trend` | Added, and out of scope. Feature 058. |
| `dashboard.screen_2_service_targets.table_data` | Added, and out of scope. Feature 058. |

A trailing newline on an unchanged scalar is not a value edit. If the diff at implementation time has a Screen 3 path, the diff wins and this table is refreshed. Paths absent from that list stay frozen.

An empty Screen 3 list ends the slice. No file edit. No pytest.

## Parse

When a Screen 3 edit is made, `yaml.safe_load` of that file succeeds before the live run and after the edit.

For the Hosen block `hosen_dashboard.screen_3_geographic_investigation`:

- `date_range` still has `start` and `end`.
- `filters` still has `level_selected`, `district`, `subdistrict`, and `authority`.
- `graphs.final_resilience_score.data` is a list whose first row has `date`.
- `graphs.categories` is a list whose first row has `title`.
- A new key is nested inside this block and does not replace a sibling of the same name.
- Each field is one key on its own line. Sequence dashes match the lists already in the block.
- The file is UTF-8. A string that contains a quote or a colon is quoted.

The check does not assert a date, a filter label, a municipality name, a column set beyond the identity key, or a number.

## Test

Unchanged for this slice.

| Item | Contract that stays |
|------|---------------------|
| Hosen loader | `load_sanity_data` in `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` reads `data/hosen/db_sanity.yaml` and returns `hosen_dashboard`. |
| Hosen test | `test_hosen_screen3_matches_golden`. Marker `sanity`. Fixture `hosen_status_dashboard`. |
| Filter order | `date_range` when both ends are present, then each `filters` item whose value is not `None`, in YAML key order. No other slicer. |
| Messages | `<yaml path>: ui=... golden=...`, including `ui='missing'` and `golden=null`. |
| Row identity | `_row_key`: `date` when the path ends in `.data`, otherwise `title`. |
| Hasbara tests | Stay unloaded unless the diff changes `screen_3_satisfaction_feedback`. |

Command, used once to diagnose and once to report, and only after the inventory names a path in the Hosen Screen 3 block:

```text
pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v
```

If the diff instead names the Hasbara Screen 3 block, the command is the existing test in `tests/sanity/public_inquiries_dashboard/test_data_validation.py` that already compares that path, with the `sanity` marker and `-v`. Do not start the other dashboards' tests.

## Reader

`pages/hosen_status/page.py` method `read_screen_3_metrics`, when the diff is the Hosen block.

It already returns `title`, `date_range`, `filters`, and `graphs`. Chart rows come from `VisualTable.read_rows`, which opens Show as a table and returns to the report. This slice does not change that shape and does not add a `view_mode` key.

A page edit is allowed only when the diagnostic run shows that, for an added Screen 3 block, the reader dropped, shifted, or truncated a visible column or a multi-line text field.

| Evidence | Action |
|----------|--------|
| The live UI is empty, `NaN`, `Error`, or a broken layout where the block expects data | Stop. Report a product bug. Do not edit the golden file or the reader to store that state. |
| `ui='missing'` and the raw export has the header | Fix the mapper so the header is kept. |
| The visual shows the column or the full multi-line text, and the export does not, or cells sit under the wrong header, or cell text is cut off | Fix extraction on the domain page. |
| Export and visual both omit a non-identity golden field | Delete that field from the golden row. Do not edit the page. |
| The identity key is absent from a visible table | Fix the reader. Do not delete `date` or `title`. |
| The reader raises before the walk | Fix the reader so the visible columns are returned. Do not delete the golden block. |
| The block declares `view_mode` or a drill-down | The existing reader performs it and returns to the report. Do not add the transition in the test. |

The fix must not add a date, a filter label, a municipality name, a column whitelist, or an expected number. No `sleep`, `wait_for_timeout`, or `networkidle`. `core/` stays untouched.

## Golden update

After the diagnostic run, and after a reader fix when the table above required one, set the added paths from the corrected read for the filters the golden block already declares.

- Keep the identity key on every row.
- Keep only columns and values that read returned.
- Edit the file in place. Do not dump it.
- Leave every path outside the inventory as it was.

## Report

The slice reports one of these:

- Inventory empty. No command. No YAML path updated.
- Product bug. The YAML path, the live state (`empty`, `NaN`, `Error`, or broken layout), and no golden update.
- After the confirmation run: the command, pass or fail, and each YAML path whose columns or values changed.

No third pytest run.

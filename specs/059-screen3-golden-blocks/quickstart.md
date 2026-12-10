# Quickstart: Screen 3 Golden Block Validation

**Feature**: `059-screen3-golden-blocks` | **Date**: 2026-12-07

Branch stays `054-authorities-screen2-sanity`. Do not switch it.

## Files

| Path | Action |
|------|--------|
| `data/hosen/db_sanity.yaml` | Update columns and values only on Screen 3 paths the diff added or edited. On 2026-12-07 there are none. |
| `data/hasbara/db_sanity.yaml` | Same rule. On 2026-12-07 there are none. |
| `data/reshuyot/db_sanity.yaml` | Do not edit in this slice. |
| `pages/hosen_status/page.py` | Edit only if a Screen 3 diff shows a dropped, shifted, or truncated visible column or multi-line field. |
| `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` | Do not edit. |

Do not edit `core/`, root `conftest.py`, authorities Screen 2, or specs 054, 056, 057, and 058.

## 1. Diff

From the repo root:

```powershell
git diff -- data/reshuyot/db_sanity.yaml data/hosen/db_sanity.yaml data/hasbara/db_sanity.yaml
```

List every added or value-edited key path under a Screen 3 block. A newline-only change on an existing scalar is not a value edit.

On 2026-12-07 the Screen 3 list is empty. `final_grade_trend` and `table_data` are under `dashboard.screen_2_service_targets` and are out of scope.

If the list is empty, stop. Do not parse for a rewrite, do not start pytest, and report:

- inventory: empty
- command: none
- YAML paths updated: none

## 2. Parse

Run this only after a Screen 3 edit. For the Hosen block:

```powershell
python -c "import yaml; d=yaml.safe_load(open(r'data/hosen/db_sanity.yaml',encoding='utf-8'))['hosen_dashboard']['screen_3_geographic_investigation']; g=d['graphs']; assert 'start' in d['date_range'] and 'end' in d['date_range']; assert set(d['filters'])=={'level_selected','district','subdistrict','authority'}; assert g['final_resilience_score']['data'] and 'date' in g['final_resilience_score']['data'][0]; assert g['categories'] and 'title' in g['categories'][0]; print('ok', len(g['final_resilience_score']['data']), len(g['categories']))"
```

Expected: one line starting with `ok` and two counts (final-score points, category charts). No `ParserError`. The check does not name a date, a filter, a municipality, or a score. Run it again after the golden edit.

A new key must still be nested under `screen_3_geographic_investigation`. Each field stays on its own line. The file stays UTF-8. Quote a string that contains a quote or a colon.

## 3. Diagnostic sanity run

Only when step 1 listed a path in the Hosen Screen 3 block:

```powershell
pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v
```

The test applies the golden `date_range` and the non-null `filters` from that block. Read a failure as `ui` versus `golden` at the YAML path. Do not change assertion helpers.

Stop without a golden edit when the live UI is empty, `NaN`, `Error`, or a broken layout where that block expects data. Report that path as a product bug.

Otherwise update only the paths from step 1:

- Copy columns and values from the reader for those filters.
- Keep `date` on chart points and `title` on category charts.
- Drop a non-identity golden field the export does not return.
- If a visible column or a multi-line text field was dropped, shifted, or truncated, fix the reader, then copy from that corrected read.
- If the block declares `view_mode` or a drill-down, the existing reader performs it and returns to the report.

Leave every other block as it is.

## 4. Confirmation run

Run the same pytest command once. Do not run it a third time.

Report:

- the command
- pass or fail
- the YAML paths whose columns or values were updated

A failure on a block the diff did not change is part of the report. Do not edit the suite to hide it.

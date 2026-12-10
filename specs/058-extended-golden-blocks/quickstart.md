# Quickstart: Extended Golden Block Validation

**Feature**: `058-extended-golden-blocks` | **Date**: 2026-12-07

Branch stays `054-authorities-screen2-sanity`. Do not switch it.

## Files

| Path | Action |
|------|--------|
| `data/reshuyot/db_sanity.yaml` | Update columns and values on added or value-edited paths only, from the corrected Screen 2 read. Keep list indent and the identity keys the test already uses. |
| `pages/authorities_status/page.py` | Edit only if that read drops, shifts, or truncates a visible column for an added block. |
| `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` | Do not edit. |

Do not edit Screen 1, other dashboards, `core/`, root `conftest.py`, or specs 054, 056, and 057.

## 1. Diff

From the repo root:

```powershell
git diff -- data/reshuyot/db_sanity.yaml
```

List every added or value-edited key path. A newline-only change on an existing scalar is not a value edit. The loader, test, and reader for those paths are `load_sanity_data`, `test_authorities_screen2_matches_golden`, and `read_screen_2_metrics` in the Screen 2 sanity module and `pages/authorities_status/page.py`.

## 2. Parse

```powershell
python -c "import yaml; d=yaml.safe_load(open(r'data/reshuyot/db_sanity.yaml',encoding='utf-8'))['dashboard']['screen_2_service_targets']; fg=d['final_grade_trend']; assert d['grade_trends'] is None; assert isinstance(d['data'], list) and d['data'] and 'scores' in d['data'][0] and 'date' in d['data'][0]; assert isinstance(fg, dict) and isinstance(fg.get('data'), list) and fg['data'] and 'English_Date' in fg['data'][0]; assert isinstance(d['table_data'], list) and d['table_data'] and 'מחוז' in d['table_data'][0]; print('ok', len(d['data']), len(fg['data']), len(d['table_data']))"
```

Expected: one line starting with `ok` and three counts (sibling trend rows, final-grade rows, district rows). No `ParserError`. The check does not name a date, a filter, or a score. Run it again after the golden edit.

## 3. Diagnostic sanity run

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v
```

The test applies only `date` and `filters` from `dashboard.screen_2_service_targets`. Read a failure as `ui` versus `golden` at the YAML path. Do not change assertion helpers.

Update only the paths from step 1:

- Copy columns and values from the reader for those filters.
- Keep `English_Date` and `מחוז`.
- Drop a non-identity golden field the export does not return.
- If a visible column was dropped, shifted, or truncated, fix the reader, then copy from that corrected read.

Leave every other block as it is.

## 4. Confirmation run

Run the same pytest command once. Do not run it a third time.

Report:

- the command
- pass or fail
- the YAML paths whose columns or values were updated

## Out of scope for this check

- `pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`
- `tests/ui/fleet_dashboard/`
- a YAML dump of the golden file
- editing assertion rules so the confirmation run passes

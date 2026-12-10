# Quickstart: Screen 2 YAML Repair and Remaining Readers

**Feature**: `056-screen2-yaml-coverage` | **Date**: 2026-12-03

Branch stays `054-authorities-screen2-sanity`. Do not switch it.

## Files

| Path | Action |
|------|--------|
| `data/reshuyot/db_sanity.yaml` | Indent `table_data` as a list under `screen_2_service_targets`. Nest the new series under `final_grade_trend.data`. Do not reindent `grade_trends` or the sibling `{date, scores}` list. Do not change values. |
| `pages/authorities_status/page.py` | Extend `screen_2_section_visible` and `read_screen_2_metrics` for `final_grade_trend` and `table_data`. Reuse `VisualTable.read_rows` and the Screen 2 host helpers. |
| `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` | Teach `_row_identity` `English_Date` and `מחוז`. Fail if either new golden key was skipped. Call a toggle only if the page grew one. |

Do not edit Screen 1, smoke, `core/`, root `conftest.py`, the coverage catalog, or specs 054 and 055.

## Parse check

From the repo root:

```powershell
python -c "import yaml; d=yaml.safe_load(open(r'data/reshuyot/db_sanity.yaml',encoding='utf-8'))['dashboard']['screen_2_service_targets']; assert d['grade_trends'] is None; assert 'scores' in d['data'][0]; assert 'English_Date' in d['final_grade_trend']['data'][0]; assert d['table_data'][0]['מחוז']=='מחוז דרום'; print('ok', len(d['data']), len(d['final_grade_trend']['data']), len(d['table_data']))"
```

Expected: `ok` plus three counts (legacy trend rows, final-grade rows, district rows). No `ParserError`.

## Sanity check

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v
```

Pass means the legacy blocks and `final_grade_trend` and `table_data` were compared. A green run that skipped either new key does not meet the spec: the test raises `dashboard.screen_2_service_targets.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק`.

The test opens the portal. It needs the usual Validation Core browser session and a reachable Power BI report. It does not need a database client.

## Out of scope for this check

- `pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`
- `tests/ui/fleet_dashboard/`
- Hosen suites

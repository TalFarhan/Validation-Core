# Quickstart: Screen 3 Back to Report After Show as a Table

## What this pass fixes

`test_authorities_screen3_matches_golden` fails while reading `show_as_table_summary`. The assertion is `show_as_table_summary: 'חזרה לדוח' was not visible after Show as a table`. The screenshot is Screen 3 in the normal report, not the Show as a table split view.

That sentence is raised both when the view never opened and when Back to report cannot be clicked. The open check looks only at the top report iframe. The click already searches nested frames and the host page. The "gone" wait looks only at the top iframe again.

This pass confirms the view first: a compact `'חזרה לדוח'` or `Back to report`, or an export grid that is not the authority table, in the report iframe, a nested frame, or the host page. A miss says the Show as a table view did not open and does not call `_back_to_report`. A confirmed view is read, then left through Back to report. A missing leave control on that path says it was not visible to leave, and says whether an export grid remains. The golden summary is still read from the grid. `ציון_סופי: 100` is not hardcoded.

## What stays

- `read_screen_3_metrics` keys: `date`, `filters`, `table_data`, `show_as_table_summary`.
- The authority-table read and the date and filter reads.
- `_summary_mapping` and the empty-summary error.
- The menu click points in `_probe_show_table` and `_open_show_as_table`.
- Screen 5's `view_mode` path, except that its exit search uses the same frames and does not press Escape once the export is open.
- `extract_visual_as_table` still returns to the report only after its grid is visible.

## Prerequisites

- Portal auth configured (the sanity test opens the live Power BI report).
- Python env with `pytest`, `PyYAML`, and Playwright (already in `requirements.txt`).
- Windows workstation; Chromium driven by `bind_dashboard`.
- Stay on git branch `main`. Do not switch branches.

## Files you will touch

- `pages/authorities_status/page.py` — `_export_back_visible`, `_summary_from_open_export`, `_read_show_as_table_summary`, `_probe_show_table`, `_back_to_report`, `_click_back_to_report`, and `_back_button_gone`. Comments inside the page stay English.

The summary value still comes from the export rows. The Screen 3 test still compares it to the YAML.

## Do NOT touch

- `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`
- `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- `data/reshuyot/db_sanity.yaml`
- `core/portal/` and `core/components/`
- Root `conftest.py`
- Spec `065`

## Verify

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v
```

Screen 3 passes only when `show_as_table_summary` matches the golden block (`ציון_סופי: 100` today) and the page is back on the report. A run that never opens Show as a table fails with `Show as a table view did not open`, not with `'חזרה לדוח' was not visible after Show as a table`.

If Screen 3 is still red, read the assertion text, `screenshot.png`, and `validation-steps.csv` before editing the click points. The screenshot should be checked for three cases: the menu closed before the click, the leave control is in a different frame, or the report is already in normal view.

Screen 5 must still pass, including its return from Show as a table.

If `extract_visual_as_table` starts failing after the shared exit change, also run:

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v
```

That command is not part of the default gate.

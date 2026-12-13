# Contract: Screen 3 Exit When the Report Is Already Restored

**Feature**: `068-screen7-total-screen3-exit` | **Date**: 2026-12-10

Marsal, Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged.
Root `conftest.py` stays. Specs 066 and 067 stay.
`data/reshuyot/db_sanity.yaml` stays, including
`dashboard.screen_3_reference_yaklar.show_as_table_summary.ציון_סופי: 100`
and Screen 5's `view_mode: "הצג טבלה"`.
`tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` and
`test_screen5_sanity.py` stay.

## Page

`pages/authorities_status/page.py`

Class `AuthoritiesStatusPage` inherits `ReportShell`. Existing surface, unchanged:

| Rule | Value |
|------|--------|
| Metrics | `read_screen_3_metrics` still returns `date`, `filters`, `table_data`, `show_as_table_summary`. |
| Authority table | `_read_screen3_table` still reads `_screen3_authority_grid` before the export. |
| Open check | `_summary_from_open_export` still refuses to read when neither a non-authority export grid nor a compact leave control appears. That sentence stays the open sentence. |
| Summary fold | `_summary_mapping` still picks the totals row. It does not gain a hardcoded `ציון_סופי` or `100`. |
| Menu gestures | `_probe_show_table` keeps its click points. This pass does not add a gesture. |
| Screen 5 | `_read_menu_rows` and `_read_wide_menu_rows` still call `_back_to_report` after their own open. |
| Report iframe | `_report_frame()` stays `ReportShell._report_frame`. This pass does not replace it. |

`core/portal/page.py` stays. The frame walk stays on the domain page.

## Frames

The leave click and the extra wait both use `_export_search_roots()`:

1. The report content frame from `_report_content_frame()`.
2. Every other entry in `page.frames`.
3. The host `page`.

A search that stops at the top report iframe is not enough. The current
click already walks these roots. This pass keeps that walk and adds the
bounded wait before the already-closed decision.

## `_back_to_report`

1. If a context menu is up and the export is not open, Escape stays allowed. Do not Escape once a non-authority export grid is open.
2. Try the existing pointer click across the roots above.
3. If that click misses, wait at most 4s for a compact `חזרה לדוח` or `Back to report` on those roots. If it appears, click it.
4. If the control was clicked and stays visible, raise the existing "stayed visible" sentence.
5. If the control never appears:
   - `_export_grid_open()` true: raise. The message names `'חזרה לדוח'` and `export_grid=True`. That flag is `_non_authority_export_grid()`, not `_visible_export_grid()`.
   - `_export_grid_open()` false: return. The page is already the report. Do not raise.

`_summary_from_open_export` still builds the summary before this call.
A clean return leaves that summary in place. An empty summary still
raises the existing "no summary row" sentence.

## Compact control

Same bounds as today: plain text length at most 32 after bidi marks and
a leading `<` are removed, box at least 8×8, width at most 360, height
at most 48. A paragraph that merely contains the words is not the
control. `Back to report` counts.

## Out of scope

- Rewriting golden `ציון_סופי: 100`.
- A new menu gesture or a longer open wait.
- Treating the Screen 3 authority grid as the export grid.
- Layer 0 frame helpers. `_report_frame` is called, not replaced.

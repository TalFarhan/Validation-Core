# Contract: Screen 3 Back to Report After Show as a Table

**Feature**: `066-screen3-table-back` | **Date**: 2026-12-10

Marsal, Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged.
Root `conftest.py` stays. Spec 065 stays.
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
| Summary fold | `_summary_mapping` still picks the totals row. It does not gain a hardcoded `ציון_סופי` or `100`. |
| Menu gestures | `_probe_show_table` and `_open_show_as_table` keep their click points. This pass does not add a gesture. |
| Screen 5 | `_view_mode_is_table`, `_read_menu_rows`, and `_read_wide_menu_rows` still open the export and still call `_back_to_report` after a confirmed open. |
| Report iframe | `_report_frame()` stays `ReportShell._report_frame`. This pass does not replace it. |

`core/portal/page.py` stays. The frame walk for this export stays on the domain page.

## Frames

Open confirmation, the Back-to-report click, and the gone-wait all use:

1. The report iframe from `_report_frame()` / `_report_content_frame()`.
2. Every other entry in `page.frames`.
3. The host `page`.

A `FrameLocator` search that stops at the top report iframe is not enough.
Nested frames are part of `page.frames` and must be included.

## Compact leave control

A node counts when all of these hold:

| Check | Rule |
|-------|------|
| Text | After bidi marks and a leading `<` are removed, the text matches `חזרה לדוח` or `Back to report`. |
| Length | That plain text is at most 32 characters. |
| Box | Width and height at least 8. Width at most 360. Height at most 48. |
| Visibility | Playwright reports the node visible. |

A longer node that merely contains the words does not count.

## `_export_back_visible(self, timeout_ms: int) -> bool`

True when a compact leave control is visible in any root above, within
`timeout_ms`.

The Screen 3 summary path passes 8000 after a menu-item click and 4000
after an any-frame menu click. It does not pass `self.timeout`.

Screen 5 may still pass `self.timeout`. The search roots are the same.

This method does not click and does not press Escape.

## Open confirmation before the Screen 3 summary

`_probe_show_table` returns true only when the menu click is followed by
a compact leave control or by an export grid that is not
`_screen3_authority_grid`.

`_summary_from_open_export`:

1. If neither signal is visible, raise
   `show_as_table_summary: Show as a table view did not open`.
   Include the menu samples already stored on the probe. Do not call
   `_back_to_report`. Do not read export rows.
2. Otherwise read `_read_open_export_rows`, fold with `_summary_mapping`,
   then call `_back_to_report("show_as_table_summary")`.
3. If the mapping is empty, raise the existing
   `show_as_table_summary: Show as a table returned no summary row`
   error. That raise happens after the exit attempt.

`_read_show_as_table_summary` still probes the map plot and the authority
grid. A probe that does not confirm the view is a miss, not a success.
If every probe misses, keep
`show_as_table_summary: Show as a table was not opened` and the menu
samples. A confirmed view that disappears before the read uses the
did-not-open sentence, not the exit sentence.

## Escape

| Moment | Escape |
|--------|--------|
| Menu click missed, view not confirmed | One Escape, as the probe already does, then the next point. |
| View confirmed (leave control or export grid) | Do not press Escape. |
| Exit click in progress | Do not press Escape over an open export. One Escape is allowed only when a menu is covering the page and the leave control was not found, and only before retrying the search once. |

## `_back_to_report(self, name: str) -> None`

Runs only after the caller confirmed the view.

1. Find a compact leave control on the roots above. Click it with the
   pointer, as `_click_back_via_pointer` does today. DOM click and the
   per-frame coordinate scan stay as fallbacks.
2. Wait until no compact leave control remains on those same roots.
   The wait is the existing short bound (4000 ms on the pointer path,
   2500 ms on the coordinate path), not a new full-page timeout.
3. If no control was found, raise
   `{name}: 'חזרה לדוח' was not visible to leave Show as a table`
   and include whether an export grid is still visible.
4. If a control was clicked and a compact control remains, raise
   `{name}: 'חזרה לדוח' stayed visible after Show as a table`.

`_leave_show_as_table` may still ignore a missing control. It is the
best-effort close between probes, not the asserted exit.

## Comments

New or edited comments in `pages/authorities_status/page.py` are English.
Assertion strings may contain `'חזרה לדוח'`, `Back to report`, and
`הצג כטבלה` because those are the controls under test.

# Implementation Plan: Screen 3 Back to Report After Show as a Table

**Branch**: `main` (git checkout stays; spec directory `066-screen3-table-back`) | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/066-screen3-table-back/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/065-portal-shell-sanity`.
That slice is the portal shell sanity test and already has a plan.
This command's input is the Screen 3 `'חזרה לדוח'` failure after
Show as a table. Planning created `specs/066-screen3-table-back/` and
repointed `feature.json` here. Spec 065 is not edited. Planning does
not switch the git checkout.

## Summary

`test_authorities_screen3_matches_golden` fails while reading
`show_as_table_summary`. The assertion is
`show_as_table_summary: 'חזרה לדוח' was not visible after Show as a table`.
The failure screenshot is Screen 3 in normal report view. The leave
control is not on screen.

That sentence is raised in two places on
`pages/authorities_status/page.py`. `_summary_from_open_export` (about
line 5751) raises it when `_export_back_visible(self.timeout)` is
false, and only then would it call `_back_to_report`. `_back_to_report`
(about line 4463) raises the same sentence when
`_click_back_to_report` returns false. A missed open and a missed exit
are the same text.

`_export_back_visible` looks only at `_report_frame()` (the Layer 0
report iframe). `_click_back_to_report` already searches every
`page.frames` entry plus the host page. `_back_button_gone` waits only
inside `_report_content_frame()`. A control in a nested frame is
invisible to the open check and invisible to the "gone" wait.

The fix stays on the authorities page. Confirm the table view with a
compact `'חזרה לדוח'` or `Back to report`, or with an export grid that
is not the authority table, and search the report iframe, nested
frames, and the host page. If that confirmation fails, raise an open
error and do not call `_back_to_report`. The exit helper keeps a short
search on those same roots, says the control was not visible to leave
when it is absent, and still says it stayed visible when the click
does not clear it. Do not Escape once the view is open. Do not edit
the golden file, the Screen 3 test, or `core/`.

## Technical Context

**Language/Version**: Python 3.11+. The page is the existing Playwright page object. Golden files are PyYAML and are not edited.

**Primary Dependencies**: Playwright locators, `page.frames`, and `frame.evaluate` already used by `_click_back_to_report`, `_export_back_visible`, and `_back_button_gone`. No new package. No SQL client. `ReportShell._report_frame` is called, not replaced.

**Storage**: `data/reshuyot/db_sanity.yaml`, block `dashboard.screen_3_reference_yaklar`. `show_as_table_summary` is `ציון_סופי: 100`. `table_data` stays the גליל עליון row. The file is not rewritten. Screen 5's `view_mode: "הצג טבלה"` and its `show_as_table_summary` stay.

**Testing**:

- Gate, in this order:
  - `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`
- Marker `sanity`. Verbosity `-v` matches `pytest.ini` `addopts`.
- Screen 3 is the failure this pass fixes. Screen 5 is the regression gate because `_read_wide_menu_rows` and `_read_menu_rows` call `_back_to_report` after their own open check.
- On a red Screen 3 run, read the assertion text, `screenshot.png`, and `validation-steps.csv` before changing the probe list. The screenshot is the page state at the assertion.
- Screens 1, 2, 4, 6, and 7 are not part of the gate. `extract_visual_as_table` still calls `_back_to_report` only after its grid wait. If that success path starts failing, run `test_screen2_sanity.py` before the pass is done.
- Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `authorities_status_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML `data/reshuyot/`. Sanity tests `tests/sanity/authorities_status_dashboard/`.

**Performance Goals**: N/A. Open confirmation for the Screen 3 summary stays on the probe bounds already used (4s after an any-frame menu click, 8s after a menu-item click). It does not wait `self.timeout`. Click fallbacks stay at the existing 2s, 2.5s, and 4s. No `sleep`, no `wait_for_timeout`, no `networkidle`.

**Constraints**:

- Edit only `pages/authorities_status/page.py`. Do not edit the Screen 3 test, `yaml_screen.py`, the golden YAML, or `core/`.
- Do not hardcode `ציון_סופי`, `100`, `גליל עליון`, or the Screen 3 title.
- Confirm the view before `_read_open_export_rows` and before `_back_to_report` on the Screen 3 summary path.
- A failed open says the Show as a table view did not open. It does not reuse `'חזרה לדוח' was not visible after Show as a table`.
- Search the report iframe, nested frames, and the host page for both the open check and the exit. A compact control only: plain text length at most 32 after bidi marks and a leading `<` are removed, box at least 8×8, and not wider than the pointer click already allows (width 360, height 48).
- Hebrew `חזרה לדוח` and English `Back to report` both count. A context menu that is still open is not the table view.
- One Escape is allowed only between failed probes or when the open is not confirmed. Do not Escape after the back control or the export grid is visible.
- `_back_to_report` still clicks when the control is visible. Absent means the exit error, with whether an export grid remains. Still visible after the click means the existing stayed-visible error.
- `_summary_mapping` stays. An empty summary still raises the existing no-summary-row error after the view is closed.
- `read_screen_3_metrics` still returns `date`, `filters`, `table_data`, and `show_as_table_summary`. Date, filters, and `table_data` readers stay.
- Screen 5's row read and `view_mode` check stay. Only the shared frame search and the exit wording change under it.
- Comments inside the page stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT | Confirm Show as a table before the summary read and before Back to report. Search the same frames on open, click, and gone. Split the open error from the exit error. |
| `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` | NONE | Already asserts the golden block, including both anchors. |
| `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py` | NONE | Regression only. Its `view_mode` path keeps calling `_back_to_report`. |
| `data/reshuyot/db_sanity.yaml` | NONE | Golden `ציון_סופי: 100` stays. |
| `core/` | NONE | The leave control is this page's export chrome. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `AuthoritiesStatusPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. `_report_frame()` stays the report iframe accessor. This pass does not add portal steps and does not move Back to report into `core/portal`.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. `'חזרה לדוח'`, `Back to report`, and `הצג כטבלה` stay on the authorities page, where those helpers already live. `core/` does not load the golden file.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `read_screen_3_metrics` keeps its keys. The Screen 3 and Screen 5 test bodies stay. Fleet smoke is not the gate because Layer 0, Layer 2, and the fleet page are not edited. The authorities gate is Screen 3 plus Screen 5.
- **Page object discipline (IV)**: PASS. The test still calls `read_screen_3_metrics`. Locators stay on the page. The test does not gain a frame walk or a Back to report click.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/reshuyot/db_sanity.yaml`. No business SQL is added. The summary number is read from the export grid.
- **Observability (VI)**: PASS. `validation_step` stays on the Screen 3 test. CSV, screenshot, and trace hooks on the shared session stay. The new errors name the phase (open versus exit), the caller, and whether an export grid is still visible.
- **Extract shared behavior only (VII)**: PASS. The frame walk stays inside the helpers this page already uses for its own export. It is not copied into `core/components/` or `tests/helpers/`. `ReportShell` does not gain a Show-as-a-table method.

**Post-design re-check**: PASS. The design edits the open confirmation and the Back-to-report search on `pages/authorities_status/page.py` only. A failed open does not call `_back_to_report` and does not reuse the exit sentence. The exit still clicks a compact control in the report iframe, a nested frame, or the host page, and the gone-wait uses those same roots. Escape is not sent into an open export. `_summary_mapping`, `read_screen_3_metrics`, the Screen 3 test, the golden file, and `core/` stay. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/066-screen3-table-back/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── screen3-table-back.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT: _export_back_visible / open confirmation searches the report
  #       iframe, nested frames, and the host page for a compact
  #       חזרה לדוח or Back to report control.
  # EDIT: _summary_from_open_export and _read_show_as_table_summary
  #       refuse to read or to call _back_to_report until that view
  #       is confirmed. A miss says the view did not open.
  # EDIT: _back_to_report, _click_back_to_report, and _back_button_gone
  #       use the same roots. A missing control is an exit error with
  #       a short wait. Escape is not sent after the view is open.
tests/sanity/authorities_status_dashboard/test_screen3_sanity.py
  # NONE
data/reshuyot/db_sanity.yaml
  # NONE — show_as_table_summary stays ציון_סופי: 100
core/                               # NOT touched
```

**Structure Decision**: One domain-page fix. The Screen 3 test and the
golden block already describe the summary. The shared exit stays on
this page because Screen 5 and `extract_visual_as_table` already call
it here. No new module.

## Complexity Tracking

No constitution violations require justification.

Back to report stays on the authorities page because the Hebrew label,
the Screen 3 summary, and the Screen 5 export already share these
helpers. Moving the search into `core/portal` would put a report
export flow into Layer 0 and would make fleet smoke a gate for one
missed button.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — why the exit sentence fires on a normal report view, and which frames the open check misses.
- [data-model.md](./data-model.md) — the summary mapping, the leave control, and the open versus exit states.
- [contracts/screen3-table-back.md](./contracts/screen3-table-back.md) — `_summary_from_open_export` and `_back_to_report` after the fix.
- [quickstart.md](./quickstart.md) — the file to edit and the two pytest commands.

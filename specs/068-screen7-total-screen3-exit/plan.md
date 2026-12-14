# Implementation Plan: Screen 7 Institutions Total and Screen 3 Table Exit

**Branch**: `main` (git checkout stays; spec directory `068-screen7-total-screen3-exit`) | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/068-screen7-total-screen3-exit/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/067-screen7-donut-total`.
That slice is the donut percent miss (`ui='100'`) and already has a plan.
The page already reads `סך_הכל` with `_metric_near` on `סה"כ` and no
longer returns `100`. This command's input is the next failure,
`ui='0' golden=12`, together with the Screen 3 leave error
`export_grid=True` on a screenshot that is already the normal report.
Planning created `specs/068-screen7-total-screen3-exit/` and repointed
`feature.json` here. Specs 066 and 067 are not edited. Planning does
not switch the git checkout.

## Summary

`result/runs/20261210_130755` fails Screen 7 and Screen 3. Screens 1, 2,
4, 5, and 6 passed.

Screen 7 asserts
`educational_institutions.סך_הכל: ui='0' golden=12`. The screenshot
shows `100.0%` in the donut, `12` above `סה"כ`, `12` above
`נפתחו פיזית באופן מלא`, and `0` above `מקוון`, `קפסולות`, `סגורים`,
and `סיום לימודים`. `_read_donut_measures` stores
`_metric_near(blob, 'סה"כ', "digit")`. That helper returns the first
`_zipped_metrics` slot. The zipper pairs a run of number lines with the
following caption lines by index. On this card that slot is a status
`0`. `"0"` is non-empty, so the column that actually sits above `סה"כ`
is never read. `_adjacent_number` would also accept the next measure
line, which is the next status.

The totals leaf stops using that line pairing. It reads the measure
node above the `סה"כ` caption in the donut host: the node nearer to
that caption than to a status caption, ignoring any node that contains
`%`. A `0` in that column stays `0`. A grouped measure stays the whole
node text. An empty column stays empty. `אחוז_פתיחה` and `פירוט` stay
on their current helpers. `_zipped_metrics` is not edited.

Screen 3 asserts
`'חזרה לדוח' was not visible to leave Show as a table (export_grid=True)`
from `_back_to_report`, after `_summary_from_open_export` has already
read rows. The screenshot is the normal report: `ציון סופי` `100` and
the map. There is no leave control. The flag is
`_visible_export_grid()`, which matches the authority table that the
normal report always shows. It is not `_export_grid_open()`.
`_click_back_to_report` already searches the report content frame,
every other `page.frames` entry, and the host page. The control is
absent because the export view has closed, not because it sits in an
unsearched frame.

After the click misses, `_back_to_report` waits at most 4s across those
same roots. A control that appears is clicked. If none appears and a
non-authority export grid is still open, the helper raises and the
flag means that grid. If none appears and that grid is gone, the helper
returns. The summary already read is kept. A control that stays visible
still fails. Screen 5 uses this helper; its still-open export is not
the authority table, so a missing control there still raises.

## Technical Context

**Language/Version**: Python 3.11+. The page is the existing Playwright page object. Golden files are PyYAML and are not edited.

**Primary Dependencies**: The donut host already chosen by `_donut_measure_blob`, plus Playwright bounding boxes and `page.frames` already used by `_click_back_to_report` and `_export_search_roots`. No new package. No SQL client. `ReportShell._report_frame` is called, not replaced.

**Storage**: `data/reshuyot/db_sanity.yaml`. Screen 7 block `dashboard.screen_7_educational_institutions`: `סך_הכל` is `12`, `אחוז_פתיחה` is `100.0`, `פירוט` stays `12 / 0 / 0 / 0 / 0`. Screen 3 block `dashboard.screen_3_reference_yaklar`: `show_as_table_summary.ציון_סופי` is `100`. Neither file is rewritten. The date `10/06/2026` and `מדיניות_התגוננות: "חלקית"` stay.

**Testing**:

- Gate, in this order:
  - `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/ -m sanity -v`
- Marker `sanity`. Verbosity `-v` matches `pytest.ini` `addopts`.
- Screen 7 passes only when `סך_הכל` is `12` and the rest of the block still matches, including `אחוז_פתיחה` and `פירוט`.
- Screen 3 passes when `show_as_table_summary` is returned and the leave does not raise on the normal report.
- The full suite is the regression gate. Screen 5 shares `_back_to_report`. Screens 1, 2, 4, and 6 passed on `20261210_130755`.
- On a red run, read the assertion text and `screenshot.png` before changing the caption or the grid flag. The screenshot is the page state at the assertion.
- Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `authorities_status_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML `data/reshuyot/`. Sanity tests `tests/sanity/authorities_status_dashboard/`.

**Performance Goals**: N/A for the donut column. The leave wait stays at the 4s bound `_compact_back_visible` already uses. It does not wait `self.timeout`. No `sleep`, no `wait_for_timeout`, no `networkidle`.

**Constraints**:

- Edit only `pages/authorities_status/page.py`.
- Do not edit the Screen 3 test, the Screen 7 test, `yaml_screen.py`, the golden YAML, or `core/`.
- Do not hardcode `12`, `0` as a sentinel, `100`, `100.0`, `חלקית`, `ציון_סופי`, or `גליל עליון`.
- `סך_הכל` is the measure in the `סה"כ` column of the donut host. Do not call `_metric_near` or `_donut_callout_number` for that leaf.
- Do not search `מוסדות חינוך` or `סך הכל` for this number. The title sits on the percent. `סך הכל` is not painted.
- A node that contains `%` is not the total. A `0` whose nearest caption is `מקוון`, `קפסולות`, `סגורים`, or `סיום לימודים` is not the total when the `סה"כ` column has another measure.
- A `0` in the `סה"כ` column is a real total. A grouped measure is the whole node text.
- Do not edit `_metric_near`, `_zipped_metrics`, `_adjacent_number`, or `_measure_text`. `פירוט` stays on `_metric_near`. `אחוז_פתיחה` stays on `_percent_near_label`.
- The leave error's `export_grid` flag is `_export_grid_open()` (`_non_authority_export_grid`). It is not `_visible_export_grid()`.
- Search `_export_search_roots()` (content frame, every other `page.frames` entry, host page) before deciding the control is absent. The extra wait is at most 4s.
- No compact control and no non-authority export grid means the report is already restored. Return. Do not raise.
- A non-authority export grid that remains, with no compact control, still raises.
- A clicked control that stays visible still raises the "stayed visible" sentence.
- Do not Escape while a non-authority export grid is open.
- Comments inside the page stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT | `סך_הכל` reads the `סה"כ` column. `_back_to_report` returns when the report is already restored, and its flag ignores the authority table. |
| `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` | NONE | Already compares the golden block. |
| `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` | NONE | Already compares `show_as_table_summary`. |
| `tests/sanity/authorities_status_dashboard/yaml_screen.py` | NONE | `_assert_value` already compares an integer after stripping grouping marks. The bug is the string `0` the reader returned. |
| `data/reshuyot/db_sanity.yaml` | NONE | Golden `סך_הכל: 12`, `אחוז_פתיחה: 100.0`, and `ציון_סופי: 100` stay. |
| `core/` | NONE | The captions and the leave control are this report's. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `AuthoritiesStatusPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. The frame walk calls `_report_frame` and `page.frames`. It does not add a second portal shell.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. `סה"כ`, `סך_הכל`, `חזרה לדוח`, and the institutions labels stay on the authorities page. `core/` does not load the golden file.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `read_screen_7_metrics` and `read_screen_3_metrics` keep their contracts. The test bodies stay. Fleet smoke is not the gate because Layer 0, Layer 2, and the fleet page are not edited. The authorities gate is the full sanity suite, with Screen 7 and Screen 3 as the fixes and Screen 5 as the shared-exit regression.
- **Page object discipline (IV)**: PASS. The tests still call the page readers. Locators stay on the page. The tests do not gain a donut walk or a frame walk.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/reshuyot/db_sanity.yaml`. No business SQL is added. The total and the summary are read from the visual.
- **Observability (VI)**: PASS. Screenshot and trace hooks on the shared session stay. The leave error, when a non-authority grid is still open, still names `'חזרה לדוח'` and the grid flag. The already-restored path does not invent a failing assertion.
- **Extract shared behavior only (VII)**: PASS. The totals column and the already-restored exit stay on this page. They are not copied into `core/components/` or `tests/helpers/`. `_zipped_metrics` is left in place and is not widened.

**Post-design re-check**: PASS. The design edits `pages/authorities_status/page.py` only. `סך_הכל` is the measure above `סה"כ` in the donut host, nearer to that caption than to a status caption, and it does not use `_metric_near` or the card title. `אחוז_פתיחה`, `פירוט`, the shared pairing helpers, `_donut_callout_number`, both tests, the golden file, and `core/` stay. `_back_to_report` searches the same roots it already clicks, waits at most 4s, returns when no non-authority export grid remains, and raises when one does. The authority table is not that grid. A visible leave control is still clicked. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/068-screen7-total-screen3-exit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── screen7-institutions-total.md
│   └── screen3-table-exit.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT: סך_הכל reads the measure in the סה"כ column of the donut host.
  #       It does not call _metric_near. אחוז_פתיחה and פירוט stay.
  # EDIT: _back_to_report waits across _export_search_roots, then returns
  #       when the non-authority export grid is already gone. The error
  #       flag uses _export_grid_open, not _visible_export_grid.
tests/sanity/authorities_status_dashboard/test_screen7_sanity.py
  # NONE
tests/sanity/authorities_status_dashboard/test_screen3_sanity.py
  # NONE
tests/sanity/authorities_status_dashboard/yaml_screen.py
  # NONE
data/reshuyot/db_sanity.yaml
  # NONE — סך_הכל stays 12, ציון_סופי stays 100
core/                               # NOT touched
```

**Structure Decision**: Two reader fixes inside the authorities page
the tests already call. The tests and the golden blocks already
describe the total and the summary. No new module.

## Complexity Tracking

No constitution violations require justification.

The `סה"כ` column stays on the authorities page because the YAML key
`סך_הכל` is not what the visual paints, and the shared line zipper is
what assigned a status `0`. Moving that caption into `core/components/`
would put this report's donut label into Layer 2. The already-restored
exit stays on the page because `'חזרה לדוח'` and the authority-grid
exception are this report's Show-as-a-table behavior.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — why `סך_הכל` is the string `0`, and why `export_grid=True` is the authority table on an already restored report.
- [data-model.md](./data-model.md) — the totals column, the leave control, and the two grid predicates.
- [contracts/screen7-institutions-total.md](./contracts/screen7-institutions-total.md) — `סך_הכל` after the fix.
- [contracts/screen3-table-exit.md](./contracts/screen3-table-exit.md) — `_back_to_report` after the fix.
- [quickstart.md](./quickstart.md) — the file to edit and the pytest commands.

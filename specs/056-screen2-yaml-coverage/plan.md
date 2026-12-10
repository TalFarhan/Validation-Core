# Implementation Plan: Screen 2 Golden YAML Repair and Remaining Readers

**Branch**: `054-authorities-screen2-sanity` (spec directory `056-screen2-yaml-coverage`) | **Date**: 2026-12-03 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/056-screen2-yaml-coverage/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.
`.specify/feature.json` is repointed from `specs/055-reportportal-launch-enrichment` to this directory.
Planning does not switch the git checkout (`054-authorities-screen2-sanity`).
`specs/054-authorities-screen2-sanity/` and `specs/055-reportportal-launch-enrichment/` are not edited.

## Summary

Repair `dashboard.screen_2_service_targets` in `data/reshuyot/db_sanity.yaml` so `yaml.safe_load` succeeds, then teach `AuthoritiesStatusPage` to see and read the two blocks that repair exposes.

The file fails today at line 382: the `table_data` sequence is outdented (`ParserError: expected <block end>, but found '-'`). Indenting only that list would still drop the Screen 2 trend rows, because `final_grade_trend` and a second `data` key share the indent of `grade_trends`. PyYAML would keep the later `data` and leave `final_grade_trend` null. The repair nests `data` under `final_grade_trend` and nests `table_data` as a list. `grade_trends` stays null. The existing sibling `data` list of `{date, scores}` stays byte-for-value as it is. Numbers, Hebrew strings, `selected: true` on 23/06/2025, and `סניטצייה` are not rewritten.

`read_screen_2_metrics()` already returns `date`, `filters`, `sector_profile`, `protection_data`, `service_targets`, `grade_trends` (`None`), and `data`. This slice adds `final_grade_trend` (`{"data": [{English_Date, ציון_רשותי, optional selected}]}`) and `table_data` (rows keyed by `מחוז`). `screen_2_section_visible` returns true for those two sections when their visual is on Screen 2, and stays false for `title` and `grade_trends`. Extraction reuses phrase anchors, `_chart_host`, and `VisualTable.read_rows` (`הצג כטבלה` / `Show as a table`). No `sleep`, `wait_for_timeout`, or `networkidle`.

The existing walk compares a key only when its anchor is true, and it identifies object rows by `name`, then `date`, then `title`. Final-grade rows use `English_Date`. District rows use `מחוז`. Without a small test edit, the series collapses onto an empty `title` and a false anchor skips the new blocks while pytest still exits 0. `_row_identity` gains those two keys, and the test fails if either golden key was skipped. A tab helper is added only if a live run shows the visual is hidden behind a control.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: `pytest`, `PyYAML`, Playwright through the existing `authorities_status_dashboard` fixture. `VisualTable.read_rows` for a chart that is not already a grid. Existing Screen 2 phrase and chart-host helpers on `AuthoritiesStatusPage`. No new package.

**Storage**: `data/reshuyot/db_sanity.yaml`, block `dashboard.screen_2_service_targets`. The page does not load it. No warehouse query and no `db/clients/` module.

**Testing**: `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v`. A local `yaml.safe_load` of the golden file is the parse gate. Screen 1, fleet smoke, and Hosen are not gates: those files are not edited.

**Target Platform**: Windows workstation; Chromium against the organizational Power BI portal.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML `data/reshuyot/db_sanity.yaml`. Sanity test `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`.

**Performance Goals**: N/A. One Screen 2 open, the existing date and filter selections, one extra Show-as-a-table read per new visual, and the existing read.

**Constraints**:

- Edit only `data/reshuyot/db_sanity.yaml`, `pages/authorities_status/page.py`, and the two spots in `test_screen2_sanity.py` named below. Do not edit Screen 1, other dashboards, `core/`, root `conftest.py`, smoke, or `docs/COVERAGE_CATALOG.md`.
- Do not switch git branches. Do not edit `specs/054-authorities-screen2-sanity/` or `specs/055-reportportal-launch-enrichment/`.
- Preserve `grade_trends: null` and the sibling `data` indent. Do not reflow unrelated YAML.
- Hebrew column roles and visual headings live on the page. Golden numbers, dates, and the selected date are not hardcoded on the page or in the test.
- `selected: true` is copied from the UI selection signal, read before Show-as-a-table when the export would drop it. It is not inferred from the slicer date.
- No `sleep`, no `wait_for_timeout`, no `page.wait_for_load_state("networkidle")`.
- Assertion text stays `<yaml path>: ui=... golden=...`. Paths start at `dashboard.screen_2_service_targets`.
- Comments and new Python identifiers stay English. Hebrew is limited to locator and column-role constants.
- A tab or view toggle is added only when the visual is not on the open Screen 2 page. `VisualTable` already performs Show-as-a-table and returns to the canvas.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `data/reshuyot/db_sanity.yaml` | EDIT | Indent `table_data`. Nest `final_grade_trend.data`. Leave `grade_trends` / sibling `data` and every value. |
| `pages/authorities_status/page.py` | EDIT | Anchors and readers for `final_grade_trend` and `table_data`. Existing Screen 2 keys stay. |
| `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` | EDIT | `_row_identity` learns `English_Date` and `מחוז`. Fail if those golden keys were skipped. Call a toggle only if one was added. |
| `docs/COVERAGE_CATALOG.md` | UNCHANGED | User file list excludes it. Screen 2 catalog rows will not name the new keys. |
| `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` | UNCHANGED | Screen 1 walk |
| `tests/ui/authorities_status_dashboard/` | UNCHANGED | `verify_freshness()` smoke |
| `core/` | NONE | Compose `VisualTable` |
| `specs/054-authorities-screen2-sanity/` | NONE | Closed reference. Its "do not edit the YAML" rule applied to that slice. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `AuthoritiesStatusPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. New reads compose `VisualTable` and the existing Screen 2 host helpers. `core/` is not edited.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `English_Date`, `ציון_רשותי`, `מחוז`, and the new visual headings stay on `pages/authorities_status/page.py`. The page does not load the YAML. Root `conftest.py` does not import the page.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. Screen 1 public methods and `test_screen1_sanity.py` stay. The Screen 2 test keeps its walk and message template. Fleet smoke is not the gate: Layer 0, Layer 2, and the fleet page are not edited. The two Screen 2 test edits keep the public fixture and the test name.
- **Page object discipline (IV)**: PASS. The test still calls `open_screen_2`, `select_screen_2_filter`, `wait_for_screen_2_idle`, `screen_2_section_visible`, and `read_screen_2_metrics`. New locators stay on the page. The test body does not grow Playwright locators.
- **Warehouse as source of truth (V)**: PASS for this slice. The source is the golden file under `tests/sanity/`, which feature 054 already established. No business SQL is added. The coverage catalog is not updated; see Complexity Tracking. No measure, slicer, or query changes.
- **Observability (VI)**: PASS. The sanity test stays a normal pytest test. CSV, screenshot, and trace hooks on the shared session stay. This slice does not remove them.
- **Extract shared behavior only (VII)**: PASS. No new generic reader. Column mapping and the selection stamp stay on the domain page. Assertion identity stays a private function in the Screen 2 test.

**Post-design re-check**: PASS. Phase 1 adds no `core/` edit, no Screen 1 edit, no SQL client, and no branch switch. `grade_trends` remains null in the data model. The test contract grows only by row identity and a not-skipped check for the two new keys. The catalog deferral stays justified by the user's file list and by the absence of a SQL measure change.

## Project Structure

### Documentation (this feature)

```text
specs/056-screen2-yaml-coverage/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── screen2-yaml-coverage.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py                         # additive anchors and readers
data/reshuyot/db_sanity.yaml                             # indent repair only
tests/sanity/authorities_status_dashboard/
  test_screen2_sanity.py                                 # row identity + not-skipped check
```

**Structure Decision**: Stay on the Authorities Status page and the Screen 2 sanity module from feature 054. Repair the golden document in place. Do not add a package, a fixture, or a second test.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Edit `test_screen2_sanity.py` even when no tab is required | `_row_identity` only knows `name`, `date`, and `title`. Fourteen `English_Date` rows would collapse to one empty `title` bucket. A false anchor skips the new keys and pytest still passes. The done criterion is a real compare of both new blocks. | Leaving the test untouched fails the series or ignores it. A new compare module under `tests/helpers/` is out of scope. Rewriting golden keys to `date` / `name` would change the schema the user named. |
| Leave `docs/COVERAGE_CATALOG.md` stale for the two new keys | The user limited files to the YAML, the page, and the Screen 2 test. This slice adds no SQL measure, slicer, or query. | A catalog edit would break the stated file list. The mapping for the existing Screen 2 keys remains accurate. |
| Keep `grade_trends: null` plus sibling `data` | Feature 054's reader and walk depend on that as-loaded shape. This slice must not "fix" that indent while nesting the new series. | Nesting the old `data` under `grade_trends` would make `read_screen_2_metrics()["data"]` fail the walk and would violate "preserve `grade_trends` (null)". |
| Page-local column roles (`ציון_רשותי`, `מחוז`, `סניטצייה`) | `VisualTable` returns header strings and must stay report-agnostic. | Putting Authorities headers in `core/components/visual_table.py` leaks this report into Layer 2. |

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — parse error, latent key collision, nesting, reader shape, selection signal, anchors, row identity, tabs.
- [data-model.md](./data-model.md) — loaded document, row shapes, reader dict, compare rules.
- [contracts/screen2-yaml-coverage.md](./contracts/screen2-yaml-coverage.md) — YAML repair, page methods, test edits.
- [quickstart.md](./quickstart.md) — files to touch and the two checks.

## Implementation notes for `/speckit-tasks`

- Repair YAML before depending on the sanity module. `load_sanity_data()` calls `yaml.safe_load` at collection/run time.
- Do not reindent `grade_trends` or its sibling `data` (the `{date, scores}` list through 23/06/2025).
- Nest the final-grade list as `final_grade_trend` → `data` → rows. Put the `table_data` sequence at the same dash column as `service_targets`.
- Add `_SCREEN_2_SECTION_LABELS` entries only after reading the live heading. Until a heading is known, visibility may use a distinct visual host: a chart whose export is one date plus one `ציון רשותי` column, and a grid/matrix whose first column is `מחוז` and that includes `ציון סופי`. Do not treat `מגמת ציון מחוזי` or `יעדי השירות` as these visuals.
- Map export headers on the page. A `DD/MM/YYYY` column becomes `English_Date`. A header that folds to `ציון רשותי` becomes `ציון_רשותי`. Leave `ללא ציון` as text. District headers stay the displayed strings, so `סניטצייה` matches the golden key when the visual shows that spelling.
- Stamp `selected: true` on at most one final-grade row, from `aria-selected` or the emphasized point, captured before `VisualTable.read_rows` if the table view clears it. Do not hardcode `23/06/2025`. Do not use the slicer value `10/03/2026`.
- `read_screen_2_metrics()` adds the two keys and still returns `grade_trends: None` and the multi-score `data` list.
- In the test, extend `_row_identity` after the `date` check: `English_Date`, then `מחוז`, then `title`. After the walk, if `final_grade_trend` or `table_data` is in the golden block and not in `checked`, raise `AssertionError` with `dashboard.screen_2_service_targets.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק`.
- Do not edit the YAML when a live number disagrees with it. The test fails and the file stays.
- Done when `yaml.safe_load` succeeds and `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v` passes with both new keys checked.

# Research: Screen 2 Golden YAML Repair and Remaining Readers

**Feature**: `056-screen2-yaml-coverage` | **Date**: 2026-12-03

## 1. Parse failure

- **Decision**: Treat the checked-in file as invalid until `table_data` is indented under `screen_2_service_targets`.
- **Rationale**: `yaml.safe_load` on `data/reshuyot/db_sanity.yaml` raises `ParserError: while parsing a block mapping ... expected <block end>, but found '-'` at line 382, column 3. `table_data:` sits at four spaces. The sequence dash sits at two spaces, which closes the open mapping illegally. The sanity test calls `yaml.safe_load` in `load_sanity_data()`, so collection of the new blocks never starts.
- **Alternatives considered**: Quote or comment the block (drops the golden rows). Move `table_data` to another top-level key (the walk only loads `dashboard.screen_2_service_targets`).

## 2. Latent `data` key collision

- **Decision**: Nest the new series as `final_grade_trend.data`. Leave the existing `data` key beside `grade_trends`.
- **Rationale**: From line 187, `grade_trends:` and `data:` share an indent, which is why feature 054 loads `grade_trends` as `None` and the trend rows as sibling `data`. From line 349, `final_grade_trend:` and a second `data:` share that same indent. PyYAML keeps the later duplicate key. Indenting `table_data` alone would make the file parse and would replace the `{date, scores}` list with the `{English_Date, ציון_רשותי}` list. `read_screen_2_metrics()["data"]` would then fail the legacy walk.
- **Alternatives considered**: Rename the new list to something other than `data` at the sibling indent (the user asked to nest it under `final_grade_trend`). Merge both series into one list (different row shapes; the legacy reader maps `date` + `scores`).

## 3. Values that stay

- **Decision**: Change indentation only. Do not edit numbers, Hebrew strings, key spellings, or `selected: true`.
- **Rationale**: The user required `grade_trends` to stay null and every existing value to stay. The final-grade row for `23/06/2025` is the only row with `selected: true`. The last point is the string `ללא ציון`. `table_data` uses `סניטצייה`, while the trend scores use `סניטציה`. Both spellings stay. The single district row remains `מחוז דרום`.
- **Alternatives considered**: Normalize the sanitation spelling (would break a future compare against the visual that uses the golden spelling). Drop `selected` until the UI is proven (the user said to preserve it).

## 4. Reader shape

- **Decision**: `read_screen_2_metrics()` keeps its current keys and adds:
  - `final_grade_trend`: `{"data": [{"English_Date", "ציון_רשותי", optional "selected": True}, ...]}`
  - `table_data`: `[{"מחוז", "ציון סופי", ...}, ...]`
  - `grade_trends`: still `None`
  - `data`: still the multi-score trend rows
- **Rationale**: The walk sends each golden key to `_assert_tree`. After the nest, the golden `final_grade_trend` value is a one-key mapping. The reader must return that mapping, not a bare list. `VisualTable.read_rows` returns header → cell strings. `assert_value` already parses grouped integers and floats and compares strings after bidi stripping, so the page may return display text. `ללא ציון` must stay text.
- **Alternatives considered**: Return a bare list for `final_grade_trend` (the walk would look for `English_Date` on a list). Parse every score to `float` inside the page (hides `ללא ציון` and duplicates `assert_value`).

## 5. How the new visuals are read

- **Decision**: Reuse Screen 2 extraction. Final-grade is a line-style visual: mark a host that is not the `מגמת ציון מחוזי` chart and not `יעדי השירות`, then `VisualTable.read_rows`. Map the `DD/MM/YYYY` column to `English_Date` and the authority-score header to `ציון_רשותי`. District data: if a visible grid already has a `מחוז` header, read that grid; otherwise Show-as-a-table on its host. Map headers as displayed text. Key rows by `מחוז`.
- **Rationale**: Feature 054 already composes `VisualTable` (`_SHOW_TABLE` is `הצג כטבלה` / `Show as a table`) and disambiguates the trend host from the service-target visual in `_trends_heading` / `_chart_host`. `core/components/visual_table.py` stays unchanged. Column names are the golden keys, so they are page-local roles, not golden numbers.
- **Alternatives considered**: A new Layer 2 reader (forbidden `core/` edit). Hardcoded locators for each score (duplicates the export headers and embeds values). Scrape SVG point labels (brittle; Show-as-a-table is the established path).

## 6. `selected: true`

- **Decision**: Record the selected final-grade point from the UI, then stamp `selected: true` on that `English_Date` only. Capture `aria-selected` or the single emphasized marker before `read_rows` when Show-as-a-table would clear it. Do not stamp a row when no signal exists.
- **Rationale**: The golden row carries a boolean. `assert_value` compares booleans with `is`. The Screen 2 slicer date is `10/03/2026`, which is outside this June 2025 series, so the slicer is the wrong signal. Hardcoding `23/06/2025` would embed a golden value.
- **Alternatives considered**: Always omit `selected` (the walk fails on the golden row that has it). Copy the flag from YAML inside the page (the page must not load the file). Treat every row as unselected (same failure).

## 7. Anchors

- **Decision**: `screen_2_section_visible("final_grade_trend")` and `("table_data")` are true when that visual's heading or distinct host is on the open Screen 2 page. `title` and `grade_trends` stay false. Other sections stay as feature 054 defined them. A locator error returns false.
- **Rationale**: The walk skips a key whose anchor is false. If the new anchors stay false, pytest can pass without reading the new golden data. Headings are copied from the live report into `_SCREEN_2_SECTION_LABELS` the same way `מגמת ציון מחוזי` was. Until that heading is confirmed, the host rules in decision 5 are enough to tell the visuals apart. Anchors do not contain scores or dates.
- **Alternatives considered**: Return true unconditionally (a missing visual would fail on an empty read even in an environment that never renders it). Reuse the `data` anchor (that heading is the other chart).

## 8. Test identity and silent skip

- **Decision**: Extend `_row_identity` in this order: `name`, `date`, `English_Date`, `מחוז`, else `title`. After the walk, if `final_grade_trend` or `table_data` is present in the golden block and absent from `checked`, raise `AssertionError` with `dashboard.screen_2_service_targets.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק`. Leave the existing `ui=` / `golden=` template on every other assertion.
- **Rationale**: `_assert_rows` indexes actual rows by the golden identity. Fourteen final-grade rows have neither `name` nor `date` nor `title`, so they all index as `""`. One district row can accidentally match through that empty key; a second district would not. The skip rule at the bottom of the test only calls `pytest.skip` when every key was skipped. A false anchor on the new keys alone does not fail. The user's done criterion is a pass that covers the new blocks. These two edits are the smallest change that makes that true. They are required even when no tab helper exists.
- **Alternatives considered**: Add `date` beside `English_Date` in the reader (identity is taken from the golden row, which does not have `date`). Change the golden key to `date` (the user named `English_Date`). Import Screen 1 helpers (forbidden, and they use the same `name`/`title` rule).

## 9. Tabs

- **Decision**: Do not add a tab or view toggle in the default design. Add one only if the visual is absent on the page `open_screen_2` already shows. The helper lives on `AuthoritiesStatusPage` and is called from the test before `read_screen_2_metrics`. It uses a visible role click and `wait_for_screen_2_idle`. It does not use `sleep`, `wait_for_timeout`, or `networkidle`.
- **Rationale**: Both blocks were added to `screen_2_service_targets`, the record for the page opened by the golden title. `VisualTable.read_rows` already switches a visual to a table and returns to the canvas. Feature 054's navigation roles (`tab`, `button`, `menuitem`, `option`, `link`) stay the pattern if a control is required.
- **Alternatives considered**: Always click a guessed Hebrew tab (embeds a label that may not exist and can change the filters). A second test that only reads the new blocks (the user wants the existing test to cover both).

## 10. Files that stay closed

- **Decision**: Do not edit Screen 1, smoke, `core/`, root `conftest.py`, Hosen, the coverage catalog, or specs 054 and 055. Do not switch branches.
- **Rationale**: The user named the file list. Constitution III's fleet gate applies when Layer 0, Layer 2, or a fleet navigation surface changes. None of those change. Constitution V's catalog rule applies when a measure, slicer, or query changes. None of those change. The catalog's Screen 2 table will omit the two new keys until a later edit; that deferral is recorded in the plan.
- **Alternatives considered**: Update the catalog in this slice (violates the file list). Re-run fleet smoke as a gate (no fleet code changes, and the user did not ask for that run).

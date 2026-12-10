# Feature Specification: Screen 2 Golden YAML Repair and Remaining Readers

**Feature Branch**: `054-authorities-screen2-sanity` (spec directory `056-screen2-yaml-coverage`; git checkout stays put)

**Created**: 2026-12-03

**Status**: Draft

**Input**: User description: "Fix `data/reshuyot/db_sanity.yaml` so `yaml.safe_load` succeeds, nest `final_grade_trend.data` so it does not overwrite `screen_2_service_targets.data`, nest `table_data` as a list, and add Screen 2 visibility checks and readers on `AuthoritiesStatusPage` for those blocks. Preserve `grade_trends: null` and every existing value. Reuse Screen 2 extraction. Do not touch Screen 1, other dashboards, `core/`, or root `conftest.py`."

## Clarifications

### Session 2026-12-03

- Q: Which git checkout should this slice use? → A: Stay on `054-authorities-screen2-sanity`. Spec directory is `056-screen2-yaml-coverage`. `.specify/feature.json` is repointed here. `specs/054-authorities-screen2-sanity/` and `specs/055-reportportal-launch-enrichment/` are not edited.
- Q: What is already implemented? → A: Feature 054 added `open_screen_2`, `select_screen_2_filter`, `wait_for_screen_2_idle`, `read_screen_2_metrics`, and `screen_2_section_visible` for `date`, `filters`, `sector_profile`, `protection_data`, `service_targets`, and sibling `data`. `grade_trends` is returned as `None`. The sanity walk lives in `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`.
- Q: Why does the golden file fail to load? → A: `yaml.safe_load` raises `ParserError` at `data/reshuyot/db_sanity.yaml` line 382: the `table_data` sequence is outdented. A second defect is latent: `final_grade_trend` and a new `data` key sit at the same indent, so a successful load would replace the existing trend `data` list.
- Q: What must the load look like after the fix? → A: `grade_trends` stays `null`. The existing `data` list of `{date, scores}` stays a sibling of `grade_trends`. `final_grade_trend` is a mapping whose only child is `data`, a list of `{English_Date, ציון_רשותי}` rows, with `selected: true` kept on the 23/06/2025 row. `table_data` is a list of district rows under `screen_2_service_targets`, keyed by `מחוז`. Numbers, Hebrew strings, and `סניטצייה` stay as written.
- Q: What does the reader return? → A: The existing keys stay. `final_grade_trend` is `{"data": [rows]}`. `table_data` is the district-row list. The page does not load the YAML and does not embed golden numbers or dates.
- Q: When may the test file change? → A: The walk already compares whatever `screen_2_section_visible` accepts. Two edits are required for the new blocks to be checked rather than skipped or collapsed: `_row_identity` must recognize `English_Date` and `מחוז`, and the test must fail if those golden keys were skipped. A tab or visual toggle is added only when the live page hides the visual. No other test edits.
- Q: What stays closed? → A: Screen 1, `tests/ui/authorities_status_dashboard/`, other dashboards, `core/`, root `conftest.py`, Hosen, and the 054/055 spec directories. No new SQL client. No `sleep`, `wait_for_timeout`, or `networkidle`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Golden file loads without dropping Screen 2 rows (Priority: P1)

A validation author loads `data/reshuyot/db_sanity.yaml`. The file parses. Screen 2 still has its original trend rows under `data`, and the new final-grade series and district table are present as their own keys.

**Why this priority**: The sanity module calls `yaml.safe_load` before it opens the report. Until the file parses, no Screen 2 check can run.

**Independent Test**: `yaml.safe_load` on `data/reshuyot/db_sanity.yaml` returns a document whose `dashboard.screen_2_service_targets` keeps `grade_trends is None`, a non-empty sibling `data` list of `{date, scores}`, `final_grade_trend.data` as the English-date series, and `table_data` as a list of district rows.

**Acceptance Scenarios**:

1. **Given** the checked-in file, **When** `yaml.safe_load` runs, **Then** it raises `ParserError` at the outdented `table_data` sequence.
2. **Given** the repaired file, **When** `yaml.safe_load` runs, **Then** it returns a document and does not replace `screen_2_service_targets.data` with the final-grade rows.
3. **Given** the repaired file, **When** the Screen 2 block is read, **Then** `grade_trends` is null, the 23/06/2025 final-grade row still has `selected: true`, and `table_data[0]["מחוז"]` is `מחוז דרום`.

---

### User Story 2 - Screen 2 read covers the new blocks (Priority: P1)

A validation author runs the existing Screen 2 sanity test. After the golden date and filters are applied, the page reads the final-grade series and the district table with the same Show-as-a-table path used for the existing trend visual, and the walk compares them.

**Why this priority**: A file that parses still skips any key whose anchor is false. The new blocks are uncovered until the page can see and read them.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v` passes, and `final_grade_trend` and `table_data` are compared rather than skipped.

**Acceptance Scenarios**:

1. **Given** Screen 2 is idle after the golden date and filters, **When** `read_screen_2_metrics()` runs, **Then** the dict still contains `date`, `filters`, `sector_profile`, `protection_data`, `service_targets`, `grade_trends` (`None`), and `data`, plus `final_grade_trend` and `table_data`.
2. **Given** the final-grade visual is on the page, **When** `screen_2_section_visible("final_grade_trend")` runs, **Then** it is true without embedding a golden score or date.
3. **Given** the district table is on the page, **When** `screen_2_section_visible("table_data")` runs, **Then** it is true. `title` and `grade_trends` stay false.
4. **Given** a final-grade row whose score is `ללא ציון`, **When** the walk compares it, **Then** the string matches after bidi marks are stripped. Numeric scores match as integers. `selected: true` matches only the row the UI marks as selected.
5. **Given** district rows, **When** the walk compares `table_data`, **Then** rows match on `מחוז` and every golden column is compared. Extra UI rows are ignored.

### Edge Cases

- The final-grade series contains both integers and the string `ללא ציון`. The reader must not coerce that string into a number.
- `selected: true` appears on one golden row. The page sets that flag from the live selection signal, read before Show-as-a-table if the table export drops it. The slicer date `10/03/2026` is not that signal, and `23/06/2025` is not hardcoded.
- `סניטצייה` on `table_data` is a different spelling from `סניטציה` on the trend scores. The reader keeps the header text the visual shows; the golden spelling is not rewritten.
- A missing visual still skips that block, except `final_grade_trend` and `table_data`: if they are in the golden block and the anchor is false, the test fails. A visible anchor with an empty read fails.
- If either visual sits behind a tab or a view toggle, the page adds the smallest toggle that reveals it and the test calls that helper before the read. Show-as-a-table stays inside `VisualTable`.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `yaml.safe_load` of `data/reshuyot/db_sanity.yaml` MUST succeed.
- **FR-002**: `final_grade_trend.data` MUST be nested so it does not overwrite `dashboard.screen_2_service_targets.data`.
- **FR-003**: `table_data` MUST be a list under `dashboard.screen_2_service_targets`.
- **FR-004**: `grade_trends` MUST remain null. Existing keys, numbers, and Hebrew strings MUST be unchanged, including `selected: true` on the 23/06/2025 final-grade row and the `סניטצייה` header.
- **FR-005**: `screen_2_section_visible` MUST answer for `final_grade_trend` and `table_data` from UI anchors or column roles. It MUST stay false for `title` and `grade_trends`. It MUST NOT embed golden values.
- **FR-006**: `read_screen_2_metrics()` MUST return `final_grade_trend` as `{"data": [...]}` with `English_Date` and `ציון_רשותי`, and `table_data` as district rows keyed by `מחוז`, together with every key it already returns.
- **FR-007**: Readers MUST reuse the Screen 2 Show-as-a-table / `VisualTable` / phrase-anchor patterns. They MUST NOT call `sleep`, `wait_for_timeout`, or `networkidle`.
- **FR-008**: The Screen 2 test MUST keep its assertion template (`<yaml path>: ui=... golden=...`). Paths stay under `dashboard.screen_2_service_targets`. Row identity MUST distinguish `English_Date` and `מחוז` so multi-row blocks are not collapsed onto `title`.
- **FR-009**: This slice MUST NOT edit Screen 1, other dashboards, `core/`, root `conftest.py`, or the 054 and 055 spec directories.

### Key Entities

- **Screen 2 service-targets record**: `dashboard.screen_2_service_targets`. Existing metrics plus `final_grade_trend` and `table_data`. `title` remains navigation-only.
- **Final-grade point**: One item of `final_grade_trend.data`. Fields `English_Date`, `ציון_רשותי` (number or `ללא ציון`), and optional `selected`.
- **District score row**: One item of `table_data`. Identity field `מחוז`. Remaining fields are the golden score columns.
- **Screen 2 reading**: Dict from `read_screen_2_metrics()` in the loaded YAML shape for the keys the walk checks.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: `core/portal` and `core/components` stay unchanged. Hebrew labels for the new visuals stay on `pages/authorities_status/page.py`.
- **AC-002**: `AuthoritiesStatusPage` keeps inheriting `ReportShell`. This slice does not re-implement login, catalog search, iframe wait, or last-refresh.
- **AC-003**: Screen 2 ready state stays the existing domain locator. New readers do not add a ready locator in `ReportShell`.
- **AC-004**: Screen 1 public methods keep their contracts. `read_screen_2_metrics` and `screen_2_section_visible` grow by the two new keys only.
- **AC-005**: The page composes `VisualTable`. It does not parse `data/reshuyot/db_sanity.yaml`.
- **AC-006**: Edits stay in `pages/authorities_status/page.py`, `data/reshuyot/db_sanity.yaml`, and, for row identity and the not-skipped check, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `yaml.safe_load` parses `data/reshuyot/db_sanity.yaml` with no error, `grade_trends is None`, and both `data` and `final_grade_trend.data` are non-empty lists with different row shapes.
- **SC-002**: `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v` passes, and the run compares `final_grade_trend` and `table_data` as well as the legacy Screen 2 blocks.
- **SC-003**: Screen 1 sanity, fleet smoke, and Hosen suites are not part of this slice and their files are not edited.

## Assumptions

- Both new visuals belong to the Screen 2 page already opened by `open_screen_2` (title `הערכת מצב רשויות - תמ"צ יעדי השירות`). A tab helper is added only if a live run shows the visual is hidden.
- The final-grade visual is a chart whose Show-as-a-table export has one date column and one authority-score column. The district block is a grid or a matrix with `מחוז` as the row key.
- The UI exposes a single selected final-grade point. The reader records it. The golden flag is not copied from the file into the page.
- `docs/COVERAGE_CATALOG.md` is left unchanged because this slice's file list does not include it. The Screen 2 catalog table will not mention the two new keys until a later doc edit.
- Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

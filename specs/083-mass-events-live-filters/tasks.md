---
description: "Task list for Mass Events live filter sanity"
---

# Tasks: Mass Events Live Filter Sanity

**Input**: Design documents from `/specs/083-mass-events-live-filters/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/mass-events-live-filters.md, contracts/test-matrix.md, quickstart.md

**Tests**: The sanity modules are the feature (spec.md FR-001 through FR-012, SC-001 through SC-007). The gate is `pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py tests/sanity/mass_events_dashboard/test_screen2_sanity.py -m sanity -v`. Fleet smoke is not a gate: `core/portal/` and `ReportShell` are not edited. The Mass Events freshness smoke test stays `dashboard.verify_freshness()` and is not edited.

**Organization**: Tasks follow user stories in spec.md, P1 stories first, then P2. US1 repairs calendar date selection. US2 proves the Eilat filter. US3 keeps YAML static keys and drops live expected numbers. US4 replaces snapshot compares with live consistency rules. US5 keeps known gaps and the smoke test unchanged. US2 depends on US1 because the unfiltered read happens after the date settles. US3 can start after Foundational and does not need the live calendar. US4 depends on US1, US2, and US3. US5 is a final off-limits check after the other stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, US3, US4, or US5 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/mass_events/page.py` (`MassEventsPage`)
- Configuration: `data/mass_events/dashboard_mass_events.yaml` (key `dashboard`)
- Suite: `tests/sanity/mass_events_dashboard/`
- Comparison: `tests/sanity/mass_events_dashboard/yaml_screen.py`
- Tests: `tests/sanity/mass_events_dashboard/test_screen1_sanity.py`, `tests/sanity/mass_events_dashboard/test_screen2_sanity.py`
- Fixture: `tests/sanity/mass_events_dashboard/conftest.py`
- Catalog: `docs/COVERAGE_CATALOG.md` (edit the existing Mass Events section; do not renumber existing sections)
- Contract: `specs/083-mass-events-live-filters/contracts/mass-events-live-filters.md`
- Matrix: `specs/083-mass-events-live-filters/contracts/test-matrix.md`
- OFF-LIMITS: `core/`, `tests/ui/mass_events_dashboard/`, `tests/helpers/` (no new module), `db/`, root `conftest.py`, `pages/marsal/`, `pages/authorities_status/`, `specs/082-mass-events-yaml-sanity/`, every other dashboard page and sanity suite, dashboard UI code

Do not add `pages/mass_events/__init__.py`. Comments inside functions stay English. Hebrew in `pages/mass_events/page.py` stays the existing `DASHBOARD_SEARCH_TERM`, the `_FILTER_NAMES` map, and the calendar month/weekday names required to click a day cell. Every other Hebrew string is an argument from the loaded block. The assertion sentence `העוגן לא נמצא ולכן הבלוק לא נבדק` lives only in `tests/sanity/mass_events_dashboard/yaml_screen.py`. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed live counts such as `90`, `7`, or `1` in the page or the tests. Do not click a reset control. Do not switch git branches. Do not add a DB client. Do not mock the live test. Do not rewrite dashboard title `תמ"ץ`/`תמ"צ`, `אלי"ן`/`איל"ן`, `"פעילות מלאה /שגרה"`, reversed start/end times, map legend colors, or the smoke test.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the page, YAML, helper, and tests that already exist

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/083-mass-events-live-filters"`. Git checkout stays `test/mass-events`. Do not edit `core/`, `tests/ui/mass_events_dashboard/`, `tests/helpers/`, `db/`, `specs/082-mass-events-yaml-sanity/`, or any dashboard other than Mass Events.
- [X] T002 [P] Inventory without editing. In `pages/mass_events/page.py`, confirm `apply_screen_filters` currently calls `_select_dropdown("date", str(date_value))`, `_FILTER_NAMES["date"]` is `בחר תאריך התחלה`, `_read_summary` iterates `summary` keys, and `_read_activity_group` adds `visible_rows_count` only when that key exists. In `data/mass_events/dashboard_mass_events.yaml`, confirm both screens still have `date: "23.12.2026 ומעלה"`, Screen 1 `summary.total_planned_activities: 90`, `full_activity.count: 90`, `full_activity.visible_rows_count: 7`, and Screen 2 summary counts `1` / `1` / `0`. In `tests/sanity/mass_events_dashboard/yaml_screen.py`, confirm `assert_screen_matches` exact-compares integer leaves and listed rows, and `_assert_value` already skips `null`. In `tests/sanity/mass_events_dashboard/test_screen1_sanity.py` and `test_screen2_sanity.py`, confirm each test indexes `block["title"]`, calls `apply_screen_filters(block)`, then `read_screen(block)` once. In `tests/ui/mass_events_dashboard/test_dashboard_smoke.py`, confirm the only act is `dashboard.verify_freshness()`.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Lock the reader-key contract so later YAML edits cannot raise `KeyError`

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Confirm required keys from `specs/083-mass-events-live-filters/data-model.md` against the current readers in `pages/mass_events/page.py` and `tests/sanity/mass_events_dashboard/yaml_screen.py`. The YAML after US3 MUST still contain dashboard `title`, `notice`, `screen_1_nature_center_activities`, `screen_2_mass_events`, `map_legend`; each screen `title`, `date`, `filters`, `summary`; Screen 1 `summary.total_planned_activities`; Screen 1 `activities_status.*.label` and `description`; Screen 1 `full_activity.visible_rows_count`; Screen 2 `summary.planned_events`, `upcoming_events`, `cancelled_events`; Screen 2 `events_status.*.label`, `description`, `planned_events`, `upcoming_events`, `cancelled_events`. Tests MUST still be able to index `block["title"]` and `golden[_SCREEN]`. Do not edit files in this task.
- [X] T004 [P] Confirm `pages/mass_events/page.py` `read_screen` still returns live `summary` values from the keys present in `block["summary"]`, and that `load_dashboard()` in `tests/sanity/mass_events_dashboard/yaml_screen.py` still returns the `dashboard` mapping. Record that `null` is already skipped by `_assert_value`. Do not edit files in this task.

**Checkpoint**: Foundation ready. User story implementation can begin. US3 may proceed in parallel with US1 after this checkpoint.

---

## Phase 3: User Story 1 - Date control matches the calendar (Priority: P1) 🎯 MVP

**Goal**: Default runs keep the dashboard current start date. A named day is selected through the ArcGIS calendar cell, including month navigation, and the page verifies the calendar closed and the displayed value updated.

**Independent Test**: `pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py -m sanity -v` opens Screen 1, leaves or confirms the current start date, and reads the displayed date back. The run does not search for `23.12.2026 ומעלה`.

### Implementation for User Story 1

- [X] T005 [US1] In `pages/mass_events/page.py`, add a calendar mapper that converts a `DD.MM.YYYY` day into the cell label `יום <weekday>, <day> ב<month> <year>`. Use Hebrew months `ינואר`, `פברואר`, `מרץ`, `אפריל`, `מאי`, `יוני`, `יולי`, `אוגוסט`, `ספטמבר`, `אוקטובר`, `נובמבר`, `דצמבר` and weekdays `יום ראשון` through `יום שבת`. Strip a trailing `ומעלה` before parsing. Do not put this mapper in `core/` or `tests/helpers/`.
- [X] T006 [US1] In `pages/mass_events/page.py`, add an explicit-day selector that opens the control named `בחר תאריך התחלה`, navigates the calendar month when the open month is not the target month, clicks the mapped day cell, confirms the calendar is closed, confirms the displayed value contains that day, then calls `wait_for_screen_idle`. A miss raises. Do not fall back to `_select_dropdown("date", ...)` or to searching for `23.12.2026 ומעלה`. Do not call `sleep`, `wait_for_timeout`, or `networkidle`.
- [X] T007 [US1] In `pages/mass_events/page.py`, change date apply so the default path does not force a past day. If the block date is missing, `null`, `today`, or already matches the painted current start date, leave the control unchanged and record the painted value. Keep `_select_dropdown` for the non-date filters. `apply_screen_filters` MUST NOT send `date` through `_select_dropdown`.
- [X] T008 [US1] In `tests/sanity/mass_events_dashboard/test_screen1_sanity.py`, after `open_screen(block["title"])`, settle the default current date through the page, record the painted date, and keep the existing Objective / Preconditions / Test Steps / Expected Result docstring sections. Do not embed `23.12.2026` or a live count in the test body.
- [X] T009 [P] [US1] In `tests/sanity/mass_events_dashboard/test_screen2_sanity.py`, apply the same default-date settle and painted-date record after `open_screen(block["title"])`. Keep the docstring sections. Do not embed `23.12.2026` or a live count in the test body.

**Checkpoint**: User Story 1 is functional. Default Screen 1 and Screen 2 paths keep the current start date. An explicit day can be selected through the calendar.

---

## Phase 4: User Story 2 - Eilat filter is applied and changes the live counts (Priority: P1)

**Goal**: Each screen records the unfiltered count, applies `אילת`, waits until idle, confirms the painted region, and only then reads the filtered count.

**Independent Test**: Each screen sanity test records unfiltered and filtered counts and asserts that `guidance_area` contains `אילת` after apply.

### Implementation for User Story 2

- [X] T010 [US2] In `pages/mass_events/page.py`, split date settle from filter apply so a test can read the screen after the date and before `guidance_area` `אילת`. Keep `apply_screen_filters(block)` as a full path if useful, and add a date-only and/or filters-only entry. Apply remaining YAML filters in key order. After Eilat, call `wait_for_screen_idle` and read `guidance_area` back. Do not click reset. Do not treat `כלל המחוזות` and the other all-items labels as skips.
- [X] T011 [US2] In `tests/sanity/mass_events_dashboard/test_screen1_sanity.py`, after the default date settles, read the unfiltered Screen 1, apply YAML filters including `אילת` from `block["filters"]["guidance_area"]`, wait until idle, confirm the painted region contains `אילת`, then read the filtered screen. Wrap open, date, unfiltered read, Eilat apply, and filtered read in `validation_step`.
- [X] T012 [P] [US2] In `tests/sanity/mass_events_dashboard/test_screen2_sanity.py`, apply the same unfiltered read, Eilat apply, idle wait, region confirm, and filtered read. Wrap those acts in `validation_step`.

**Checkpoint**: User Stories 1 and 2 both work. Both screens prove Eilat landed before the filtered read.

---

## Phase 5: User Story 3 - YAML keeps static configuration only (Priority: P1)

**Goal**: The YAML still names titles, labels, descriptions, filters, and bounds. Live counts and snapshot rows are no longer expected values. Required reader keys stay present.

**Independent Test**: `yaml.safe_load` returns both screens. Required keys used by the page and helper are still present. Compared numeric leaves are absent or `null`.

### Implementation for User Story 3

- [X] T013 [US3] Edit `data/mass_events/dashboard_mass_events.yaml`. Keep dashboard `title`, `notice`, both screen `title` values, `filters`, status `label` and `description`, participant bounds, and `map_legend` labels. Set both screen `date` values to `today` or `null`. Set Screen 1 `summary.total_planned_activities`, every `activities_status.*.count`, and `full_activity.visible_rows_count` to `null`. Set Screen 2 summary and group `planned_events`, `upcoming_events`, and `cancelled_events` to `null`. Remove snapshot `activities` and `events` identity lists, or set them to `[]`. Do not rewrite dashboard title `תמ"ץ`, Screen 2 label `פעילות מלאה /שגרה`, or any remaining out-of-scope string. Do not write live numbers back into the file.
- [X] T014 [US3] In `tests/sanity/mass_events_dashboard/yaml_screen.py`, keep `load_dashboard()` and static compares for titles, labels, descriptions, filters, notice, and legend labels. Skip `null` live leaves. Do not exact-compare `90`, `7`, Screen 2 count `1`, or snapshot activity/event identities. Tolerate missing or empty `activities` / `events` lists without `KeyError`. Keep the missing-anchor sentence `העוגן לא נמצא ולכן הבלוק לא נבדק`.
- [X] T015 [US3] From the repo root, run the YAML key check in `specs/083-mass-events-live-filters/quickstart.md`. Fail the task if a required key is missing or if Screen 1 still stores `total_planned_activities: 90`, `count: 90`, or `visible_rows_count: 7` as expected integers.

**Checkpoint**: YAML load succeeds. Reader keys remain. Live numbers are no longer the compared contract.

---

## Phase 6: User Story 4 - Live readings stay internally consistent (Priority: P1)

**Goal**: After Eilat, each screen asserts filter effect, card consistency, and visible-row membership from the live UI. An earlier start date, when selectable, returns a count `>=` the later current start date.

**Independent Test**: The Screen 1 and Screen 2 sanity tests after the Eilat filter.

### Implementation for User Story 4

- [X] T016 [US4] In `tests/sanity/mass_events_dashboard/yaml_screen.py`, add live rules that read `actual`, not YAML snapshot numbers: painted counts are integers `>= 0`; empty, `NaN`, and `undefined` fail; `filtered <= unfiltered`; if `unfiltered == 0` then `filtered == 0`; if `unfiltered > 0` and at least one unfiltered visible row is outside Eilat, then `filtered > 0` and `filtered < unfiltered`; if every unfiltered visible row is already Eilat, equality is accepted. Failure text names the screen path and the two live values.
- [X] T017 [US4] In `tests/sanity/mass_events_dashboard/yaml_screen.py`, add Screen 1 consistency rules: four category counts sum to `summary.total_planned_activities`; if the filtered total `> 0`, then `visible_rows_count > 0` and `visible_rows_count <=` filtered total; every visible filtered row has `guidance_area` `אילת`; every visible `activity_date` is on or after the selected start date; painted `participants` sit inside `participants_min`–`participants_max`. Keep static label and description compares.
- [X] T018 [P] [US4] In `tests/sanity/mass_events_dashboard/yaml_screen.py`, add Screen 2 consistency rules: planned, upcoming, and cancelled counts are non-negative; each status-group triple sums to the matching summary field; every visible event has `guidance_area` `אילת`; do not require exactly one Eilat event. Chronology may still be recorded as a finding. Do not rewrite painted times.
- [X] T019 [US4] In `tests/sanity/mass_events_dashboard/test_screen1_sanity.py`, after the filtered read, call the Screen 1 live rules. Keep notice and legend static compares. If the calendar mapper can select one earlier day, read the filtered count at that earlier start date, restore the current start date, and assert `earlier_count >= later_count`. If the earlier day cannot be selected, record `Blocked` rather than inventing a count. Do not embed live counts in the test body.
- [X] T020 [P] [US4] In `tests/sanity/mass_events_dashboard/test_screen2_sanity.py`, after the filtered read, call the Screen 2 live rules and the same earlier-date comparison when the calendar can select that day. Do not require a hardcoded Eilat event count.

**Checkpoint**: Snapshot numeric compares are gone. Both screens pass or fail from live consistency rules.

---

## Phase 7: User Story 5 - Out-of-scope gaps and smoke stay untouched (Priority: P2)

**Goal**: Known UI/YAML gaps and the freshness smoke test remain as they are.

**Independent Test**: Diff the smoke module and confirm the listed strings were not rewritten.

### Implementation for User Story 5

- [X] T021 [US5] Confirm `tests/ui/mass_events_dashboard/test_dashboard_smoke.py` still calls only `dashboard.verify_freshness()` inside one `validation_step`, and that `tests/ui/mass_events_dashboard/conftest.py` still binds `MassEventsPage`. Do not edit those files.
- [X] T022 [P] [US5] Confirm this slice did not rewrite dashboard title `תמ"ץ`/`תמ"צ` in `data/mass_events/dashboard_mass_events.yaml` or `pages/mass_events/page.py`, did not repair Screen 2 label `פעילות מלאה /שגרה`, did not rewrite reversed start/end times, did not change map legend color checks, and did not add a corrected `אלי"ן`/`איל"ן` spelling. If snapshot rows were removed, that spelling is simply no longer a compared leaf.
- [X] T023 [P] [US5] Confirm `core/`, `db/`, `tests/helpers/`, root `conftest.py`, `specs/082-mass-events-yaml-sanity/`, and every other dashboard stayed unchanged. Confirm no `db/clients/mass_events.py` was added and the live tests were not mocked.

**Checkpoint**: Out-of-scope gaps and the smoke contract are unchanged.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Catalog, live gate, and the required run report

- [X] T024 Update the Mass Events section in `docs/COVERAGE_CATALOG.md` so it describes live date settle, Eilat apply, and consistency checks against `data/mass_events/dashboard_mass_events.yaml`. Keep existing catalog rows. Do not renumber other sections.
- [X] T025 From the repo root, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py tests/sanity/mass_events_dashboard/test_screen2_sanity.py -m sanity -v`. If date selection or Eilat apply fails, fix `pages/mass_events/page.py` and rerun. If a live rule is wrong, fix `tests/sanity/mass_events_dashboard/yaml_screen.py` or the screen tests and rerun. Do not write live counts back into the YAML. Do not mark known out-of-scope gaps as repaired.
- [X] T026 Fill `Actual` and `Status` in `specs/083-mass-events-live-filters/contracts/test-matrix.md` from the T025 run. Record the displayed date, unfiltered and filtered counts, Screen 1 visible row count, passed checks, and remaining known gaps. Do not invent hidden rows or warehouse values.
- [X] T027 Run the quickstart YAML key check and page import check in `specs/083-mass-events-live-filters/quickstart.md`. Confirm `pages/mass_events/page.py` still imports and both screen tests were re-run.

**Checkpoint**: The live gate has been executed and the run report exists.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - US1 (calendar date) is the MVP and should land first
  - US3 (YAML static keys) can proceed in parallel with US1 after Foundational
  - US2 depends on US1
  - US4 depends on US1, US2, and US3
  - US5 depends on the edits from US1–US4 being present so the off-limits check is meaningful
- **Polish (Final Phase)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) — No dependencies on other stories
- **User Story 2 (P1)**: Depends on US1 date settle before the unfiltered read
- **User Story 3 (P1)**: Can start after Foundational (Phase 2) — Independent of the live calendar
- **User Story 4 (P1)**: Depends on US1, US2, and US3
- **User Story 5 (P2)**: Depends on US1–US4 edits being in place

### Within Each User Story

- Page methods before the tests that call them
- YAML key retention before helper rules that read those keys
- Unfiltered read before Eilat apply before filtered assertions
- Story complete before moving to the next dependent priority

### Parallel Opportunities

- T001 and T002 can run in parallel
- T003 and T004 can run in parallel
- After T007, T008 and T009 can run in parallel
- After T010, T011 and T012 can run in parallel
- T013 and the start of US1 can overlap after Foundational, but T014 should follow T013
- T017 and T018 can run in parallel after T016
- T019 and T020 can run in parallel after the helper rules exist
- T021, T022, and T023 can run in parallel

---

## Parallel Example: User Story 1

```bash
# After the calendar mapper and default-date path exist in pages/mass_events/page.py:
Task: "Update Screen 1 default-date settle in tests/sanity/mass_events_dashboard/test_screen1_sanity.py"
Task: "Update Screen 2 default-date settle in tests/sanity/mass_events_dashboard/test_screen2_sanity.py"
```

## Parallel Example: User Story 2

```bash
# After date/filter apply is split in pages/mass_events/page.py:
Task: "Add Screen 1 unfiltered/Eilat/filtered flow in tests/sanity/mass_events_dashboard/test_screen1_sanity.py"
Task: "Add Screen 2 unfiltered/Eilat/filtered flow in tests/sanity/mass_events_dashboard/test_screen2_sanity.py"
```

## Parallel Example: User Story 4

```bash
# After shared filter-effect rules exist in tests/sanity/mass_events_dashboard/yaml_screen.py:
Task: "Add Screen 1 consistency rules in tests/sanity/mass_events_dashboard/yaml_screen.py"
Task: "Add Screen 2 consistency rules in tests/sanity/mass_events_dashboard/yaml_screen.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Default Screen 1 run keeps the current start date and does not search for `23.12.2026 ומעלה`
5. Continue to Eilat, YAML, and live rules

### Incremental Delivery

1. Complete Setup + Foundational → reader-key contract locked
2. Add User Story 1 → calendar/default date works
3. Add User Story 3 → YAML no longer stores live expected numbers
4. Add User Story 2 → Eilat apply is proved on both screens
5. Add User Story 4 → live consistency rules replace snapshot compares
6. Add User Story 5 → confirm gaps and smoke stayed untouched
7. Polish → catalog, live gate, run report

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1, then User Story 2
   - Developer B: User Story 3
3. After US1–US3: User Story 4, then User Story 5, then Polish

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- The live pytest gate belongs to implement, not to task generation
- Do not add a DB connection, mock the live test, or modify dashboard UI code
- Fleet smoke is not required: `core/` is not edited

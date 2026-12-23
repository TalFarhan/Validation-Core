---
description: "Task list for Mass Events dashboard YAML sanity"
---

# Tasks: Mass Events Dashboard YAML Sanity

**Input**: Design documents from `/specs/082-mass-events-yaml-sanity/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/mass-events-yaml-sanity.md, contracts/test-matrix.md, quickstart.md

**Tests**: The sanity modules are the feature (spec.md FR-005 through FR-009, SC-003). The gate is `pytest tests/sanity/mass_events_dashboard/ -m sanity -v`. Fleet smoke is not a gate: `core/portal/` and `ReportShell` are not edited. The Mass Events freshness smoke test stays `dashboard.verify_freshness()` and is not edited.

**Organization**: Tasks follow user stories in spec.md, P1 stories first, then P2. US1 makes the golden file and `MassEventsPage` usable. US2 compares Screen 1. US3 compares Screen 2. US5 keeps the smoke suite unchanged. US4 adds notice and map-legend checks. US2 depends on US1. US3 depends on US1 and on the shared page methods added in US2. US4 depends on US1 and extends the Screen 1 test. US5 depends on US1 because the smoke fixture constructs `MassEventsPage`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, US3, US4, or US5 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/mass_events/page.py` (`MassEventsPage`)
- Golden record: `data/mass_events/dashboard_mass_events.yaml` (key `dashboard` only; do not edit)
- Suite: `tests/sanity/mass_events_dashboard/`
- Comparison: `tests/sanity/mass_events_dashboard/yaml_screen.py`
- Tests: `tests/sanity/mass_events_dashboard/test_screen1_sanity.py`, `tests/sanity/mass_events_dashboard/test_screen2_sanity.py`
- Fixture: `tests/sanity/mass_events_dashboard/conftest.py`
- Catalog: `docs/COVERAGE_CATALOG.md` (append one Mass Events section; do not renumber existing sections)
- Contract: `specs/082-mass-events-yaml-sanity/contracts/mass-events-yaml-sanity.md`
- Matrix: `specs/082-mass-events-yaml-sanity/contracts/test-matrix.md`
- OFF-LIMITS: `core/`, `tests/ui/mass_events_dashboard/`, `tests/helpers/` (no new module), `db/`, root `conftest.py`, `data/mass_events/dashboard_mass_events.yaml`, `pages/marsal/`, `pages/authorities_status/`, `specs/081-marsal-row-pair-read/`, every other dashboard page, golden file, and sanity suite

Do not add `pages/mass_events/__init__.py`. Comments inside functions stay English. Hebrew in `pages/mass_events/page.py` stays the existing `DASHBOARD_SEARCH_TERM` (`תמ"צ אירועים המוניים`, `צ` U+05E6) plus the filter-key to accessible-name map discovered on the live report. Every other Hebrew string is an argument from the loaded block. The assertion sentence `העוגן לא נמצא ולכן הבלוק לא נבדק` lives only in `tests/sanity/mass_events_dashboard/yaml_screen.py`. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed golden numbers, dates, filter values, row text, or legend labels in the page or the tests. Do not click a reset control. Do not switch git branches. Do not invent the 83 unlisted Screen 1 rows. An empty UI value, `NaN`, `undefined`, or a different real number does not replace a golden leaf in `data/mass_events/dashboard_mass_events.yaml`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the page, smoke suite, and golden shape that already exist

- [ ] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/082-mass-events-yaml-sanity"`. Git checkout stays `main`. Do not edit `core/`, `tests/ui/mass_events_dashboard/`, `tests/helpers/`, `db/`, `data/mass_events/dashboard_mass_events.yaml`, `specs/081-marsal-row-pair-read/`, or any dashboard other than Mass Events.
- [ ] T002 [P] Inventory without editing. In `pages/mass_events/page.py`, confirm `MassEventsPage` subclasses `ReportShell`, `DASHBOARD_SEARCH_TERM` is `תמ"צ אירועים המוניים`, `_bypass_secondary_auth` calls `bypass_secondary_auth`, and `ast.parse` currently raises `IndentationError` because `self.url` is at column 0. In `tests/ui/mass_events_dashboard/test_dashboard_smoke.py`, confirm the only act is `dashboard.verify_freshness()` inside one `validation_step`. In `tests/ui/mass_events_dashboard/conftest.py`, confirm `dashboard = bind_dashboard(MassEventsPage)`. In `data/mass_events/dashboard_mass_events.yaml`, confirm `yaml.safe_load` returns `dashboard` with keys `title`, `notice`, `screen_1_nature_center_activities`, `screen_2_mass_events`, and `map_legend`. Confirm Screen 1 `filters` key order is `guidance_area`, `district`, `sub_district`, `authority`, `participants_min`, `participants_max`, `defense_policy`, `event_status`, `institution`, and Screen 2 uses the same filter keys. Confirm `core/components/slicer.py` `Slicer.select` does not click clear-all, `core/components/kpi.py` `KPI.number(title)` raises `ValueError` on an empty string, and `core/components/visual_table.py` `read_rows` returns `list[dict[str, str]]`. Do not edit those Layer 2 files.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Sanity package the screen tests import, and the YAML loader

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T003 Create `tests/sanity/mass_events_dashboard/__init__.py` (empty package marker, same as `tests/sanity/marsal_dashboard/__init__.py`). Create `tests/sanity/mass_events_dashboard/conftest.py` with `dashboard = bind_dashboard(MassEventsPage)` imported from `pages.mass_events.page` and `tests.helpers.dashboard_fixture`. Do not pass a second fixture name. Do not edit `tests/ui/mass_events_dashboard/conftest.py` or `tests/helpers/dashboard_fixture.py`.
- [ ] T004 [P] Create `tests/sanity/mass_events_dashboard/yaml_screen.py`. Add `load_dashboard() -> dict` that reads `data/mass_events/dashboard_mass_events.yaml` with `yaml.safe_load` and returns the `dashboard` mapping, raising `AssertionError` if that key is not a mapping. Add `_plain`, `_fold_quotes`, integer/string compare helpers, `null` skip, and golden `...` prefix match as specified in `specs/082-mass-events-yaml-sanity/contracts/mass-events-yaml-sanity.md`. Failure text is `<yaml path>: ui=... golden=...`. Missing visible anchor text includes `העוגן לא נמצא ולכן הבלוק לא נבדק`. Do not import authorities or Marsal helpers. Do not load the YAML from `pages/mass_events/page.py`.

**Checkpoint**: The package exists. The page still does not import.

---

## Phase 3: User Story 1 - Golden file loads and the page can open (Priority: P1) 🎯 MVP

**Goal**: `yaml.safe_load` returns `dashboard`, and `from pages.mass_events.page import MassEventsPage` succeeds.

**Independent Test**: From the repo root, `.\.venv\Scripts\python.exe -c "import yaml, pathlib; d=yaml.safe_load(pathlib.Path('data/mass_events/dashboard_mass_events.yaml').read_text(encoding='utf-8')); assert set(d['dashboard'])>={'title','notice','screen_1_nature_center_activities','screen_2_mass_events','map_legend'}"` and `.\.venv\Scripts\python.exe -c "from pages.mass_events.page import MassEventsPage; print(MassEventsPage.DASHBOARD_SEARCH_TERM)"` both succeed.

### Implementation for User Story 1

- [ ] T005 [US1] In `pages/mass_events/page.py`, indent `self.url = settings.LOGIN_URL or settings.DASHBOARD_URL` so it is inside `__init__` after `super().__init__(page)`. Keep the URL expression. Keep `DASHBOARD_SEARCH_TERM`, `_report_ready_locator`, and `_bypass_secondary_auth` unchanged. Update the module docstring so it no longer claims the page has no slicers or KPIs once later stories add those methods; in this task the docstring may stay until T008. Do not change the catalog search term from `צ` to `ץ`.
- [ ] T006 [US1] From the repo root, run `.\.venv\Scripts\python.exe -c "import ast, pathlib; ast.parse(pathlib.Path('pages/mass_events/page.py').read_text(encoding='utf-8')); from pages.mass_events.page import MassEventsPage; assert MassEventsPage.DASHBOARD_SEARCH_TERM"`. Fail the task if import fails. Then run the YAML load command from the Independent Test above. Do not edit `data/mass_events/dashboard_mass_events.yaml`.
- [ ] T007 [US1] Confirm `tests/ui/mass_events_dashboard/conftest.py` can still import `MassEventsPage` after T005. Do not edit `tests/ui/mass_events_dashboard/test_dashboard_smoke.py` or `tests/ui/mass_events_dashboard/conftest.py`.

**Checkpoint**: The golden file loads and the page imports. No screen reader is asserted yet.

---

## Phase 4: User Story 2 - Screen 1 matches the nature-center snapshot (Priority: P1)

**Goal**: One sanity test opens Screen 1 by YAML title, applies that screen's date and filters, reads one dict in the YAML shape, compares it, and runs Screen 1 derived rules.

**Independent Test**: `.\.venv\Scripts\python.exe -m pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py -m sanity -v`

### Tests for User Story 2

- [ ] T008 [US2] Create `tests/sanity/mass_events_dashboard/test_screen1_sanity.py` with `@pytest.mark.sanity` `test_mass_events_screen1_matches_golden(dashboard)`. Docstring sections: Objective, Preconditions, Test Steps, Expected Result. Inside `validation_step` blocks the body calls `dashboard.navigate()` if needed, `open_screen(block["title"])`, `apply_screen_filters(block)`, `wait_for_screen_idle(block["title"])`, `read_screen(block)`, `assert_screen_matches`, and `assert_screen1_derived_rules`. Load `dashboard.screen_1_nature_center_activities` through `yaml_screen.py`. Do not put locators, golden numbers, or Hebrew literals in the test body. The test may fail until T009–T011 land.

### Implementation for User Story 2

- [ ] T009 [US2] In `pages/mass_events/page.py`, add `_quote_variants`, `open_screen(self, title: str)`, `wait_for_screen_idle(self, title: str)`, `apply_screen_filters(self, block: dict)`, and `read_screen(self, block: dict)` as specified in `specs/082-mass-events-yaml-sanity/contracts/mass-events-yaml-sanity.md`. `open_screen` uses the passed title. `wait_for_screen_idle` hides a visible `[class*='spinner'], [aria-busy='true']` node, then requires the screen title. `apply_screen_filters` applies `date` first, then `filters` in YAML key order; a list is one selection per item; `participants_min` / `participants_max` set the range; wait idle after every selection; do not click reset; do not treat all-items labels as skips. Put the YAML-key to accessible-name map on this page after reading the live controls. Compose Layer 2 `Slicer`, `KPI`, and `VisualTable` with strings from the block or that map. `read_screen` returns `date`, `filters`, `summary`, and `activities_status` in the Screen 1 YAML shape, including `visible_rows_count` and listed activity rows. The page does not load the YAML and does not compare. Do not call `sleep`, `wait_for_timeout`, or `networkidle`. Do not edit `core/`.
- [ ] T010 [US2] In `tests/sanity/mass_events_dashboard/yaml_screen.py`, add `assert_screen_matches(actual, golden, path)` for a Screen 1 block: compare `date`, `filters`, `summary`, category `label` / `description` / `count`, `visible_rows_count`, and every listed activity field. Match activity rows by `institution` + `activity` + `activity_date` + `participants`. Extra UI rows on a non-empty golden list do not fail. A missing golden row fails. A category `count` of `0` with a painted data row fails. Add `assert_screen1_derived_rules(actual, golden, path)` for category-count sum, `guidance_area` membership, participant range, and defense-policy match. Do not invent unlisted rows.
- [ ] T011 [US2] From the repo root, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py -m sanity -v`. If a painted value disagrees with the YAML, leave `data/mass_events/dashboard_mass_events.yaml` unchanged and record the mismatch. If the reader is wrong, fix `pages/mass_events/page.py` or `tests/sanity/mass_events_dashboard/yaml_screen.py` and rerun. Do not mark hidden Screen 1 rows as passed.

**Checkpoint**: Screen 1 can be opened, filtered, read, and compared independently.

---

## Phase 5: User Story 3 - Screen 2 matches the mass-events snapshot (Priority: P1)

**Goal**: One sanity test opens Screen 2 by YAML title, applies that screen's date and filters, compares KPIs, status groups, and the one event row, and records the chronology finding without rewriting YAML.

**Independent Test**: `.\.venv\Scripts\python.exe -m pytest tests/sanity/mass_events_dashboard/test_screen2_sanity.py -m sanity -v`

### Tests for User Story 3

- [ ] T012 [P] [US3] Create `tests/sanity/mass_events_dashboard/test_screen2_sanity.py` with `@pytest.mark.sanity` `test_mass_events_screen2_matches_golden(dashboard)`. Same call sequence as T008, loading `dashboard.screen_2_mass_events`. After the snapshot compare, call `assert_screen2_derived_rules`. Do not put locators, golden numbers, or Hebrew literals in the test body. The test may fail until T013–T014 land.

### Implementation for User Story 3

- [ ] T013 [US3] In `pages/mass_events/page.py`, extend `read_screen` so a Screen 2 block returns `date`, `filters`, `summary` (`planned_events`, `upcoming_events`, `cancelled_events`), and `events_status` with each group's three counts, `label`, `description`, and event rows. Read every non-null event field named in `specs/082-mass-events-yaml-sanity/data-model.md`. Leave `null` golden fields unread or returned as painted values; the helper skips `null`. Reuse `open_screen`, `apply_screen_filters`, and `wait_for_screen_idle` from T009. Do not add a second filter walker.
- [ ] T014 [US3] In `tests/sanity/mass_events_dashboard/yaml_screen.py`, extend `assert_screen_matches` for Screen 2 counts and event rows. Match the event by `name`. Skip `excepted`, `notes`, and `open_area_or_structure` when the golden value is `null`. Add `assert_screen2_derived_rules(actual, golden, path)` for planned/upcoming/cancelled sums, `guidance_area` membership, participant range, defense-policy match against the group label, and chronology of `start_time` versus `end_time`. If painted times match the YAML and start is after end, record a Source Data Anomaly finding; do not fail the snapshot compare solely for that inversion; do not edit the YAML.
- [ ] T015 [US3] From the repo root, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/mass_events_dashboard/test_screen2_sanity.py -m sanity -v`. Leave the golden file unchanged on mismatch. Fix the reader or helper if the UI reading is empty or mis-shaped, then rerun.

**Checkpoint**: Screen 2 can be opened, filtered, read, and compared independently of Screen 1's table shape.

---

## Phase 6: User Story 5 - Smoke stays a freshness check (Priority: P1)

**Goal**: The Mass Events smoke suite still only verifies last-refresh, and `core/` still has no Mass Events labels.

**Independent Test**: Read `tests/ui/mass_events_dashboard/test_dashboard_smoke.py` and confirm the body is `dashboard.verify_freshness()`. Optionally run `.\.venv\Scripts\python.exe -m pytest tests/ui/mass_events_dashboard/ -m sanity -v`.

### Implementation for User Story 5

- [ ] T016 [US5] Confirm `tests/ui/mass_events_dashboard/test_dashboard_smoke.py` still calls only `dashboard.verify_freshness()` inside one `validation_step`, and `tests/ui/mass_events_dashboard/conftest.py` still exposes fixture `dashboard`. Do not edit either file.
- [ ] T017 [P] [US5] Confirm `core/portal/page.py` and `core/components/` contain no Mass Events titles, filter names, or YAML paths. Do not edit `core/`.
- [ ] T018 [US5] From the repo root, run `.\.venv\Scripts\python.exe -m pytest tests/ui/mass_events_dashboard/ -m sanity --collect-only` and confirm the smoke test is collected. If portal credentials are available, run `.\.venv\Scripts\python.exe -m pytest tests/ui/mass_events_dashboard/ -m sanity -v`. A freshness failure is a smoke result, not a reason to edit the smoke body.

**Checkpoint**: Smoke remains a one-line freshness check.

---

## Phase 7: User Story 4 - Notice, titles, and map legend are visible (Priority: P2)

**Goal**: After the report is open, the notice, both screen titles, and the map legend labels from the YAML are visible. Unqueryable markers are `Blocked`.

**Independent Test**: Screen 1 sanity includes notice and legend. Screen 2 sanity already asserts its title through `open_screen`. Marker glyph checks may be `Blocked`.

### Implementation for User Story 4

- [ ] T019 [US4] In `pages/mass_events/page.py`, add `read_notice(self) -> str` and `read_map_legend(self) -> dict`. `read_notice` returns the painted notice text. `read_map_legend` returns painted legend labels for mass events, nature-center reports, and current defense policy. If a marker cannot be queried, return the label text and omit the marker so the helper can mark that check `Blocked`. Do not invent marker colors. Do not load the YAML.
- [ ] T020 [US4] In `tests/sanity/mass_events_dashboard/yaml_screen.py`, add `assert_notice_matches(actual, golden)` and `assert_map_legend_matches(actual, golden)`. Compare legend labels. If a golden marker is present and the reading has no marker, record `Blocked` rather than a pass or a fabricated color. In `tests/sanity/mass_events_dashboard/test_screen1_sanity.py`, after navigate, also read and compare `dashboard.notice` and `dashboard.map_legend` inside `validation_step`. Compare `dashboard.title` to the painted heading after open. Keep Hebrew strings out of the test body.
- [ ] T021 [US4] From the repo root, rerun `.\.venv\Scripts\python.exe -m pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py -m sanity -v`. Leave the golden file unchanged. Do not treat an unqueryable marker as a pass.

**Checkpoint**: Structure checks for notice, heading, titles, and legend text are in the suite.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Catalog, full gate, and leave-behind checks

- [ ] T022 [P] Append one Mass Events YAML sanity section to `docs/COVERAGE_CATALOG.md` with columns `מפתח ב-YAML` | `שיטה בדף` | `טסט`. Cover `title`, `notice`, both screens, filters, summaries, status groups, listed rows, and `map_legend`. Do not edit existing rows or renumber later sections.
- [ ] T023 From the repo root, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/mass_events_dashboard/ -m sanity -v`. Update `specs/082-mass-events-yaml-sanity/contracts/test-matrix.md` Actual and Status from that run. Classify each finding as App/UI Bug, Source Data Anomaly, or Display/UX Limitation. Keep Blocked rows for hidden Screen 1 activities, truncated suffixes that were not expanded, unqueryable markers, and edge cases whose inputs are not in the YAML.
- [ ] T024 Confirm `data/mass_events/dashboard_mass_events.yaml` is unchanged, `core/` is unchanged, `tests/ui/mass_events_dashboard/` is unchanged, and `specs/081-marsal-row-pair-read/` is unchanged. Confirm no new module was added under `tests/helpers/` and no `db/clients/mass_events.py` was added.
- [ ] T025 Run the quickstart checks in `specs/082-mass-events-yaml-sanity/quickstart.md`: YAML load, page import, and the sanity gate command. Do not switch git branches.

**Checkpoint**: The slice is documented, gated, and scoped.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational. MVP.
- **US2 (Phase 4)**: Depends on US1 because the page must import
- **US3 (Phase 5)**: Depends on US1 and on T009 shared page methods
- **US5 (Phase 6)**: Depends on US1 because smoke constructs `MassEventsPage`. Can run in parallel with US2/US3 after US1
- **US4 (Phase 7)**: Depends on US1 and on the Screen 1 test from US2
- **Polish (Phase 8)**: Depends on US2, US3, US4, and US5

### User Story Dependencies

- **User Story 1 (P1)**: After Foundational. No other story.
- **User Story 2 (P1)**: After US1.
- **User Story 3 (P1)**: After US1 and T009.
- **User Story 5 (P1)**: After US1. Independent of Screen 1/2 readers.
- **User Story 4 (P2)**: After US1 and T008.

### Within Each User Story

- Tests requested by the spec are written in the story phase and may fail until the page and helper exist
- Shared page methods before screen-specific reader extensions
- Snapshot compare before derived-rule classification
- Story complete before moving to the next dependent story

### Parallel Opportunities

- T002 can run with T001 after the pin is confirmed
- T004 can run with T003 (different files)
- T012 can start after T009 even while T011 is being diagnosed, because it is a different test file
- T017 can run with T016
- T022 can run with T023 only after the suite exists; catalog text does not depend on a green run
- US5 can run in parallel with US2 after US1

---

## Parallel Example: User Story 2

```bash
# After T009 lands, these are sequential because they share yaml_screen.py and the live page:
Task: "T010 add Screen 1 compare and derived rules in tests/sanity/mass_events_dashboard/yaml_screen.py"
Task: "T011 run pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py -m sanity -v"
```

## Parallel Example: User Story 3

```bash
# T012 is a different test file and can be drafted while Screen 1 is being stabilized,
# after T009 shared page methods exist:
Task: "T012 [P] [US3] Create tests/sanity/mass_events_dashboard/test_screen2_sanity.py"
```

## Parallel Example: User Story 5

```bash
Task: "T016 [US5] Confirm tests/ui/mass_events_dashboard/test_dashboard_smoke.py is unchanged"
Task: "T017 [P] [US5] Confirm core/ has no Mass Events labels"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: YAML loads and `MassEventsPage` imports
5. Demo the import and golden-key check if ready

### Incremental Delivery

1. Setup + Foundational → package and loader exist
2. US1 → page imports (MVP)
3. US2 → Screen 1 snapshot gate
4. US3 → Screen 2 snapshot gate
5. US5 → smoke unchanged
6. US4 → notice and legend
7. Polish → catalog, full gate, matrix update

### Parallel Team Strategy

With multiple developers after US1 and T009:

1. Developer A: US2 Screen 1
2. Developer B: US3 Screen 2 test file, then reader extension after T009
3. Developer C: US5 smoke confirmation

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to spec.md
- Each user story is independently testable with the command in its Independent Test
- Do not rewrite golden leaves from a live dump
- Commit after each task or logical group only if the user asks
- Stop at any checkpoint to validate the story independently

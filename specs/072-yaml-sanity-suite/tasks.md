---
description: "Task list for the rescue YAML sanity suite"
---

# Tasks: YAML Sanity Suite

**Input**: Design documents from `/specs/072-yaml-sanity-suite/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/, quickstart.md

**Tests**: This feature is the test suite. `tests/helpers/sanity_yaml/test_engine.py`, `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py`, and `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` are required. Fleet smoke is not a gate: `core/portal/`, `core/components/`, and `navigate` are not edited. `tests/ui/rescue_capabilities_dashboard/` is not edited. Its freshness command is a regression check because `pages/rescue_capabilities/page.py` changes.

**Organization**: US1 (P1) is the offline schema check, including the contracted golden shape. US2 (P1) is the walker, the rescue read, and the browser compare. US3 (P2) is `-k` and `--sanity-tag`. Checked tasks are already satisfied by the current tree. Unchecked tasks are the remaining work from the 2026-12-16 plan.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, or US3 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Engine: `tests/helpers/sanity_yaml/` (`loader.py`, `schema.py`, `normalize.py`, `compare.py`, `plugin.py`, `test_engine.py`)
- Page: `pages/rescue_capabilities/page.py` (`RescueCapabilitiesPage`)
- Golden record: `data/rescue/db_sanity.yaml`
- Suite: `tests/sanity/rescue_capabilities_dashboard/`
- Contracts: `specs/072-yaml-sanity-suite/contracts/sanity-yaml.md`, `sanity-compare.md`, `rescue-screen.md`
- OFF-LIMITS: `core/portal/`, `core/components/`, `tests/helpers/db_parity_engine.py`, `tests/helpers/dashboard_fixture.py`, root `conftest.py`, `tests/sanity/conftest.py` (do not create it), `tests/ui/rescue_capabilities_dashboard/`, `tests/sanity/authorities_status_dashboard/`, `tests/sanity/marsal_dashboard/`, every other sanity package, `pages/hosen_status/page.py`, `pages/authorities_status/page.py`, `specs/065-portal-shell-sanity/`, `docs/COVERAGE_CATALOG.md`, `db/`

Do not switch git branches. Checkout stays `test/rescue-dashborad`. Comments added in Python stay English. The engine package must not contain rescue captions, district names, or expected measures. Do not invent a score for bare `score:`. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not rename `db_sanity.yaml`. Leave `DASHBOARD_SEARCH_TERM` and `_report_ready_locator` unchanged. Do not call `Slicer.select`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the rescue page and golden file as they are

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/072-yaml-sanity-suite"`. Git checkout stays `test/rescue-dashborad`. Do not edit `specs/065-portal-shell-sanity/`, `core/`, or any path in OFF-LIMITS.
- [X] T002 [P] Inventory without editing. In `pages/rescue_capabilities/page.py`, confirm `RescueCapabilitiesPage` subclasses `ReportShell`, `DASHBOARD_SEARCH_TERM` is `כשירויות חילוץ במרחב האזרחי`, and `_report_ready_locator` is that title with `exact=True` inside `_report_frame()`. In `data/rescue/db_sanity.yaml`, confirm the live drift: `views.show_as_table` and representation `value: 1`, with labels, `score: null`, `card_titles`, `captions`, and `columns` still present. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Package and loader shared by the schema check and the browser compare

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create `tests/helpers/sanity_yaml/__init__.py` as a package docstring that states the module is report-agnostic. Do not import a page object. Do not put a rescue string in the file.
- [X] T004 Implement `load_dashboard(path: Path) -> dict` in `tests/helpers/sanity_yaml/loader.py`. Read UTF-8 YAML with `yaml.safe_load`. Return the `dashboard` mapping. Raise `AssertionError` with `schema: <path>: <rule>` when the file is missing, the root is not a mapping, or `dashboard` is missing or not a mapping. Do not import Playwright or a report page.

**Checkpoint**: A caller can load `data/rescue/db_sanity.yaml` and receive the `dashboard` mapping.

---

## Phase 3: User Story 1 - The YAML file is valid before the browser opens (Priority: P1) 🎯 MVP

**Goal**: `data/rescue/db_sanity.yaml` matches `specs/072-yaml-sanity-suite/contracts/sanity-yaml.md` and `specs/072-yaml-sanity-suite/data-model.md`. Placeholders are classified. The check does not open a browser.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -m sanity -v`

### Implementation for User Story 1

- [X] T005 [US1] Implement `validate_dashboard(document: dict) -> list[dict]` in `tests/helpers/sanity_yaml/schema.py` per `specs/072-yaml-sanity-suite/contracts/sanity-yaml.md`. Accept `null` and `"X"`. Reject any other placeholder token. Require `title`. Require `label` on a filter whose `value` is not `null`, and `label` plus `has_table` on every tab. Forbid `table` when `has_table` is false. Require `table.rows` when `has_table` is true. Accept views `composed_path` and `summary` with `aggregate: copy_when_single` only. Return placeholder records `{path, kind}` with `kind` of `skip` or `presence`. Raise `AssertionError` as `schema: <path>: <rule>` with no UI actual.
- [X] T006 [US1] Keep `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py` on the `sanity` marker with an Objective / Preconditions / Test Steps / Expected Result docstring. Do not request a `dashboard` fixture. Load `data/rescue/db_sanity.yaml` through `tests/helpers/sanity_yaml/loader.py`. Assert a `skip` record whose path ends in `score` and a `presence` record whose path ends in `execution_status`. Assert an in-memory `TODO` leaf and a non-null filter missing `label` each raise `schema:`.
- [X] T007 [US1] In `data/rescue/db_sanity.yaml` only, replace `tabs.mihaletz_02.table.views.show_as_table` with `views.drilldown` (`kind: composed_path`, `path_field: next_year_event_path`, `parts: [next_year_event, unit, authority, sub_district, district]`, `join: ", "`, `overrides.unit_size: "X"`) and `views.total` (`kind: summary`, `label: "סך הכל"`, `aggregate: copy_when_single`, `overrides.unit_size: "X"`). On both `event_breakdown` representation rows, rename `value: 1` to `percentage: 1`. Keep titles, filter and tab labels, concrete measures, `score: null`, `tags: [screen_1]`, `card_titles`, `captions`, and `columns`. Do not invent a score. Do not change `27`, `0`, `100.0`, or a Hebrew event string.
- [X] T008 [US1] In `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py`, also assert a `presence` record for `views.drilldown.overrides.unit_size` and for `views.total.overrides.unit_size`. From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -m sanity -v`. Pass means the restored file is accepted, `score` is `skip`, and those three presence records exist. This command must not open a browser. If it fails, fix `tests/helpers/sanity_yaml/schema.py` or `data/rescue/db_sanity.yaml` and run the same command once more. Do not start a third run.

**Checkpoint**: The schema test passes offline. User Story 1 is done without User Story 2.

---

## Phase 4: User Story 2 - One screen matches the golden file (Priority: P1)

**Goal**: After the non-null rescue filters are applied, summary cards, both tabs, the מחלץ table and its drilldown and total views, and both event graphs match `data/rescue/db_sanity.yaml`. A mismatch names path, expected, actual, and context.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -v`

### Tests for User Story 2

- [X] T009 [P] [US2] Keep text, integer, float, and percent normalization covered by `tests/helpers/sanity_yaml/test_engine.py` and implemented in `tests/helpers/sanity_yaml/normalize.py` per `specs/072-yaml-sanity-suite/contracts/sanity-compare.md`. Strip bidi marks `U+200E`, `U+200F`, `U+202A`, `U+202B`, `U+202C`. Fold gershayim to `"` and geresh to `'`. Collapse whitespace. Do not reverse RTL text. Integers are exact. Floats use absolute tolerance `0.01` when either side has a fractional part. `"100%"` and `100.0` both become 100. A representation `1` stays 1.
- [X] T010 [P] [US2] In `tests/helpers/sanity_yaml/test_engine.py`, extend `test_composed_path_and_summary_override` so the drilldown actual includes the source strings (`district`, `sub_district`, `authority`, `unit`, `current_year_event`, `next_year_event`, `execution_status`) plus the joined path field, and `unit_size` is a non-empty value other than `27`. The case must fail while `tests/helpers/sanity_yaml/compare.py` returns only overrides and the path for `composed_path`. Keep the module unmarked. Do not import Playwright. Do not weaken `0`, `""`, `"X"`, `1` versus `"100%"`, or the Hebrew path join.

### Implementation for User Story 2
- [X] T011 [US2] In `tests/helpers/sanity_yaml/compare.py`, change `_project` for `kind: composed_path` so it copies the source leaves, sets `path_field` to `parts` joined by `join`, then applies `overrides` (`"X"` and `null` included). `summary` / `copy_when_single` keeps copying the source row and setting `label`. Skip structural keys listed in `specs/072-yaml-sanity-suite/contracts/sanity-compare.md`, including `card_titles`, `captions`, and `columns`. A summary `label` stays compared. Do not import Playwright or a report page.
- [X] T012 [US2] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py -v`. Pass means every case in `tests/helpers/sanity_yaml/test_engine.py` passes, including the shared-field drilldown case from T010. If it fails, fix `tests/helpers/sanity_yaml/normalize.py` or `tests/helpers/sanity_yaml/compare.py` and run the same command once more. Do not weaken an expected value. Do not start a third run.
- [X] T013 [P] [US2] Keep `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` on the `sanity` marker, with `validation_step` around navigate, filter application, each read, and the compare, and the four-part docstring. Call `navigate`, `apply_screen_filters`, and `read_screen`. Pass context `{screen, tab, filters}` into `assert_matches`. Filters in the context are only entries whose `value` is not `null`. Do not embed `מחוז דרום`, `27`, or a year in an assertion.
- [X] T014 [P] [US2] Keep `dashboard = bind_dashboard(RescueCapabilitiesPage)` in `tests/sanity/rescue_capabilities_dashboard/conftest.py` using `tests.helpers.dashboard_fixture.bind_dashboard` and `pages.rescue_capabilities.page.RescueCapabilitiesPage`. Do not edit root `conftest.py`.
- [X] T015 [P] [US2] In `pages/rescue_capabilities/page.py` only, make `apply_screen_filters` and `_select_filter` follow `specs/072-yaml-sanity-suite/contracts/rescue-screen.md`. For each non-null filter, in YAML order: find a single-field `ul.TokensContainer` (`width <= 450` and `height <= 80`) for `label`; skip when the shell already contains `value`; click the shell, force-click the inner input, `fill` `value` with `force=True`, press Enter; if the chip is still absent, click a visible `li` whose text equals `value`; then Escape, `wait_for_dashboard_idle`, and require the shell text to contain `value`. Fail with `dashboard.filters.<id>: expected=<value> actual=missing stage=<input|option|chip> label=<label>`. `stage=option` includes the clicked shell box as `x,y,width,height`. Remove `wait_for_timeout` from this path, including `_pin_token_shell`, `_shell_has_value`, and `_outside_option`. Do not search `li` outside the token list, and do not click a popup opened while the shell has no active input. Do not call `Slicer.select`. Do not edit `core/`, `data/rescue/db_sanity.yaml`, Hosen, or Authorities. Do not write `מחוז דרום`, `נפת הבשור`, a tab caption, or `27` into the page. Leave `navigate`, `_report_ready_locator`, and `DASHBOARD_SEARCH_TERM` unchanged. Comments stay English.
- [X] T016 [US2] After T008, T012, and T015, run once `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k "summary_cards or tabs-saar or tabs-mihaletz_02 or graph_1_2026 or graph_2_2027" -v`. Pass means all five nodes get past filter application: the district chip is `מחוז דרום`, then the sub-district chip is `נפת הבשור`, and the canvas is no longer the unfiltered `17,243`. If a node fails, stop. Report the stage line and the clicked box. Do not invent a selector in that run. Do not change a concrete golden number. Do not start a second browser run. Do not start T017 or T023.
- [X] T017 [US2] Start only after T016 passes. From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/ui/rescue_capabilities_dashboard/ -m sanity -v`. Pass means freshness still succeeds with the unchanged ready locator in `pages/rescue_capabilities/page.py`. If it fails, fix only a regression from T015 and run the same command once more. Do not edit `tests/ui/rescue_capabilities_dashboard/`. Do not start a third run. Then run `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -v` once. Pass means every non-null leaf matches, `null` scores are skipped, `"X"` cells are present, and representation `percentage: 1` is not treated as 100. If it fails, fix the reader in `pages/rescue_capabilities/page.py` or the walker in `tests/helpers/sanity_yaml/compare.py`. Do not change a concrete golden number. Run that full-screen command once more. Do not start a third full-screen run.

**Checkpoint**: The full rescue screen test passes. User Story 2 does not require User Story 3.

---

## Phase 5: User Story 3 - A subset runs without the rest of the file (Priority: P2)

**Goal**: `-k` selects one screen, tab, or component. `--sanity-tag` selects blocks that carry that tag. Omitting the option runs every block.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k mihaletz_02 -v`

### Implementation for User Story 3

- [X] T018 [P] [US3] Keep `--sanity-tag` in `tests/helpers/sanity_yaml/plugin.py`. The option defaults to empty, and an empty value runs every block. A set value keeps parameters whose `tags` contain that string. Do not add a pytest marker. Do not put the option in root `conftest.py` or in a new `tests/sanity/conftest.py`.
- [X] T019 [P] [US3] Keep `tags: [screen_1]` on `screen_1_national_status` in `data/rescue/db_sanity.yaml`. T007 must not remove it.
- [X] T020 [P] [US3] In `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py`, prefix each parameter id with `screen_1_national_status-` while keeping the substrings `summary_cards`, `tabs-saar`, `tabs-mihaletz_02`, `graph_1_2026`, and `graph_2_2027`. `-k screen_1_national_status` must select every section. `-k mihaletz_02` must select only that tab. A `-k mihaletz_02` run must not call `read_screen` for `saar` or the graphs.
- [X] T021 [US3] In `tests/sanity/rescue_capabilities_dashboard/conftest.py`, keep `pytest_plugins = ["tests.helpers.sanity_yaml.plugin"]` and `bind_dashboard(RescueCapabilitiesPage)`.
- [X] T022 [US3] After T020, from the repo root run `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k mihaletz_02 --collect-only`, `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k screen_1_national_status --collect-only`, and `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity --sanity-tag screen_1 --collect-only`. The first lists only the `mihaletz_02` node. The second and third list every section of `screen_1_national_status`. These commands must not open a browser. If collection is wrong, fix the ids in `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` and run the same three commands once more.
- [X] T023 [US3] Start only after T016 passes. Run `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k mihaletz_02 -v` once. Pass means that tab matches the golden block and the other sections are not read. If it fails, fix the reader in `pages/rescue_capabilities/page.py` or the filter in `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` and run that command once more. Do not start a third browser run.

**Checkpoint**: Subset selection works. The full-file test from User Story 2 still collects every section when `-k` and `--sanity-tag` are omitted.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the slice stayed inside its files

- [X] T024 Confirm the diff for this slice edits only `tests/helpers/sanity_yaml/`, `pages/rescue_capabilities/page.py`, `data/rescue/db_sanity.yaml`, `tests/sanity/rescue_capabilities_dashboard/`, `.specify/feature.json`, `.cursor/rules/specify-rules.mdc`, and `specs/072-yaml-sanity-suite/`. Confirm OFF-LIMITS paths have no diff. Confirm `pages/rescue_capabilities/page.py` still has `DASHBOARD_SEARCH_TERM = "כשירויות חילוץ במרחב האזרחי"` and does not override `navigate`.
- [ ] T025 [P] Confirm `tests/helpers/sanity_yaml/` contains none of `מחוז דרום`, `נפת הבשור`, `אשכול`, `כשירויות חילוץ`, `סך הכל`, or `27` used as an expected measure. Confirm comments added in `pages/rescue_capabilities/page.py` and under `tests/helpers/sanity_yaml/` are English. Confirm the filter path in `pages/rescue_capabilities/page.py` has no `wait_for_timeout`.
- [X] T026 After T008 and T012, run the offline quickstart command from `specs/072-yaml-sanity-suite/quickstart.md`: `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -v`. Pass means both modules pass. Fleet smoke is not run: `core/portal/`, `core/components/`, and `pages/fleet_dashboard/` are unchanged.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Already done.
- **Foundational (Phase 2)**: Depends on Setup. Already done. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. T008 depends on T007. No browser.
- **User Story 2 (Phase 4)**: T010, T011, and T015 can start after Foundational, in parallel with T007. T012 depends on T011. T016 depends on T008, T012, and T015. T017 depends on T016 and does not start in the same run.
- **User Story 3 (Phase 5)**: T020 and T022 can start after the existing screen module. T023 depends on T016. Do not run T023 and T016 together.
- **Polish (Phase 6)**: T024 and T025 can start after the code edits. T026 depends on T008 and T012. T026 does not wait for a browser run.

### User Story Dependencies

- **User Story 1 (P1)**: After Foundational. Independent offline test. Restoring the golden shape unblocks the full-screen compare.
- **User Story 2 (P1)**: Browser gate after US1's restored file, the comparer fix, and the filter fix. Independently testable with the five node ids, then with the full screen file.
- **User Story 3 (P2)**: Collection is independent of the browser. The `-k mihaletz_02` browser run uses the same filter path as US2.

### Within Each User Story

- US1: schema and the current schema test are done. Restore the file, then extend the presence assertions and run the schema command.
- US2: extend the engine case so it fails on a dropped source field, then fix `compare.py`, then run the engine command. The page filter edit does not wait for the walker. The five-node browser command is one run and stops on a stage failure. Freshness and the full screen start only after that run passes.
- US3: prefix the node ids, prove collection without a browser, then run one tab only after the filter gate passes.

### Parallel Opportunities

- T010, T015, and T007 edit different files and can run together.
- T020 can run with T015. It must finish before T022.
- T024 and T025 can run together.
- T016 and T023 are browser runs. They do not run in parallel.

---

## Parallel Example: User Story 2

```bash
Task: "Extend tests/helpers/sanity_yaml/test_engine.py so composed_path must keep source fields"
Task: "Restore views.drilldown and views.total in data/rescue/db_sanity.yaml"
Task: "Align pages/rescue_capabilities/page.py with contracts/rescue-screen.md"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2 are already checked.
2. Complete T007 and T008.
3. **STOP and VALIDATE**: `pytest tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -m sanity -v` passes without a browser.

### Incremental Delivery

1. Setup + Foundational are done. The loader works.
2. User Story 1 restores the contracted golden file.
3. User Story 2 fixes the drilldown projection and the token filter, then compares one rescue screen.
4. User Story 3 proves one screen, one tab, or one tag can run alone.
5. Polish confirms the diff stayed inside the slice.

### Parallel Team Strategy

1. One person restores `data/rescue/db_sanity.yaml` (US1).
2. Another extends `tests/helpers/sanity_yaml/test_engine.py` and `tests/helpers/sanity_yaml/compare.py` (US2).
3. Another edits only `pages/rescue_capabilities/page.py` (US2).
4. The five-node browser gate starts only after T008, T012, and T015.

---

## Notes

- [P] tasks edit different files and do not need an unfinished task.
- [US1], [US2], and [US3] map to spec.md.
- Checked tasks are already in the tree. Do not redo them.
- User Story 1 is done when T008 passes.
- User Story 2 is done when T017 passes. T016 is the filter gate. A failure there stops the slice.
- User Story 3 collection is done when T022 passes. The tab browser run is T023.
- Concrete golden values stay. `score` stays null. `"X"` stays a presence check. Representation `percentage: 1` stays the number 1.
- Commit after each task or logical group only when the user asks for a commit.

---
description: "Task list for the rescue YAML sanity suite"
---

# Tasks: YAML Sanity Suite

**Input**: Design documents from `/specs/072-yaml-sanity-suite/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/, quickstart.md

**Tests**: This feature is the test suite. `tests/helpers/sanity_yaml/test_engine.py`, `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py`, and `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` are required. Fleet smoke is not a gate: `core/portal/`, `core/components/`, and `navigate` are not edited. `tests/ui/rescue_capabilities_dashboard/` is not edited; its freshness command is a regression check because `pages/rescue_capabilities/page.py` gains methods.

**Organization**: US1 (P1) is the offline schema check. US2 (P1) is the browser compare for `screen_1_national_status`. US3 (P2) adds `-k` ids and `--sanity-tag`. US2's browser gate waits for the reshaped golden file from US1. The page methods in US2 do not wait for US1. Phase 7 is the 2026-12-15 amendment: copy the Hosen and Authorities Smart Filter sequence onto the rescue page. The arrow probe is withdrawn. This amendment runs T027 and T028 only. Phases 1–6 stay as recorded.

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
- OFF-LIMITS: `core/portal/`, `core/components/`, `tests/helpers/db_parity_engine.py`, `tests/helpers/dashboard_fixture.py`, root `conftest.py`, `tests/sanity/conftest.py` (do not create it), `tests/ui/rescue_capabilities_dashboard/`, `tests/sanity/authorities_status_dashboard/`, `tests/sanity/marsal_dashboard/`, every other sanity package, `specs/065-portal-shell-sanity/`, `docs/COVERAGE_CATALOG.md`, `db/`

Do not switch git branches. Checkout stays `test/rescue-dashborad`. Comments added in Python stay English. The engine package must not contain rescue captions, district names, or expected measures. Do not invent a score for bare `score:`. Do not invent slicer or tab captions; copy them from the live report. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not rename `db_sanity.yaml`. Leave `DASHBOARD_SEARCH_TERM` and `_report_ready_locator` unchanged.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the rescue page and golden file as they are

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/072-yaml-sanity-suite"`. Git checkout stays `test/rescue-dashborad`. Do not edit `specs/065-portal-shell-sanity/`, `core/`, or any path in OFF-LIMITS.
- [X] T002 [P] Inventory without editing. In `pages/rescue_capabilities/page.py`, confirm `RescueCapabilitiesPage` subclasses `ReportShell`, `DASHBOARD_SEARCH_TERM` is `כשירויות חילוץ במרחב האזרחי`, and `_report_ready_locator` is that title with `exact=True` inside `_report_frame()`. In `data/rescue/db_sanity.yaml`, confirm `dashboard.screen_1_national_status` has filters `מחוז דרום` and `נפת הבשור` with `authority: null` and `unit: null`, `summary_cards` `27` / `0` / `27`, tab `saar` with `has_table: false`, tab `mihaletz_02` with `unit_size: 27` on `table.row_1` and `unit_size: "X"` on `drilldown_table_summary` and `total_row`, bare `score:` (null), and `event_breakdown` percentage `100.0` beside representation `percentage: 1`. In `tests/ui/rescue_capabilities_dashboard/conftest.py`, confirm `bind_dashboard(RescueCapabilitiesPage)`. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Package and loader shared by the schema check and the browser compare

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create `tests/helpers/sanity_yaml/__init__.py` as an empty package docstring that states the module is report-agnostic. Do not import a page object. Do not put a rescue string in the file.
- [X] T004 Implement `load_dashboard(path: Path) -> dict` in `tests/helpers/sanity_yaml/loader.py`. Read UTF-8 YAML with `yaml.safe_load`. Return the `dashboard` mapping. Raise `AssertionError` with `schema: <path>: <rule>` when the file is missing, the root is not a mapping, or `dashboard` is missing or not a mapping. Do not import Playwright or a report page.

**Checkpoint**: A caller can load `data/rescue/db_sanity.yaml` and receive the `dashboard` mapping.

---

## Phase 3: User Story 1 - The YAML file is valid before the browser opens (Priority: P1) 🎯 MVP

**Goal**: `data/rescue/db_sanity.yaml` matches `contracts/sanity-yaml.md`. Placeholders are classified. The check does not open a browser.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -m sanity -v`

### Implementation for User Story 1

- [X] T005 [US1] Implement `validate_dashboard(document: dict) -> list[dict]` in `tests/helpers/sanity_yaml/schema.py` per `specs/072-yaml-sanity-suite/contracts/sanity-yaml.md`. Accept `null` and `"X"`. Reject any other placeholder token. Require `title`. Require `label` on a filter whose `value` is not `null`, and `label` plus `has_table` on every tab. Forbid `table` when `has_table` is false. Require `table.rows` when `has_table` is true. Accept views `composed_path` and `summary` with `aggregate: copy_when_single` only, and require each `parts` entry to exist on the source row. Return placeholder records `{path, kind}` with `kind` of `skip` or `presence`. Raise `AssertionError` as `schema: <path>: <rule>` with no UI actual.
- [X] T006 [US1] Create `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py` with the `sanity` marker and an Objective / Preconditions / Test Steps / Expected Result docstring. Do not request a `dashboard` fixture. Load `data/rescue/db_sanity.yaml` through `tests/helpers/sanity_yaml/loader.py` and call `validate_dashboard`. Assert the result includes a `skip` record whose path ends in `score` and a `presence` record whose path ends in `execution_status`. In the same module, assert an in-memory document with a `TODO` leaf and a non-null filter missing `label` each raise `schema:`.
- [X] T007 [US1] Reshape `data/rescue/db_sanity.yaml` to the screen shape in `specs/072-yaml-sanity-suite/plan.md` and `data-model.md`. Keep every concrete number and Hebrew string from T002, including `unit_size: 27` on the source row, `unit_size: "X"` as a view override, `score: null`, legend `אימון חטיבה/גדוד`, and representation event `אימון רענון חטיבה/גדוד`. Replace duplicated drilldown and total copies with `table.rows` plus `views.drilldown` (`kind: composed_path`, parts `next_year_event`, `unit`, `authority`, `sub_district`, `district`, `join: ", "`, `path_field: next_year_event_path`) and `views.total` (`kind: summary`, `label: "סך הכל"`, `aggregate: copy_when_single`). Move filter values under `value`. Add `label` keys. Do not invent caption text in this task; a missing caption stays for T008.
- [X] T008 [US1] Open Rescue Capabilities and copy each visible slicer caption and each visible tab caption into the `label` fields of `data/rescue/db_sanity.yaml` for `district`, `sub_district`, `authority`, `unit`, `saar`, and `mihaletz_02`. Stop and report the six captions if the report cannot be opened. Do not guess `מחוז`, `נפה`, `רשות`, `יחידה`, or `סער`. Do not change any other leaf.
- [X] T009 [US1] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -m sanity -v`. Pass means the reshaped file is accepted and the in-memory rejections still fail the schema. This command must not open a browser. If it fails, fix `tests/helpers/sanity_yaml/schema.py` or the shape in `data/rescue/db_sanity.yaml` and run the same command once more. Do not invent a score. Do not start a third run.

**Checkpoint**: The schema test passes offline. User Story 1 is done without User Story 2.

---

## Phase 4: User Story 2 - One screen matches the golden file (Priority: P1)

**Goal**: After the non-null rescue filters are applied, summary cards, both tabs, the מחלץ table and its views, and both event graphs match `data/rescue/db_sanity.yaml`. A mismatch names path, expected, actual, and context.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -v`

### Implementation for User Story 2

- [X] T010 [P] [US2] Implement text, integer, float, and percent normalization in `tests/helpers/sanity_yaml/normalize.py` per `specs/072-yaml-sanity-suite/contracts/sanity-compare.md`. Strip bidi marks `U+200E`, `U+200F`, `U+202A`, `U+202B`, `U+202C`. Fold gershayim (`U+05F4`, `״`) to `"` and geresh (`U+05F3`, `׳`) to `'`. Collapse whitespace. Do not reverse RTL text. Integers are exact after commas, spaces, NBSP, and a trailing percent sign are removed. Floats use absolute tolerance `0.01` when either side has a fractional part. `"100%"` and `100.0` both become 100.
- [X] T011 [P] [US2] Create `tests/helpers/sanity_yaml/test_engine.py` with no `sanity` marker and no Playwright import. Cover: `null` and a missing golden leaf skip; `0` fails against `1`; `""` fails against `"סער"`; `"X"` passes on `"טרם בוצע מופע"` and fails on `""`, `nan`, and `error`; `"27"` matches `27`; `"100%"` matches `100.0`; a gershayim string matches an ASCII-quote string; legend extras are ignored and a missing legend string fails; representation `percentage: 1` fails against `"100%"`; a `composed_path` join equals `ביקורת חטיבה, מועצה אזורית אשכול, אשכול, נפת הבשור, מחוז דרום`; a `summary` view keeps source `execution_status: "X"` and override `unit_size: "X"` when the source `unit_size` is `27`; a missing section raises `actual=missing` and `reason=העוגן לא נמצא ולכן הבלוק לא נבדק` and includes `context=screen=screen_1_national_status`. The file may fail until T014.
- [X] T012 [P] [US2] In `pages/rescue_capabilities/page.py`, add `wait_for_dashboard_idle`, `apply_screen_filters`, and `read_screen` per `specs/072-yaml-sanity-suite/contracts/rescue-screen.md`. Compose `Slicer` and `SlicerDefinition` from `core.components.slicer`, `KPI` from `core.components.kpi`, `Chart` from `core.components.chart`, and `VisualTable` from `core.components.visual_table`. A `null` filter value is not selected. `read_screen(screen, section)` supports `summary_cards`, `tabs.<key>`, and `event_breakdown.<key>`. Click the tab `label` from the block. Return `rows` plus UI `drilldown` and `total` without echoing `kind`, `parts`, or `join`. Leave `navigate`, `_report_ready_locator`, and `DASHBOARD_SEARCH_TERM` unchanged. English comments only.
- [X] T013 [P] [US2] Create `tests/sanity/rescue_capabilities_dashboard/conftest.py` that sets `dashboard = bind_dashboard(RescueCapabilitiesPage)` using `tests.helpers.dashboard_fixture.bind_dashboard` and `pages.rescue_capabilities.page.RescueCapabilitiesPage`. Do not register `--sanity-tag` in this task. Do not edit root `conftest.py`.
- [X] T014 [US2] Implement `assert_matches(actual, expected, context)` in `tests/helpers/sanity_yaml/compare.py` per `specs/072-yaml-sanity-suite/contracts/sanity-compare.md`, using `tests/helpers/sanity_yaml/normalize.py`. Expand `composed_path` and `summary` / `copy_when_single` before the leaf walk. Apply `overrides` after projection, including `"X"` and `null`. Skip structural keys `title`, `view_code`, `label`, `id`, `kind`, `parts`, `join`, `tags`, `chart_type`, `type`, `direction`, `theme`, `has_table`. `has_table: false` fails when the reading contains a row list. Failure text is `<path>: expected=<expected> actual=<actual> context=screen=<screen> tab=<tab> filters=<filters>`. Do not import Playwright or a report page.
- [X] T015 [US2] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py -v`. Pass means every case in T011 passes. If it fails, fix `tests/helpers/sanity_yaml/normalize.py` or `tests/helpers/sanity_yaml/compare.py` and run the same command once more. Do not weaken an expected value. Do not start a third run.
- [X] T016 [US2] Create `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` with the `sanity` marker, a `validation_step` around navigate, filter application, each read, and the compare, and the four-part docstring. Use the `dashboard` fixture from `tests/sanity/rescue_capabilities_dashboard/conftest.py`. Call `navigate`, `apply_screen_filters`, and `read_screen` for `summary_cards`, each tab, and each `event_breakdown` graph. Pass context `{screen, tab, filters}` into `assert_matches`. Filters in the context are only entries whose `value` is not `null`. Do not embed `מחוז דרום`, `27`, or a year in an assertion; read them from the loaded block.
- [ ] T017 [US2] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/ui/rescue_capabilities_dashboard/ -m sanity -v`. Pass means freshness still succeeds with the unchanged ready locator. If it fails, fix only a regression in `pages/rescue_capabilities/page.py` from T012 and run the same command once more. Do not edit `tests/ui/rescue_capabilities_dashboard/`. Do not start a third run.
- [ ] T018 [US2] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -v`. Pass means every non-null leaf matches, `null` scores are skipped, and `"X"` cells are present. If it fails, read the assertion's path, expected, actual, and context, plus `screenshot.png` under `result/runs/`. Fix the reader in `pages/rescue_capabilities/page.py` or the walker in `tests/helpers/sanity_yaml/compare.py`. Do not change a concrete golden number. Do not fill `score`. Run the same command once more. Do not start a third run. Report the command and pass or fail.

**Checkpoint**: The full rescue screen test passes. User Story 2 does not require User Story 3.

---

## Phase 5: User Story 3 - A subset runs without the rest of the file (Priority: P2)

**Goal**: `-k` selects one screen, tab, or component. `--sanity-tag` selects blocks that carry that tag. Omitting the option runs every block.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k mihaletz_02 -v`

### Implementation for User Story 3

- [X] T019 [P] [US3] Parametrize `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` with ids taken from the YAML keys: `screen_1_national_status` sections `summary_cards`, `tabs-saar`, `tabs-mihaletz_02`, `graph_1_2026`, and `graph_2_2027`. Each parameter applies that screen's filters once, then reads only its section. A `-k mihaletz_02` run must not call `read_screen` for `saar` or the graphs.
- [X] T020 [P] [US3] Implement `--sanity-tag` in `tests/helpers/sanity_yaml/plugin.py`. The option defaults to empty, and an empty value runs every block. A set value keeps parameters whose screen or section `tags` contain that string. Do not add a pytest marker. Do not put the option in root `conftest.py` or in a new `tests/sanity/conftest.py`.
- [X] T021 [P] [US3] Add `tags: [screen_1]` on `screen_1_national_status` in `data/rescue/db_sanity.yaml`. Do not change labels, measures, or view overrides.
- [X] T022 [US3] In `tests/sanity/rescue_capabilities_dashboard/conftest.py`, set `pytest_plugins = ["tests.helpers.sanity_yaml.plugin"]`. Keep `bind_dashboard(RescueCapabilitiesPage)`.
- [ ] T023 [US3] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k mihaletz_02 --collect-only` and `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity --sanity-tag screen_1 --collect-only`. The first collection lists only the `mihaletz_02` node. The second lists every section of `screen_1_national_status`. Then run `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k mihaletz_02 -v`. Pass means that tab matches the golden block. If the browser run fails, fix the parametrize filter in `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` and run that `-k` command once more. Do not start a third browser run.

**Checkpoint**: Subset selection works. The full-file test from User Story 2 still collects every section when `-k` and `--sanity-tag` are omitted.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the slice stayed inside its files

- [X] T024 Confirm the diff for this slice edits only `tests/helpers/sanity_yaml/`, `pages/rescue_capabilities/page.py`, `data/rescue/db_sanity.yaml`, `tests/sanity/rescue_capabilities_dashboard/`, `.specify/feature.json`, `.cursor/rules/specify-rules.mdc`, and `specs/072-yaml-sanity-suite/`. Confirm OFF-LIMITS paths have no diff. Confirm `pages/rescue_capabilities/page.py` still has `DASHBOARD_SEARCH_TERM = "כשירויות חילוץ במרחב האזרחי"` and does not override `navigate`.
- [ ] T025 [P] Confirm `tests/helpers/sanity_yaml/` contains none of `מחוז דרום`, `נפת הבשור`, `אשכול`, `כשירויות חילוץ`, `סך הכל`, or `27` used as an expected measure. Confirm comments added in `pages/rescue_capabilities/page.py` and under `tests/helpers/sanity_yaml/` are English.
- [X] T026 Run the offline quickstart command from `specs/072-yaml-sanity-suite/quickstart.md`: `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -v`. Pass means both modules pass. Fleet smoke is not run: `core/portal/`, `core/components/`, and `pages/fleet_dashboard/` are unchanged.

---

## Phase 7: User Story 2 - Smart Filter sequence (Priority: P1)

**Goal**: `apply_screen_filters` on `pages/rescue_capabilities/page.py` selects each non-null rescue slicer with the Smart Filter sequence from `specs/072-yaml-sanity-suite/contracts/rescue-screen.md`. The sequence is the one `pages/hosen_status/page.py` uses in `_select_smart_filter` and `pages/authorities_status/page.py` uses in `_select_sandbox`. `summary_cards`, `tabs-saar`, `tabs-mihaletz_02`, `graph_1_2026`, and `graph_2_2027` get past filter application: the district chip is `מחוז דרום`, then the sub-district chip is `נפת הבשור`, and the canvas is no longer the unfiltered `17,243`. Do not add an icon, svg, chevron, or coordinate probe. A parent click opened `בחר/י נפה`. A box taller than 80px is the filter column.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k "summary_cards or tabs-saar or tabs-mihaletz_02 or graph_1_2026 or graph_2_2027" -v`

### Implementation for User Story 2

- [ ] T027 [US2] In `pages/rescue_capabilities/page.py` only, change filter selection to follow `specs/072-yaml-sanity-suite/contracts/rescue-screen.md` (`apply_screen_filters`). Copy the sequence from `pages/hosen_status/page.py` `_select_smart_filter` and `pages/authorities_status/page.py` `_select_sandbox`. Do not edit those pages. For each `screen["filters"]` entry in mapping order, skip `value is None`. In a sandbox frame, find `input[placeholder]` via `_quote_variants(label)`. The shell is `ancestor::ul[contains(@class, 'TokensContainer')]`. If the input is absent, use the `ul.TokensContainer` whose visible text contains `label`. Accept the shell only when its bounding box has `width <= 450` and `height <= 80`. A taller box is the filter column. Do not click it, and do not click its parent. If no single-field shell matches, raise `stage=input` and do not click. If the shell text already contains `value` (`_contains_value`), continue. Otherwise click that shell, force-click `shell.locator("input").first`, `fill` `value` with `force=True`, and press Enter. If no input exists inside the shell after the shell click, press Escape and raise `stage=input`. If the shell text still lacks `value`, click a visible `li` whose exact text equals `value`. If no such `li` exists, press Escape and raise `stage=option`, and include the clicked shell box as `x,y,width,height`. Then press Escape, call `wait_for_dashboard_idle`, and require the shell text to contain `value`. If it still lacks `value`, raise `stage=chip`. Keep `_filter_error`: `dashboard.filters.<id>: expected=<value> actual=missing stage=<input|option|chip> label=<label>` with `repr` on expected and label. Never click outside the accepted shell box. Do not add an icon, svg, chevron, or coordinate probe. Do not treat a popup opened while the shell has no active input as valid. Do not call `Slicer.select` or `_slicer_for`. Do not edit `core/`, `data/rescue/db_sanity.yaml`, or `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py`. Do not write `מחוז דרום`, `נפת הבשור`, a tab caption, or `27` into the page. Comments stay English. No fixed sleep.
- [ ] T028 [US2] From the repo root, run once `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k "summary_cards or tabs-saar or tabs-mihaletz_02 or graph_1_2026 or graph_2_2027" -v`. Pass means all five nodes get past filter application: the district chip is `מחוז דרום`, then the sub-district chip is `נפת הבשור`, and the canvas is no longer the unfiltered `17,243`. If a node still fails, stop. Report the stage line and the clicked box. Do not invent a new selector in that run. Do not change a concrete golden number. Do not start a second browser run. Do not start T029, T018, or a separate `-k mihaletz_02` run.
- [ ] T029 [US2] Not part of the Smart Filter amendment run. Start only after T028 passes. From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/ui/rescue_capabilities_dashboard/ -m sanity -v`. Pass means freshness still succeeds with the unchanged ready locator in `pages/rescue_capabilities/page.py`. If it fails, fix only a regression from T027 and run the same command once more. Do not edit `tests/ui/rescue_capabilities_dashboard/`. Do not start a third run. Then run T018. T018 stays the full-screen gate.

**Checkpoint**: T027 and T028 are this amendment. The five node ids apply the YAML filters through the single-field token shell. If T028 fails, stop and report the stage line and the clicked box. User Story 2's full-file gate is still T018, and freshness is still T029. Neither starts in this run. User Story 1 and User Story 3 need no new code.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. No dependency on US2 or US3.
- **User Story 2 (Phase 4)**: Page, normalizer, and engine tests can start after Foundational, in parallel with US1. The browser gate (T018) depends on T008 (labels), T014 (comparer), and Phase 7 (T027).
- **User Story 3 (Phase 5)**: Depends on T016. The `-k` browser run depends on T027, because `tabs-mihaletz_02` applies the same filters.
- **Polish (Phase 6)**: Depends on the user stories that were selected. T026 is already done and does not need to be repeated for Phase 7.
- **Smart Filter sequence (Phase 7)**: Depends on T012 and T016, which are done. T028 depends on T027. This amendment stops after T028. T029 depends on T028 and does not start in this run. No dependency on US1 or US3 code changes.

### User Story Dependencies

- **User Story 1 (P1)**: After Foundational. Independent offline test.
- **User Story 2 (P1)**: Browser gate after US1's golden file. The remaining work is Phase 7. Independently testable with the five node ids, then with the full screen file (T018).
- **User Story 3 (P2)**: After the US2 test module exists. Adds selection without a new oracle.

### Within Each User Story

- US1: schema rules, then the schema test, then the file reshape, then captions, then the pytest gate.
- US2: normalizer, engine cases, page, and conftest can proceed together. Comparer follows the normalizer and the engine cases. Engine pytest follows the comparer. The screen module follows the page, conftest, comparer, and labeled YAML. Freshness follows the page edit. The screen pytest is last. Phase 7 edits `pages/rescue_capabilities/page.py` only (T027), then runs the five-node command once (T028), and stops. T029 and T018 wait until that command passes.
- US3: parametrize, plugin, and tags can proceed together. Plugin registration follows the plugin file. Collection and the `-k` run are last.

### Parallel Opportunities

- T001 and T002 can run together.
- After T004, T005 (schema) and T010 (normalizer) can run together.
- T010, T011, T012, and T013 can run together.
- T019, T020, and T021 can run together.
- Phase 7 has no parallel tasks. This amendment runs T027, then T028 once, and stops. T029 starts only after T028 passes.

---

## Parallel Example: User Story 2

```bash
Task: "Implement tests/helpers/sanity_yaml/normalize.py"
Task: "Create tests/helpers/sanity_yaml/test_engine.py"
Task: "Add read methods in pages/rescue_capabilities/page.py"
Task: "Create tests/sanity/rescue_capabilities_dashboard/conftest.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `pytest tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -m sanity -v` passes without a browser

Phases 1–3 are already checked. The next increment is Phase 7.

### Incremental Delivery

1. Setup + Foundational → loader works
2. User Story 1 → golden file is legal (MVP)
3. User Story 2 → one rescue screen matches the file
4. User Story 3 → one tab or one tag can run alone
5. Polish → diff stays inside the slice
6. Phase 7 → Smart Filter sequence on the rescue page, then the five node ids once. Stop on a filter-stage failure. Do not invent a selector in that run.

### Parallel Team Strategy

1. Finish Setup and Foundational together.
2. One person reshapes the YAML and the schema (US1) while another writes the normalizer, engine tests, and page methods (US2).
3. The browser gate starts only after the labels from T008 are in the file and T014 has passed T015.

---

## Notes

- [P] tasks edit different files and do not need an unfinished task.
- [US1], [US2], and [US3] map to spec.md.
- User Story 1 is done when the schema command passes.
- User Story 2 is done when the full screen command passes and freshness still passes. This Smart Filter amendment is done when T028 passes. T029 is the later freshness check and does not start in this run.
- Phase 7 does not change `data/rescue/db_sanity.yaml` or `core/`. Filter text stays the YAML `label` and `value` arguments. `Slicer.select` is not called. The arrow probe is not used. T028 is one run. A failure reports the stage line and the clicked box.
- User Story 3 is done when `-k mihaletz_02` collects and passes only that tab, and `--sanity-tag screen_1` collects the screen.
- Concrete golden values stay. `score` stays null. `"X"` stays a presence check. Representation `percentage: 1` stays the number 1.
- Commit after each task or logical group only when the user asks for a commit.

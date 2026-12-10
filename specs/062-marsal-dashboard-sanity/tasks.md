---
description: "Task list for Marsal dashboard YAML sanity"
---

# Tasks: Marsal Dashboard YAML Sanity

**Input**: Design documents from `/specs/062-marsal-dashboard-sanity/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/marsal-dashboard-sanity.md, quickstart.md

**Tests**: The sanity module is the feature (spec.md FR-002, FR-003, SC-002). The gate is `pytest tests/sanity/marsal_dashboard/ -m sanity -v`. Fleet smoke is not an unconditional gate: `core/portal/` and `ReportShell` are not edited. Run `pytest tests/ui/fleet_dashboard/` only if T014 extends `_SHOW_TABLE` in `core/components/visual_table.py`. The Marsal freshness smoke test stays `dashboard.verify_freshness()` and is not edited.

**Organization**: Tasks follow user stories in spec.md. US1 makes `data/marsel/db_sanity.yaml` load. US2 applies the sidebar and compares one reading of `dashboard`. US3 adds the catalog section. US2 depends on US1 because the helper loads that file. US3 names methods from the contract and does not need the pytest gate to be green first.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, or US3 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/marsal/page.py` (`MarsalPage`)
- Golden record: `data/marsel/db_sanity.yaml` (key `dashboard` only; spelling `marsel`)
- Suite: `tests/sanity/marsal_dashboard/`
- Comparison: `tests/sanity/marsal_dashboard/yaml_screen.py`
- Test: `tests/sanity/marsal_dashboard/test_dashboard_sanity.py`
- Fixture: `tests/sanity/marsal_dashboard/conftest.py`
- Catalog: `docs/COVERAGE_CATALOG.md` (new section after section 13; do not renumber section 13)
- Contract: `specs/062-marsal-dashboard-sanity/contracts/marsal-dashboard-sanity.md`
- OFF-LIMITS: `core/portal/`, `core/components/kpi.py`, `core/components/chart.py`, `core/components/slicer.py`, `core/components/visual_table.py` (unless T014), `tests/ui/marsal_dashboard/`, `tests/helpers/` (no new module), `db/`, root `conftest.py`, `pages/authorities_status/`, `data/reshuyot/`, `specs/061-authorities-screens47-sanity/`, every other dashboard page, golden file, and sanity suite

Do not add `pages/marsal/__init__.py`. Comments inside functions stay English. Hebrew in `pages/marsal/page.py` stays the existing `DASHBOARD_SEARCH_TERM` only. Every other Hebrew string is an argument from the loaded block. The assertion sentence `העוגן לא נמצא ולכן הבלוק לא נבדק` lives only in `tests/sanity/marsal_dashboard/yaml_screen.py`. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed golden numbers, dates, filter values, category names, button labels, visual titles, or column headers in the page or the tests. Do not click `reset_filters_button`, any `navigation_buttons` item, or `bottom_action`. Do not switch git branches. Do not add a treemap reader or a line reader under `core/`. An empty UI value, `NaN`, `Error`, or a different real number does not replace a golden leaf in `data/marsel/db_sanity.yaml`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the page, the menu tuple, and the golden shape that already exist

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/062-marsal-dashboard-sanity"`. Git checkout stays `054-authorities-screen2-sanity`. Do not edit `core/portal/`, `tests/ui/marsal_dashboard/`, `tests/helpers/`, `db/`, `specs/061-authorities-screens47-sanity/`, or any dashboard other than Marsal.
- [X] T002 [P] Inventory without editing. In `pages/marsal/page.py`, confirm `MarsalPage` subclasses `ReportShell`, `DASHBOARD_SEARCH_TERM` is `מרס"ל`, and `_report_ready_locator` uses `_iframe_phrase_locator` with that term. Confirm `navigate` and `verify_freshness` are inherited and there is no slicer or KPI method yet. In `tests/ui/marsal_dashboard/test_dashboard_smoke.py`, confirm the only act is `dashboard.verify_freshness()` inside one `validation_step`. In `tests/ui/marsal_dashboard/conftest.py`, confirm `dashboard = bind_dashboard(MarsalPage)`. In `core/components/visual_table.py`, confirm `_SHOW_TABLE` is exactly `("הצג כטבלה", "Show as a table")` and `read_rows(self, container, *, name="visual")` returns `list[dict[str, str]]`. Do not edit that file. In `core/components/kpi.py`, confirm `KPI.number(title)` returns `int | float` and `_to_number` raises `ValueError` on an empty string. In `core/components/chart.py`, confirm `Chart.read(title)` returns `ChartReading` with `categories`, `series`, and `state`. In `core/components/slicer.py`, confirm `Slicer.select` requires `kind="dropdown"` and does not click clear-all. In `data/marsel/db_sanity.yaml`, confirm `yaml.safe_load` raises `ParserError` at `bottom_action` (line 239) because that key is indented inside the `charts_panel` sequence. Confirm the sequence items are `resources_by_category`, `most_consumed_resources_weekly`, `total_demanded_resources`, `assignment_to_desks`, `requests_by_segmentation`, and `requests_count_by_week`, and `bottom_action.id` is `resource_consumption_over_time` with `type` `button`. Confirm `right_sidebar.filters` order is `district`, `sub_district`, `authority`, `desks`, `request_status`, `need_status`, and every `selected_value` is a string.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Spinner wait and the sanity package the dashboard test imports

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/marsal/page.py`, add `_quote_variants(self, text: str) -> list[str]`. From the argument only, return the distinct strings produced by swapping ASCII `"` (U+0022) with Hebrew gershayim `״` (U+05F4) and back. Do not list report titles. Add `wait_for_dashboard_idle(self) -> None`. On `self._report_frame()`, if a visible node matches `[class*='spinner'], [aria-busy='true']`, `expect` that node `to_be_hidden` within `self.timeout`. A spinner that is not showing is not a failure. Then `expect(self._report_ready_locator()).to_be_visible` within `self.timeout`. Do not call `sleep`, `wait_for_timeout`, or `networkidle`. Do not edit `core/portal/page.py`. Update the module docstring so it no longer says the page has no slicers or KPIs.
- [X] T004 [P] Create `tests/sanity/marsal_dashboard/__init__.py` (empty package marker, same as `tests/sanity/hosen_status_dashboard/__init__.py`). Create `tests/sanity/marsal_dashboard/conftest.py` with `dashboard = bind_dashboard(MarsalPage)` imported from `pages.marsal.page` and `tests.helpers.dashboard_fixture`. Do not pass a second fixture name. Do not edit `tests/ui/marsal_dashboard/conftest.py` or `tests/helpers/dashboard_fixture.py`.

**Checkpoint**: The package collects, and the page can wait for a spinner. The golden file is still the original parse error.

---

## Phase 3: User Story 1 - Golden file loads (Priority: P1) 🎯 MVP

**Goal**: `bottom_action` is a sibling of `charts_panel`, and `yaml.safe_load` returns `dashboard`.

**Independent Test**: `python -c "import yaml; d=yaml.safe_load(open(r'data/marsel/db_sanity.yaml',encoding='utf-8')); assert d['dashboard']['bottom_action']['id']=='resource_consumption_over_time'; assert all('bottom_action' not in item for item in d['dashboard']['charts_panel'])"`

### Implementation for User Story 1

- [X] T005 [US1] In `data/marsel/db_sanity.yaml`, move the `bottom_action` mapping out of the `charts_panel` sequence so it is a sibling of `charts_panel` under `dashboard` (same indent as `charts_panel`). Keep these three lines byte-for-byte, including quotes: `id: "resource_consumption_over_time"`, `label: "צריכת משאבים לאורך זמן"`, `type: "button"`. Do not change any other key, number, `null`, comment, quote, or indent. `charts_panel` stays a sequence of the six visuals named in T002. Do not add a dash before `bottom_action`.
- [X] T006 [US1] From the repo root, run `python -c "import yaml; d=yaml.safe_load(open(r'data/marsel/db_sanity.yaml',encoding='utf-8')); b=d['dashboard']; assert isinstance(b['charts_panel'], list) and len(b['charts_panel'])==6; assert b['bottom_action']['id']=='resource_consumption_over_time'"`. Fail the task if that command fails. Do not edit the file again in this task.

**Checkpoint**: The golden file loads. No page or test behavior is asserted yet.

---

## Phase 4: User Story 2 - Dashboard matches the golden block (Priority: P1)

**Goal**: One sanity test opens Marsal, applies the date and the six filters, reads one dict in the shape of `dashboard`, and compares it to the golden block.

**Independent Test**: `pytest tests/sanity/marsal_dashboard/ -m sanity -v`

### Tests for User Story 2

- [X] T007 [P] [US2] Create `tests/sanity/marsal_dashboard/yaml_screen.py`. `load_dashboard()` opens `Path(__file__).resolve().parents[3] / "data" / "marsel" / "db_sanity.yaml"` with `yaml.safe_load` and returns `["dashboard"]`. `assert_dashboard_matches(actual, expected)` walks `expected` and does not write the file. Skip as data, at every depth: `title`, `label`, `id`, `chart_type`, `type`, `direction`, `theme`, `table_columns`. Skip a leaf that is `None` (`null`). Compare `bool` with `is`. A golden string whose plain text is `X` passes only when the UI text is non-empty after bidi removal and is not `nan` or `error` in any case; do not require the character `X`. For `int` (and not `bool`) and for `float`, strip commas, spaces, `%`, `U+00A0`, and `U+202F`, then parse the first number; `percentage` uses this path because the golden leaf is numeric. Any other string compares equal after bidi marks `U+200E`, `U+200F`, `U+202A`–`U+202C` are removed and after `"` and `״` (U+05F4) are folded to `"`. A list of mappings matches each golden row by every key on that row except `value`, `total`, and `percentage` (this includes `label` when the row has it). Compare identity numbers as numbers. Extra UI rows do not fail. A missing golden row, a missing data key, a missing button node, and a missing presence-only visual raise `AssertionError` whose text is `<path>: העוגן לא נמצא ולכן הבלוק לא נבדק`. A found leaf that differs raises `<path>: ui=... golden=...`. Stop at the first failure. Paths start with `dashboard`. A list item that has `id` uses that id (`dashboard.top_kpis[total_supplied_resource_items].value`, `dashboard.right_sidebar.filters[district].selected_value`, `dashboard.right_sidebar.navigation_buttons[escalated_to_control_cell]`). A data row uses its identity (`dashboard.charts_panel[resources_by_category].data[category=...]`). Button nodes and presence-only visuals must be present in `actual` even though their remaining keys are skipped. Do not import `tests/sanity/authorities_status_dashboard/yaml_screen.py`. Do not add a module under `tests/helpers/`. Do not embed a golden number, date, filter value, or Hebrew label.

### Implementation for User Story 2

- [X] T008 [P] [US2] In `pages/marsal/page.py`, add `apply_dashboard_filters(self, block: dict) -> None`. Read `block["right_sidebar"]["date_range"]` and `block["right_sidebar"]["filters"]`. Locate the date control by `date_range["label"]` using `_quote_variants`. Inside that control, take the visible text inputs in DOM order. Fill the first with `str(start_date)`, call `wait_for_dashboard_idle`, fill the second with `str(end_date)`, and wait again. If the label is not visible or there are fewer than two inputs, raise `AssertionError` for path `dashboard.right_sidebar.date_range` whose text includes `העוגן לא נמצא ולכן הבלוק לא נבדק`. Do not hardcode a start caption or an end caption. Then walk `filters` in list order. Skip an item whose `selected_value` is `None`. A string is one selection. Build `Slicer` from `core.components.slicer` with one `SlicerDefinition` (`id=item["id"]`, `role_name=item["label"]`, `kind="dropdown"`), `page=self.page`, `frame=self._report_frame()`, `timeout_ms=self.timeout`, and a settle that calls `wait_for_dashboard_idle` on `after_select` and returns `False`. Call `select(item["id"], str(selected_value))`, then `wait_for_dashboard_idle`. Do not call clear-all. Do not click the reset control. Do not treat any string, including the all-items label stored in the file, as a skip word. If a filter combobox is not visible, raise the same Hebrew sentence at `dashboard.right_sidebar.filters[<id>]`. Do not edit `core/components/slicer.py`. Do not embed a date or a filter value.

- [X] T009 [US2] In `pages/marsal/page.py`, add `read_dashboard(self, block: dict) -> dict`. Do not load the YAML. Do not compare. Do not click a button. Return a mapping in the shape of `dashboard` using only strings taken from `block` (and `_quote_variants` of those strings). Compose `KPI` from `core.components.kpi`, `Chart` from `core.components.chart`, and `VisualTable` from `core.components.visual_table` with `self.page`, `self._report_frame()`, and `self.timeout`. Locate a visual by `title` through `_quote_variants`, then the ancestor that is a Power BI visual container. Dispatch each mapping in this order: (1) `reset_filters_button`, each `navigation_buttons` item, and `bottom_action` — include the node only when a visible `button` or `link` accessible name matches `label`; (2) `brand` — return the visible `name` and `subtitle` text, not the golden strings; (3) `chart_type == "metric_card"` and `value` present — `KPI.number(title)`; on `ValueError`, `KPI.read_text(title)`; do not return `theme`; (4) a node with `items`, `breakdown`, or `metrics` — read parent `value`, `total`, and `percentage` when those keys exist, locating the parent by `title` when it has one, then each child by every key other than `value`, `total`, and `percentage`; (5) `data` and `table_columns` — `VisualTable.read_rows(container, name=title)`; map the column named by the first `table_columns` entry onto the golden row's identity key and the other column onto the golden measure key (`total` or `value`); (6) `data` without `table_columns` — `Chart.read(title)`, and use `categories` only when every golden identity value is among the category labels (quote-folded; numeric identity matches digits, first series value is the measure); otherwise `VisualTable.read_rows` for that title; do not add a treemap or line reader; (7) `chart_type` and none of `value`, `items`, or `data` — include the node only when `title` is visible and the container has content other than that title; do not add `data`; (8) `has_info_icon: true` — `True` only when a visible `button` or `img` inside the card has an accessible name and that name is not the title; no glyph and no Hebrew literal; if the card title is missing, omit the card; if the card is present and the info control is not, return `False`; (9) otherwise walk child mappings and lists. For `date_range.start_date`, `date_range.end_date`, and each `filters[].selected_value`, return the applied token only when that token is contained in the control's displayed text; otherwise return the displayed text. Omit `dashboard.title`, `direction`, `theme`, `table_columns`, and `chart_type`. Keep `id` on list items so paths in T007 can name them. Cover every node in `specs/062-marsal-dashboard-sanity/data-model.md`: `brand`, reset, date, six filters, three navigation buttons, `total_supplied_resource_items`, `requests_urgency` (presence), `resource_categories_summary` (items, no title), `total_org_collaborations`, `total_requests_in_system` (`total` plus `breakdown`), `handled_requests` (`value`, `percentage`, `metrics`), `handled_by_owner`, `status_counters`, `requests_by_authority_map` (presence), `completion_outcomes` (value plus info icon), the six `charts_panel` visuals (`resources_by_category`, `total_demanded_resources`, and `assignment_to_desks` are rule 5; `most_consumed_resources_weekly`, `requests_by_segmentation`, and `requests_count_by_week` are rule 6), and `bottom_action`. Do not edit `core/components/visual_table.py` in this task.

- [X] T010 [P] [US2] Create `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` after T007. Mark `test_marsal_dashboard_matches_golden` with `@pytest.mark.sanity`. Import `dashboard` from `tests.sanity.marsal_dashboard.conftest` and `load_dashboard` / `assert_dashboard_matches` from `tests.sanity.marsal_dashboard.yaml_screen`. Import `validation_step` from `reports.test_run_report`. Docstring sections, in order: Objective, Preconditions, Test Steps, Expected Result. Objective names `dashboard` in `data/marsel/db_sanity.yaml`. Preconditions name the `MarsalPage` fixture. Steps are open, apply the date then the filters, read, compare. Expected result: locator keys are not data; `null` is skipped; measures match; a missing anchor fails with `העוגן לא נמצא ולכן הבלוק לא נבדק`. Body, and nothing else:

```python
block = load_dashboard()
with validation_step("Open the Marsal report"):
    dashboard.navigate()
with validation_step("Apply the golden date range and filters"):
    dashboard.apply_dashboard_filters(block)
    dashboard.wait_for_dashboard_idle()
with validation_step("Read the dashboard from the UI"):
    actual = dashboard.read_dashboard(block)
with validation_step("Compare the reading to the golden dashboard"):
    assert_dashboard_matches(actual, block)
```

Do not put a locator, a golden number, a date, a filter value, or a Hebrew title in this file. Do not edit `tests/ui/marsal_dashboard/test_dashboard_smoke.py`. This file can be written in parallel with T009. It does not wait on T008 beyond the method names already fixed in `specs/062-marsal-dashboard-sanity/contracts/marsal-dashboard-sanity.md`.

- [ ] T011 [US2] From the repo root, run `pytest tests/sanity/marsal_dashboard/ -m sanity -v`. A missing anchor is `dashboard.<path>: העוגן לא נמצא ולכן הבלוק לא נבדק`. A different number, empty text, `NaN`, or `Error` is `dashboard.<path>: ui=... golden=...`. Fix the reader in `pages/marsal/page.py` or the walk in `tests/sanity/marsal_dashboard/yaml_screen.py` and run the same command again. Do not edit `data/marsel/db_sanity.yaml` in this task. Do not edit `core/components/visual_table.py` in this task; a failure that names the show-as-a-table menu is T014. Do not edit `tests/ui/marsal_dashboard/`. Do not start a third run after a golden-value mismatch that the reader already reports with `ui=` and `golden=`. Report the command and pass or fail.

**Checkpoint**: `pytest tests/sanity/marsal_dashboard/ -m sanity -v` passes. The smoke file is unchanged. The golden file differs only by the T005 move.

---

## Phase 5: User Story 3 - Coverage catalog lists Marsal (Priority: P2)

**Goal**: The catalog has a Marsal sanity table with the same three columns as sections 9–12, and every existing row is still there.

**Independent Test**: `docs/COVERAGE_CATALOG.md` contains the Marsal rows below, and the credit, hasbara, hosen, and authorities tables are unchanged. Section 13's heading is still the ReportPortal section.

### Implementation for User Story 3

- [X] T012 [US3] In `docs/COVERAGE_CATALOG.md`, after section 13, add a section `## 14. דשבורד מרס"ל — UI Sanity (רשומת זהב)`. State that the source is `data/marsel/db_sanity.yaml` key `dashboard`, that there is no warehouse client, and that freshness stays `tests/ui/marsal_dashboard/test_dashboard_smoke.py`. Add one table whose header cells are exactly `מפתח ב-YAML`, `שיטה בדף`, and `טסט`. Rows, all with test `test_marsal_dashboard_matches_golden`: `title` and `direction` are not walked and open is `navigate`; `right_sidebar.brand` is visible text from `read_dashboard`; `right_sidebar.reset_filters_button` is visible by `label` and not clicked; `right_sidebar.date_range` is `apply_dashboard_filters` start then end, then read back; `right_sidebar.filters` is `apply_dashboard_filters` in YAML order, skip `null`, then read back; `right_sidebar.navigation_buttons` is visible by `label` and not clicked; `top_kpis` is `read_dashboard` (`KPI`, presence, or `items`); `requests_status_panel` is `read_dashboard`; `charts_panel` is `read_dashboard` (`VisualTable.read_rows`, or `Chart.read` then `VisualTable.read_rows`); `bottom_action` is visible by `label` and not clicked. Under the table, list `pages/marsal/page.py`, `tests/sanity/marsal_dashboard/conftest.py`, `tests/sanity/marsal_dashboard/yaml_screen.py`, `tests/sanity/marsal_dashboard/test_dashboard_sanity.py`, `data/marsel/db_sanity.yaml`, and the untouched smoke file. Do not change any existing row or the section 13 heading.

**Checkpoint**: The catalog maps Marsal. Sections 9–13 are unchanged.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the slice stayed inside its files, and extend the menu tuple only if the gate proved the label is missing

- [ ] T013 Confirm `git diff -- tests/ui/marsal_dashboard/` is empty. Confirm `git diff -- core/portal/` is empty. Confirm `git diff -- data/marsel/db_sanity.yaml` moves only `bottom_action` and does not change a number, a `null`, or a string. Confirm no new file exists under `tests/helpers/` or `db/clients/` for Marsal. Confirm `tests/sanity/authorities_status_dashboard/` and `specs/061-authorities-screens47-sanity/` have no diff from this slice.
- [ ] T014 If T011 failed because `VisualTable.read_rows` could not find a show-as-a-table menu item, append only that menu's accessible name to `_SHOW_TABLE` in `core/components/visual_table.py`. Do not remove `הצג כטבלה` or `Show as a table`. Do not add a Marsal title, a treemap reader, or a line reader. Then run `pytest tests/ui/fleet_dashboard/ -q` and `pytest tests/sanity/marsal_dashboard/ -m sanity -v`. If T011 already passed, leave `core/components/visual_table.py` unedited and do not run the fleet suite.
- [ ] T015 From the repo root, run `pytest tests/sanity/marsal_dashboard/ -m sanity -v` once after T012 and after T014. This is the quickstart gate in `specs/062-marsal-dashboard-sanity/quickstart.md`. The task is done only when that command passes.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **User Story 1 (Phase 3)**: Depends on Foundational. No dependency on US2 or US3.
- **User Story 2 (Phase 4)**: Depends on Foundational and on US1 (T006). The helper loads the golden file.
- **User Story 3 (Phase 5)**: Depends on Foundational. Method names are already fixed in the contract, so the catalog can be written in parallel with US2. It does not require T011 to be green.
- **Polish (Phase 6)**: Depends on US2 and US3. T014 runs only when T011 shows a missing menu label.

### User Story Dependencies

- **User Story 1 (P1)**: After Foundational. Independent test is `yaml.safe_load`.
- **User Story 2 (P1)**: After US1. Independent test is the sanity pytest command. Does not require the catalog.
- **User Story 3 (P2)**: After Foundational. Independent test is the new catalog section plus unchanged sections 9–13.

### Within User Story 2

- T007 (helper) and T008 (apply) touch different files and can run together after T006 and T003.
- T009 (reader) edits `pages/marsal/page.py` after T008.
- T010 (test module) edits a new file and can run together with T009 after T007.
- T011 runs after T009 and T010.

### Parallel Opportunities

- T002 can run with T001.
- T004 can run with T003.
- After T006: T007 and T008 together.
- After T007 and T008: T009 and T010 together.
- T012 can run while T009–T011 run.

---

## Parallel Example: User Story 2

```text
# After T006, different files:
T007 tests/sanity/marsal_dashboard/yaml_screen.py
T008 pages/marsal/page.py  (apply_dashboard_filters)

# After those two, different files:
T009 pages/marsal/page.py  (read_dashboard)
T010 tests/sanity/marsal_dashboard/test_dashboard_sanity.py
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (T005, T006).
3. **STOP and VALIDATE**: `yaml.safe_load` returns `dashboard` and `bottom_action` is not inside `charts_panel`.

US1 is the file-load increment. The sanity gate the spec names is US2. A running dashboard check is Phase 1 through T011. The catalog (T012) can follow that green run.

### Incremental Delivery

1. Setup + foundational → package exists, spinner wait exists, file still broken.
2. US1 → file loads.
3. US2 → `pytest tests/sanity/marsal_dashboard/ -m sanity -v` passes.
4. US3 → catalog section 14, sections 9–13 unchanged.
5. Polish → diff check, menu tuple only if required, one last gate.

### Parallel Team Strategy

1. Finish Phase 1 and Phase 2 together.
2. One person does T005–T006.
3. After T006, one person writes `yaml_screen.py` (T007) and the test (T010) while another writes `apply_dashboard_filters` (T008) and `read_dashboard` (T009).
4. T012 can proceed from the contract without waiting for T011.

---

## Notes

- [P] tasks edit different files and do not wait on each other.
- US2 is not independent of US1: `load_dashboard` needs the file to parse.
- Do not copy a golden leaf into `pages/marsal/page.py` or into the test when a compare fails.
- Commit after each phase if a commit is requested. This task list does not itself commit.

---
description: "Task list for the Marsal sidebar filter dropdown"
---

# Tasks: Marsal Filter Dropdown

**Input**: Design documents from `/specs/073-marsal-filter-dropdown/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/marsal-filter-dropdown.md, quickstart.md

**Tests**: No new test module. The gate is the existing `pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden -m sanity -v` (quickstart.md, SC-001). Fleet smoke is not a gate: `core/portal/`, `core/components/`, `ReportShell`, and `navigate` are not edited. `tests/ui/marsal_dashboard/` is not edited. `tests/sanity/marsal_dashboard/yaml_screen.py` and `test_dashboard_sanity.py` change only if T006 shows the page lookup cannot satisfy the current comparison.

**Organization**: US1 (P1) is the district filter: the YAML label `מחוז` is a `span.textRun`, and the combobox `Slicer` operates is the dropdown whose `aria-label` is read from that slicer (`MahoznamePQR` on the current report). US2 (P1) is the same lookup for every other `right_sidebar.filters` entry, with `SlicerDate` left on the date writer. Both edit `pages/marsal/page.py`, so US2 follows US1. The sanity test stays the gate after both stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1 or US2 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/marsal/page.py` (`MarsalPage`)
- Golden record: `data/marsel/db_sanity.yaml` (`dashboard.right_sidebar.filters`; spelling `marsel`)
- Suite: `tests/sanity/marsal_dashboard/test_dashboard_sanity.py`
- Comparison: `tests/sanity/marsal_dashboard/yaml_screen.py`
- Contract: `specs/073-marsal-filter-dropdown/contracts/marsal-filter-dropdown.md`
- OFF-LIMITS: `data/marsel/db_sanity.yaml`, `core/portal/page.py`, `core/components/slicer.py`, `core/components/`, `tests/ui/marsal_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, `specs/062-marsal-dashboard-sanity/`, `specs/071-marsal-brand-logo/`, `specs/072-yaml-sanity-suite/`, every other dashboard page and sanity suite

Do not switch git branches. Checkout stays `test/rescue-dashborad`. Comments added in `pages/marsal/page.py` stay English. Do not add the Python literal `MahoznamePQR`. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not edit `_date_fields` or the date-range writes at the start of `apply_dashboard_filters`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the filter lookup that already fails

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/073-marsal-filter-dropdown"`. Git checkout stays `test/rescue-dashborad`. Do not edit `specs/072-yaml-sanity-suite/`, `specs/062-marsal-dashboard-sanity/`, `specs/071-marsal-brand-logo/`, `data/marsel/db_sanity.yaml`, `core/`, or `tests/ui/marsal_dashboard/`.
- [X] T002 [P] Inventory without editing. In `data/marsel/db_sanity.yaml`, confirm `dashboard.right_sidebar.filters` district is `id: district`, `label: מחוז`, `selected_value: מחוז דן`, and the following entries keep their labels: `sub_district` / `נפה`, `authority` / `רשות`, `desks` / `דסקים`, `request_status` / `סטטוס בקשה`, `need_status` / `סטטוס צורך`. In `pages/marsal/page.py`, confirm `_slicer_for` (about line 133) sets `live_name = self._combobox_name_for_caption(role_name) or role_name`, `_combobox_name_for_caption` (about line 150) calls `_caption_boxes` then `_row_combobox`, and `_caption_boxes` (about line 206) queries `.visual-textbox` only. Confirm `_row_combobox` (about line 227) keeps a combobox only when the vertical centers differ by at most 28 and the horizontal gap is between -8 and 80, and that it skips `aria-label` `SlicerDate`. Confirm `apply_dashboard_filters` (about line 396) calls `_slicer_for(slicer_id, role_name)` with `role_name` from `item["label"]`, and raises `_anchor(path)` when `control.first` is not visible (about line 403). Confirm `_read_filter_values` (about line 646) also calls `_slicer_for(slicer_id, role_name)` inside a `try`/`except` that sets `displayed` to `""`. Confirm `_anchor` (about line 95) formats `{path}: העוגן לא נמצא ולכן הבלוק לא נבדק`. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden filter leaves are unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: A caption lookup that reads the dropdown `aria-label` from the slicer that owns the `span.textRun`

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/marsal/page.py`, add `_filter_dropdown_name(self, caption: str) -> str` on `MarsalPage`. Do not change `_slicer_for`, `apply_dashboard_filters`, or `_read_filter_values` in this task. For each frame in `self.page.frames`, find visible `span.textRun` nodes. Keep a span only when `_fold` of its own `inner_text` equals `_fold` of a `_quote_variants` form of `caption`. The comparison is exact: label `מחוז` does not match `מחוז דן` or `מחוזות`. From that span, walk ancestors. The dropdown selector is `div.slicer-dropdown-menu[role="combobox"][data-testid="slicer-dropdown"]`. Ignore a dropdown whose `aria-label` is `SlicerDate`. At the first ancestor that contains exactly one remaining visible dropdown, return `_plain` of that dropdown's `aria-label`. When an ancestor contains more than one remaining dropdown, skip that span and try the next `span.textRun`. Do not return the first dropdown in that ancestor. When no span yields a name, return `""`. Do not embed `MahoznamePQR` or a Hebrew filter label. Do not call `_caption_boxes` or `_row_combobox`. Leave those two methods in the file. Docstring in English: the caption is a `span.textRun`, and the returned string is the dropdown `aria-label` that `Slicer` already matches on the combobox and the listbox.

**Checkpoint**: The page can resolve a caption to a field name. `apply_dashboard_filters` still uses `_combobox_name_for_caption` and the Hebrew fallback. The golden file is unchanged.

---

## Phase 3: User Story 1 - District filter is the dropdown beside its caption (Priority: P1) 🎯 MVP

**Goal**: `apply_dashboard_filters` binds the district filter to the dropdown in the `מחוז` slicer and raises the existing anchor when that dropdown is not found.

**Independent Test**: After T004, `_slicer_for` in `pages/marsal/page.py` calls `_filter_dropdown_name` and, when that returns `""`, raises `dashboard.right_sidebar.filters[district]: העוגן לא נמצא ולכן הבלוק לא נבדק` for `slicer_id` `district`. `SlicerDefinition.role_name` is never the Hebrew `label` on that failure. The browser gate stays in T006.

### Implementation for User Story 1

- [X] T004 [US1] In `pages/marsal/page.py` `_slicer_for`, replace `live_name = self._combobox_name_for_caption(role_name) or role_name` with `live_name = self._filter_dropdown_name(role_name)`. When `live_name` is empty, `raise _anchor(f"dashboard.right_sidebar.filters[{slicer_id}]")` before constructing `Slicer`. Pass `live_name` as `SlicerDefinition.role_name` and as the name given to `_frame_for_role("combobox", live_name)`. Do not pass `role_name` (the YAML label) to `Slicer` when the lookup is empty. Leave the `settle` hook on `wait_for_dashboard_idle`. Leave the visibility check, the shown-text check, `slicer.select`, Escape, and `wait_for_dashboard_idle` in `apply_dashboard_filters` as they are. Leave the `try`/`except` in `_read_filter_values` as it is, so a raised anchor there still leaves `displayed` empty. Do not edit `core/components/slicer.py`. Do not edit `data/marsel/db_sanity.yaml`. Do not add `MahoznamePQR`.

**Checkpoint**: An empty dropdown lookup fails with the existing filter anchor. A successful lookup hands `Slicer` the dropdown `aria-label`. District is not a special case. The golden file is unchanged. The sanity gate has not been run yet.

---

## Phase 4: User Story 2 - The other sidebar filters use the same lookup (Priority: P1)

**Goal**: Sub-district, authority, desks, request status, and need status go through `_filter_dropdown_name`. The date control stays on `_date_fields`.

**Independent Test**: After T005, `apply_dashboard_filters` and `_read_filter_values` still pass each item's YAML `label` into `_slicer_for` with no `slicer_id` branch. `_filter_dropdown_name` skips `SlicerDate`. `pytest` for the whole golden test remains T006.

### Implementation for User Story 2

- [X] T005 [US2] In `pages/marsal/page.py`, keep the `for item in sidebar.get("filters")` loop in `apply_dashboard_filters` passing `str(item.get("label") or "")` into `_slicer_for` for every entry, including `sub_district`, `authority`, `desks`, `request_status`, and `need_status`. Keep `_read_filter_values` calling `_slicer_for(slicer_id, role_name)` with that same label. Remove any `if slicer_id == "district"` branch or `MahoznamePQR` literal added in T003 or T004. In `_filter_dropdown_name`, a dropdown with `aria-label` `SlicerDate` does not count toward the exactly-one dropdown, and an ancestor with two or more remaining dropdowns causes that `span.textRun` to be skipped. Do not edit `_date_fields`. Do not edit the date-range block at the start of `apply_dashboard_filters` (`בין התאריכים` stays on `_date_fields` / `_write_input`). Do not edit `core/components/slicer.py` or `data/marsel/db_sanity.yaml`.

**Checkpoint**: Every sidebar filter uses one lookup. The date range writer is unchanged. The sanity gate has not been run yet.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Run the existing Marsal golden test and confirm the frozen files stayed frozen

- [X] T006 From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden -m sanity -v`. Pass means the test gets past `dashboard.right_sidebar.filters[district]` and the golden comparison finishes. The district combobox that was operated has `aria-label` `MahoznamePQR`, read by `_filter_dropdown_name`, and that string is still absent from `pages/marsal/page.py`. On `dashboard.right_sidebar.filters[<id>]: העוגן לא נמצא ולכן הבלוק לא נבדק`, fix `_filter_dropdown_name` or the empty-name raise in `_slicer_for` and run the same command again. Do not hardcode `MahoznamePQR` in that fix. If `Slicer.select` times out on the option after the combobox opens, stop and report the combobox `aria-label` and the listbox accessible name. Do not edit `core/components/slicer.py` for that timeout. A later `ui=` versus `golden=` mismatch on a non-filter path is reported and not rewritten: do not edit `data/marsel/db_sanity.yaml`, and do not start another run for that mismatch. Edit `tests/sanity/marsal_dashboard/yaml_screen.py` or `test_dashboard_sanity.py` only when the page lookup cannot satisfy the current comparison. Do not edit `core/` or `tests/ui/marsal_dashboard/`. Report the command and pass or fail. Result: failed in `result/runs/20261216_142606` (164.56s). The local interpreter is `.venv\Scripts\python.exe`. The run logged `סינון UI — MahoznamePQR` = `מחוז דן` and got past district. The compare then failed on `dashboard.top_kpis[total_supplied_resource_items].value` (`ui=''` against golden `0`). That is a non-filter mismatch. The golden file was not edited. No second run.
- [X] T007 Confirm `data/marsel/db_sanity.yaml` has no diff. Confirm `MahoznamePQR` does not appear in `pages/marsal/page.py` or in `tests/sanity/marsal_dashboard/`. Confirm `core/components/slicer.py`, `core/portal/page.py`, `specs/062-marsal-dashboard-sanity/`, `specs/071-marsal-brand-logo/`, and `specs/072-yaml-sanity-suite/` have no diff from this work. Do not switch git branches.

**Checkpoint**: The Marsal golden test has been run. The golden file is unchanged. `core/` and the rescue, suite, and brand specs are unchanged.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks US1 and US2.
- **User Story 1 (Phase 3)**: Depends on T003. No dependency on US2.
- **User Story 2 (Phase 4)**: Depends on T004. It edits the same page after `_slicer_for` calls `_filter_dropdown_name`.
- **Polish (Phase 5)**: Depends on T005.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T003. Removes the Hebrew `role_name` fallback and raises the district anchor when the dropdown name is missing. Does not require a per-filter branch.
- **User Story 2 (P1)**: Starts after T004. Same file as US1, so it is not parallel with US1. It keeps the one lookup on every filter label and leaves the date writer in place.

### Within Each User Story

- US1: T004 is the only edit. It depends on `_filter_dropdown_name` from T003.
- US2: T005 keeps the loop generic and the `SlicerDate` exclusion. It does not add a second click path.
- No new test file is written before implementation. T006 runs the existing test after both stories.

### Parallel Opportunities

- T002 can run with T001 (read-only, different files).
- T003, T004, and T005 all touch `pages/marsal/page.py` and stay sequential.
- T007 stays after T006 because T006 may still edit the page.

---

## Parallel Example: User Story 1

```text
# T001 and T002 only. US1 has no [P] tasks: the edit is pages/marsal/page.py.

T001: Confirm .specify/feature.json pins specs/073-marsal-filter-dropdown
T002: Inventory the district leaves and _slicer_for without editing
```

US2 has no parallel task. The filter loop and `_filter_dropdown_name` are the same file.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: `_filter_dropdown_name`.
3. Complete Phase 3: `_slicer_for` uses that name and raises the existing anchor when it is empty.
4. **STOP and VALIDATE**: A missing dropdown raises `dashboard.right_sidebar.filters[district]: העוגן לא נמצא ולכן הבלוק לא נבדק` without passing `מחוז` to `Slicer`. The sanity file can stay red until T006 because the browser has not been run.

### Incremental Delivery

1. Setup + Foundational → the new lookup exists. `apply_dashboard_filters` still uses the old caption path.
2. User Story 1 → `Slicer` receives the dropdown `aria-label`. The Hebrew fallback is gone.
3. User Story 2 → the same method serves the other five filters, and `SlicerDate` stays off this lookup. Then T006 runs the golden gate.
4. T007 confirms the YAML, `core/`, and specs 062, 071, and 072 were not edited.

### Parallel Team Strategy

One developer. US1 and US2 both edit `pages/marsal/page.py`, so they stay in order T003 → T004 → T005 → T006.

---

## Notes

- [P] tasks = different files, no dependencies.
- [US1] and [US2] map to the two P1 stories in spec.md.
- The shippable gate is T006. US1 alone does not turn the sanity test green.
- Do not copy `MahoznamePQR` into Python. `_filter_dropdown_name` reads it from the district dropdown's `aria-label`.
- If the listbox accessible name differs from that `aria-label`, T006 stops. `core/components/slicer.py` stays unchanged.
- Commit only when the user asks.

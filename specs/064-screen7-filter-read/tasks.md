---
description: "Task list for the Screen 7 policy filter read"
---

# Tasks: Screen 7 Policy Filter Read

**Input**: Design documents from `/specs/064-screen7-filter-read/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen7-filter-read.md, quickstart.md

**Tests**: The Screen 7 sanity module already exists and fails on `dashboard.screen_7_educational_institutions.filters.מדיניות_התגוננות` (`ui='בחירת שורה'` against golden `חלקית`). Do not add a test file. US1 re-runs that module. US2 re-runs Screens 6, 4, and 5. Screen 6 already passes. Fleet smoke is not a gate: `core/portal` and `core/components` are not edited.

**Organization**: Tasks follow user stories in spec.md. US1 returns the selected policy chip. US2 keeps the Screen 6 district chip and keeps Screens 4 and 5 green. The chrome predicate is foundational because both stories use it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1 or US2 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`AuthoritiesStatusPage`)
- Golden record (do not edit): `data/reshuyot/db_sanity.yaml`
- Existing Screen 7 test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`
- Regression tests (do not edit): `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py`, `test_screen4_sanity.py`, `test_screen5_sanity.py`
- Assertion helper (do not edit): `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- Contract: `specs/064-screen7-filter-read/contracts/screen7-filter-read.md`
- OFF-LIMITS: `core/portal/`, `core/components/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/yaml_screen.py`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`, `tests/helpers/`, `db/`, root `conftest.py`, `specs/063-screen6-district-filter/`

Do not switch git branches. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed `חלקית`, `מחוז צפון`, or any other golden label in `pages/authorities_status/page.py`. Do not extend `_FILTER_ROLES`. Do not change `_filter_host`, `_select_sandbox`, `apply_block_filters`, the call order inside `_read_block_filter`, `_checked_slicer_labels`'s query, `read_block_metrics`, or `read_screen_1_metrics`. Do not edit `_SKIP_CELL` or `_is_list_chrome`. Comments inside edited functions stay English. Hebrew stays in the YAML and in locator strings that already exist.

Two chrome spellings are different code points. `בחר` is U+05D1 U+05D7 U+05E8 and does not match `בחירת שורה`. `בחיר` is U+05D1 U+05D7 U+05D9 U+05E8 and does match `בחירת שורה` and `בחירת מחוז`. A check needs both, plus `גלול`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the readers that already exist

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/064-screen7-filter-read"`. Git checkout stays `054-authorities-screen2-sanity`. Do not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, or `specs/063-screen6-district-filter/`.
- [X] T002 [P] Inventory without editing `pages/authorities_status/page.py`. Confirm `_sandbox_tokens` returns titles for a role name that starts with `בחיר` from the single non-prompt `ul.TokensContainer` when siblings still prompt, and skips that scan otherwise. Confirm `_chips` calls `_sandbox_tokens` only after the placeholder input is missing or its inner-text list is empty. Confirm `_read_block_filter` tries `_chips`, then `_checked_slicer_labels`, then a combobox, then `_filter_host` text, then `_value_for_filter_label`. Confirm the host loop drops a line that starts with `בחר` or `גלול` and then returns `lines[0]`. Confirm `_filter_host` climbs to `visualContainer` and is not part of this edit. In `data/reshuyot/db_sanity.yaml`, confirm `dashboard.screen_7_educational_institutions.filters.מדיניות_התגוננות` is the string `חלקית` and the other Screen 7 filters are `null`, confirm Screen 6 `בחירת_מחוז` is `מחוז צפון`, confirm Screen 5's only non-null filter is the list `בחירת_משימות_מתוך_יעדים`, and confirm Screen 4's filters are all `null`.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: One chrome predicate both stories call. Live read behavior stays until a story wires it.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, add `_filter_chrome(text: str) -> bool` next to `_plain`. It returns true when `_plain(text)` starts with `בחר` (U+05D1 U+05D7 U+05E8), or starts with `בחיר` (U+05D1 U+05D7 U+05D9 U+05E8), or starts with `גלול`. Do not call it yet. Do not change `_chips`, `_sandbox_tokens`, `_read_block_filter`, `_sandbox_chip`, or `_value_for_filter_label` in this task. The comment on the new function is English. Do not put `חלקית` in the function.

**Checkpoint**: The predicate exists and nothing calls it. Screen 7 still fails the same way. Screen 6 is unchanged.

---

## Phase 3: User Story 1 - Selected policy chip is read back (Priority: P1) 🎯 MVP

**Goal**: After Screen 7 selects `מדיניות_התגוננות`, `_read_block_filter("מדיניות_התגוננות", many=False)` returns the chip label, so the golden string matches. `בחירת שורה` is not that value.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

### Implementation for User Story 1

- [X] T004 [US1] In `_sandbox_tokens` in `pages/authorities_status/page.py`, keep the existing `if wanted.startswith("בחיר")` block where it is, including its place before `if named_empty`. After that block, when `wanted` does not start with `בחיר` and `named_empty` is false, run the same sibling scan: a sibling counts as a prompt when its placeholder, label, or text starts with `בחיר` or `בחר`; skip those siblings; collect accepted titles from the other containers; when at least one sibling prompts and exactly one unique title list remains, return `(True, that list)`. When `named_empty` is true, do not run this new scan; keep the existing `return True, []`. In `_accepted`, drop a title that starts with `בחר` as well as one that starts with `בחיר` or `גלול`, by calling `_filter_chrome`. Extend `_is_prompt` so a field that starts with `בחר` is also a prompt. `בחירת …` already matches `בחיר`, so this extra spelling does not change which `בחירת` containers the existing branch skips. Do not collect a title outside the matched container. Do not hardcode `חלקית`.
- [X] T005 [US1] In `pages/authorities_status/page.py`, pass filter-read chrome through `_filter_chrome` so `בחירת שורה` cannot be chosen. Sites: the inner-text drop in `_chips`; the chip, checked-label, combobox, and host-line filters in `_read_block_filter`, including the `rest.startswith("בחר")` checks on a line that begins with the role name; the `picked.startswith("בחר")` checks after `_sandbox_chip` and `_value_for_filter_label` evaluate calls. In the JavaScript of `_sandbox_chip` (`chipText`) and of `_value_for_filter_label` (`token_script`, `climb_script`, `shadow_script`), treat a string as chrome when it starts with `בחר` or `בחיר` or `גלול`. Do not change when those scripts run. Do not change the branch order inside `_read_block_filter`. Do not change `_filter_host`. `many=False` still returns one string. `many=True` still returns a list. Do not put `חלקית` in the page.
- [ ] T006 [US1] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`. Pass means `dashboard.screen_7_educational_institutions.filters.מדיניות_התגוננות` equals `חלקית`. `ui='בחירת שורה'` is still a failure. If it fails on that field, fix `_sandbox_tokens`, `_chips`, or the host-line filter in `pages/authorities_status/page.py` and run the same command once more. Do not edit `data/reshuyot/db_sanity.yaml`. Do not edit `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` or `tests/sanity/authorities_status_dashboard/yaml_screen.py`. A different real label is a failure, not a YAML edit. Do not start a third run. Report the command and pass or fail. Result: the filter field matches `חלקית` (the run continues into `summary` and then the donut). The module still fails later, in `result/runs/20261210_093601`, on `educational_institutions.סך_הכל` (`ui='100'` against golden `12`). That number is the donut center percent, not the filter chip.

**Checkpoint**: Screen 7 reads the selected policy chip. The golden file is unchanged.

---

## Phase 4: User Story 2 - Screen 6 and Screens 4–5 stay green (Priority: P1)

**Goal**: The district chip on Screen 6 still reads back, Screen 5's task list still matches, and Screen 4's null filters stay uncompared.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`, then the Screen 4 and Screen 5 modules.

### Implementation for User Story 2

- [X] T007 [US2] In `pages/authorities_status/page.py`, keep the Screen 6 path and the empty path. The original `if wanted.startswith("בחיר")` block in `_sandbox_tokens` still runs for `בחירת מחוז` and still returns that container's titles. The new scan does not run for a role name that starts with `בחיר`, and it does not run when `named_empty` is true, so an identified empty control does not inherit a sibling chip. `_chips` still returns the inner-text list when `input[placeholder='<role name>']` is present and that list is non-empty. `_checked_slicer_labels` is unchanged except that `_read_block_filter` drops a checked label `_filter_chrome` accepts; a task name does not start with `בחר`, `בחיר`, or `גלול`. Do not change `_select_sandbox` or `_filter_host`. Screen 1's `_chips("בחירת מחוז")` call stays on the placeholder path.
- [X] T008 [US2] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`, then `pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v`, then `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`. All three must pass. Screen 6 must still match `בחירת_מחוז`. Screen 4 has only null filters. Screen 5 must still match `בחירת_משימות_מתוך_יעדים`. If one fails because the new scan or the chrome predicate replaced a value that already matched, fix that branch in `pages/authorities_status/page.py` and re-run only the failed file once. Do not edit `data/reshuyot/db_sanity.yaml`. Do not start a third run of any file. Report each command and pass or fail. Result: Screen 6 passed in `result/runs/20261210_094043`. Screen 4 passed in `result/runs/20261210_094304`. Screen 5 passed in `result/runs/20261210_094516`.

**Checkpoint**: Screen 6 still reads the district chip. Screens 4 and 5 still match their golden blocks.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the edit stayed inside the page-object read

- [ ] T009 Confirm the diff edits only `pages/authorities_status/page.py` plus this feature's specs under `specs/064-screen7-filter-read/`. Confirm it does not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, or `specs/063-screen6-district-filter/`. Confirm `pages/authorities_status/page.py` contains no new literal `חלקית` and no new literal `מחוז צפון`. Confirm comments added in `_filter_chrome`, `_sandbox_tokens`, `_chips`, and `_read_block_filter` are English. Confirm `_filter_host`, `_select_sandbox`, `_FILTER_ROLES`, and the call order inside `_read_block_filter` are unchanged. Fleet smoke is not required. Do not re-run Screens 1–3 unless the placeholder-present branch of `_chips` changed which labels it returns; if it changed, run `pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v` and report that result.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks both user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. No dependency on User Story 2.
- **User Story 2 (Phase 4)**: Depends on Foundational and on the wiring in User Story 1. Both stories edit `pages/authorities_status/page.py`.
- **Polish (Phase 5)**: Depends on User Story 1 and User Story 2.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T003. Delivers the selected policy chip. MVP.
- **User Story 2 (P1)**: Starts after T005. Confirms Screen 6 and Screens 4 and 5. It does not add a second lookup.

### Within Each User Story

- T004 before T005. Both edit `pages/authorities_status/page.py`. T005 assumes the non-`בחיר` scan already returns the chip.
- T006 after T005. The Screen 7 pytest is the story check, not a new test file.
- T007 after T005. T008 after T007.

### Parallel Opportunities

- T002 can run alongside T001. Both are read-only and touch different files.
- T004 and T005 cannot run in parallel. They edit the same page.
- User Story 2 cannot run in parallel with User Story 1. It checks the same methods.
- The three pytest files in T008 run one after another. They share one live portal session only if a single pytest command is used; this task runs them as three commands.

---

## Parallel Example: Setup

```text
Task: "Confirm .specify/feature.json pins specs/064-screen7-filter-read"
Task: "Inventory _sandbox_tokens, _read_block_filter, and the Screen 7 golden filter without editing"
```

User Story 1 and User Story 2 have no parallel tasks. Each step edits `pages/authorities_status/page.py` or runs the check that depends on that edit.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: `_filter_chrome` in `pages/authorities_status/page.py`.
3. Complete Phase 3: accept the non-`בחיר` token, reject both chrome spellings, then run Screen 7.
4. **STOP and VALIDATE**: `מדיניות_התגוננות` equals `חלקית`.

### Incremental Delivery

1. Setup and the chrome predicate add no behavior.
2. User Story 1 makes the selected policy chip readable. Screen 7 is the MVP check.
3. User Story 2 locks the Screen 6 path and re-runs Screens 6, 4, and 5.
4. Polish confirms the golden file, the tests, and `core/` were not edited.

### Parallel Team Strategy

One implementer. The predicate, the token scan, and the host filter are the same page object, and the live sanity checks share the portal. Do not split T004 and T005 across two edits that land separately.

---

## Notes

- [P] is only on T002. Every other task is sequential.
- [US1] and [US2] map to spec.md. Setup, Foundational, and Polish have no story label.
- The Screen 7 test already encodes `חלקית`. Do not copy that string into the page.
- `בחירת שורה` against the golden policy is a failure. Do not write the row selector into the YAML.
- Commit after each task or logical group only when the user asks for a commit.

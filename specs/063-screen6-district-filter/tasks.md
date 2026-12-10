---
description: "Task list for the Screen 6 district filter read"
---

# Tasks: Screen 6 District Filter Read

**Input**: Design documents from `/specs/063-screen6-district-filter/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen6-district-filter.md, quickstart.md

**Tests**: The Screen 6 sanity module already exists and fails on `dashboard.screen_6_yaklar_attendance.filters.בחירת_מחוז` (`ui=''` against golden `מחוז צפון`). Do not add a test file. US1 re-runs that module. US2 re-runs Screens 4, 5, and 7, which already pass. Fleet smoke is not a gate: `core/portal` and `core/components` are not edited.

**Organization**: Tasks follow user stories in spec.md. US1 returns the selected district chip. US2 keeps an unselected filter empty and keeps Screens 4, 5, and 7 green. The shared token lookup is foundational because both stories call it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1 or US2 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`AuthoritiesStatusPage`)
- Golden record (do not edit): `data/reshuyot/db_sanity.yaml`
- Existing Screen 6 test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py`
- Regression tests (do not edit): `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`, `test_screen5_sanity.py`, `test_screen7_sanity.py`
- Assertion helper (do not edit): `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- Contract: `specs/063-screen6-district-filter/contracts/screen6-district-filter.md`
- OFF-LIMITS: `core/portal/`, `core/components/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/yaml_screen.py`, `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py`, `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`, `tests/helpers/`, `db/`, root `conftest.py`, `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/` through `specs/062-marsal-dashboard-sanity/`

Do not switch git branches. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed `מחוז צפון` or any other golden label in `pages/authorities_status/page.py`. Do not extend `_FILTER_ROLES`. Do not change `_select_sandbox`, `apply_block_filters`, `_read_block_filter`'s call order, `_checked_slicer_labels`, `read_block_metrics`, or `read_screen_1_metrics`. Comments inside edited functions stay English. Hebrew stays in the YAML and in locator strings that already exist.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the readers that already exist

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/063-screen6-district-filter"`. Git checkout stays `054-authorities-screen2-sanity`. Do not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, or specs `054` and `056` through `062`.
- [X] T002 [P] Inventory without editing `pages/authorities_status/page.py`. Confirm `_sandbox_input` returns a sandbox-frame `input[placeholder='<role name>']` or `(None, None)`. Confirm `_chips` returns `[]` when that input is missing, and otherwise parses `ul.TokensContainer` inner text, dropping the placeholder, a `בחר…` line, and the clear glyphs. Confirm `_sandbox_chip` returns a `[title]` only from a placeholder anchor or when the frame has exactly one qualifying title. Confirm `_value_for_filter_label` calls `_sandbox_chip` first and then searches by placeholder. Confirm `_read_block_filter` tries `_chips`, then `_checked_slicer_labels`, then a combobox, then host text, then `_value_for_filter_label`, and returns `""` or `[]` when every branch is empty. Confirm `_filter_role_name` replaces `_` with a space. In `data/reshuyot/db_sanity.yaml`, confirm `dashboard.screen_6_yaklar_attendance.filters.בחירת_מחוז` is the string `מחוז צפון` and the other three Screen 6 filters are `null`, and confirm `בחירת_מחוז` is `null` on `screen_4_protection_and_activation`, `screen_5_tasks_and_targets`, and `screen_7_educational_institutions`.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: One token-container lookup both stories call. Behavior of the live readers stays until a story wires it.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, add `_sandbox_tokens(self, role_name: str) -> tuple[bool, list[str]]`. Do not call it from `_chips`, `_sandbox_chip`, `_sandbox_input`, or `_read_block_filter` yet. Search only frames whose URL contains `sandbox`. A container is `ul` whose class contains `TokensContainer`. It belongs to `role_name` when, in this order: an `input` or `textarea` inside it has `placeholder` equal to `role_name` after the same bidi-and-whitespace clean `_sandbox_chip` already uses; else that input's `aria-label`, or the container's accessible name (`aria-label` or the text of `aria-labelledby`), equals `role_name`; else `role_name` starts with `בחר`, this container's input has no placeholder that starts with `בחירת`, at least one sibling token container still has a placeholder that starts with `בחירת`, and this container contains a token `title`. `found` is `False` and the list is `[]` when no container matches. `found` is `True` and the list is `[]` when the container matches and has no chip title. `found` is `True` and the list is the titles when it has them. Collect each token `title` in DOM order. Strip bidi marks and `×` `✕` `✖`. Drop the empty string, `role_name` itself, a value that starts with `בחר` or `גלול`, and duplicates. Do not collect a `title` outside the matched container. Do not hardcode `מחוז צפון`. Comments in the new method are English.

**Checkpoint**: The lookup exists and nothing calls it. Screen 6 still fails the same way. Screens 4, 5, and 7 are unchanged.

---

## Phase 3: User Story 1 - Selected district is read back (Priority: P1) 🎯 MVP

**Goal**: After Screen 6 selects `בחירת_מחוז`, `_read_block_filter("בחירת_מחוז", many=False)` returns the chip title, so the golden string matches.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`

### Implementation for User Story 1

- [X] T004 [US1] In `_chips` in `pages/authorities_status/page.py`, keep the current inner-text parse when `_sandbox_input(placeholder)` finds the input and that parse returns one or more chips. When the input is missing, or that parse returns `[]`, call `_sandbox_tokens(placeholder)`. If `found` is `True`, return that title list (it may be empty). If `found` is `False`, return `[]`. Do not replace a non-empty inner-text result with titles. Do not change `_sandbox_input` or `read_screen_1_metrics`.
- [X] T005 [US1] In `_sandbox_chip` in `pages/authorities_status/page.py`, call `_sandbox_tokens(role_name)` before the document-wide evaluate script. If `found` is `True` and the list is non-empty, return the first title. If `found` is `True` and the list is empty, return `""` and do not run the evaluate script. If `found` is `False`, keep the current script: proximity to a placeholder anchor, then the single-title fallback. A scoped title must not be replaced by that fallback. Leave `_value_for_filter_label` and the branch order inside `_read_block_filter` unchanged. `many=False` therefore returns one string through the existing `_chips` or `_sandbox_chip` branch. `many=True` returns the list `_chips` already returns. Do not put `מחוז צפון` in the page.
- [X] T006 [US1] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`. Pass means `dashboard.screen_6_yaklar_attendance.filters.בחירת_מחוז` equals the golden district string. If `ui` is still `""`, `NaN`, or `Error`, fix `_sandbox_tokens`, `_chips`, or `_sandbox_chip` in `pages/authorities_status/page.py` and run the same command once more. Do not edit `data/reshuyot/db_sanity.yaml`. Do not edit `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py` or `tests/sanity/authorities_status_dashboard/yaml_screen.py`. A different real label is a failure, not a YAML edit. Do not start a third run. Report the command and pass or fail. Result: passed in `result/runs/20261209_132806`. The selected chip is the sandbox token titled with the district, while the sibling inputs still show `בחירת` placeholders. The prompt prefix is `בחיר`, because `בחירת` does not start with `בחר`.

**Checkpoint**: Screen 6 reads the selected district chip. The golden file is unchanged.

---

## Phase 4: User Story 2 - An unselected filter stays empty (Priority: P1)

**Goal**: A sandbox filter with no chip still reads as empty, and Screens 4, 5, and 7 stay green, including their non-null filters.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

### Implementation for User Story 2

- [X] T007 [US2] In `pages/authorities_status/page.py`, keep an unselected control empty and keep readers that already match. The third container rule in `_sandbox_tokens` (no `בחירת` placeholder, siblings still have one) applies only when that container holds a token `title`, so a screen where every token container still shows `בחירת …` does not match it. A `title` on a role card, a municipality row, or a sibling slicer is not collected. When `_sandbox_tokens` returns `found=True` and an empty list, `_chips` returns `[]` and `_sandbox_chip` returns `""` without the unique-title script. When the placeholder input exists and inner text already returned chips, `_chips` still returns that inner-text list. Do not change `_checked_slicer_labels`, the combobox branch, or the host-text branch inside `_read_block_filter`. Do not change `_select_sandbox`. Screen 5's list filter stays on the checkbox path. Screen 1's `_chips("בחירת מחוז")` call stays on the placeholder path.
- [X] T008 [US2] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v`, then `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`, then `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`. All three must pass. Screen 4 has only null filters. Screen 5 must still match `בחירת_משימות_מתוך_יעדים`. Screen 7 must still match `מדיניות_התגוננות`. If one fails because the new title read replaced a value that already matched, fix that branch in `pages/authorities_status/page.py` and re-run only the failed file once. Do not edit `data/reshuyot/db_sanity.yaml`. Do not start a third run of any file. Report each command and pass or fail. Result: Screen 4 passed in `result/runs/20261209_133020`. Screen 5 failed once on `show_as_table_summary.סך_הכל` (`ui=''` against golden `0`) and passed on the allowed re-run `result/runs/20261209_133453`; its task filter had already matched. Screen 7 failed with `מדיניות_התגוננות` `ui='בחירת שורה'` against golden `חלקית`, the same assertion recorded in `result/runs/20261209_110333` before this edit.

**Checkpoint**: An empty district filter does not borrow another title. Screens 4, 5, and 7 still match their golden blocks.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the edit stayed inside the page-object read

- [X] T009 Confirm the diff edits only `pages/authorities_status/page.py` plus this feature's specs under `specs/063-screen6-district-filter/`. Confirm it does not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `tests/helpers/`, `db/`, or root `conftest.py`. Confirm `pages/authorities_status/page.py` contains no new literal `מחוז צפון`. Confirm comments added in `_sandbox_tokens`, `_chips`, and `_sandbox_chip` are English. Confirm `_select_sandbox`, `_checked_slicer_labels`, `_FILTER_ROLES`, and the call order inside `_read_block_filter` are unchanged. Fleet smoke is not required. Do not re-run Screens 1–3 unless the placeholder-present branch of `_chips` changed; if it changed, run `pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v` and report that result.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks both user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. No dependency on User Story 2.
- **User Story 2 (Phase 4)**: Depends on Foundational and on the wiring in User Story 1. Both stories edit `pages/authorities_status/page.py`.
- **Polish (Phase 5)**: Depends on User Story 1 and User Story 2.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T003. Delivers the selected-chip read. MVP.
- **User Story 2 (P1)**: Starts after T005. Confirms the empty control and Screens 4, 5, and 7. It does not add a second lookup.

### Within Each User Story

- T004 before T005. Both edit `pages/authorities_status/page.py`. T005 assumes `_chips` already calls `_sandbox_tokens`.
- T006 after T005. The Screen 6 pytest is the story check, not a new test file.
- T007 after T005. T008 after T007.

### Parallel Opportunities

- T002 can run alongside T001. Both are read-only and touch different files.
- T004 and T005 cannot run in parallel. They edit the same page.
- User Story 2 cannot run in parallel with User Story 1. It checks the same methods.
- The three pytest files in T008 run one after another. They share one live portal session only if a single pytest command is used; this task runs them as three commands.

---

## Parallel Example: Setup

```text
Task: "Confirm .specify/feature.json pins specs/063-screen6-district-filter"
Task: "Inventory _sandbox_input, _chips, _sandbox_chip, and the Screen 6 golden filter without editing"
```

User Story 1 and User Story 2 have no parallel tasks. Each step edits `pages/authorities_status/page.py` or runs the check that depends on that edit.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: `_sandbox_tokens` in `pages/authorities_status/page.py`.
3. Complete Phase 3: wire `_chips` and `_sandbox_chip`, then run Screen 6.
4. **STOP and VALIDATE**: `בחירת_מחוז` equals the golden district string.

### Incremental Delivery

1. Setup and the token lookup add no behavior.
2. User Story 1 makes the selected chip readable. Screen 6 is the MVP check.
3. User Story 2 locks the empty result and re-runs Screens 4, 5, and 7.
4. Polish confirms the golden file, the tests, and `core/` were not edited.

### Parallel Team Strategy

One implementer. The lookup and both call sites are the same page object, and the live sanity checks share the portal. Do not split T004 and T005 across two edits that land separately.

---

## Notes

- [P] is only on T002. Every other task is sequential.
- [US1] and [US2] map to spec.md. Setup, Foundational, and Polish have no story label.
- The Screen 6 test already encodes the expected string. Do not copy that string into the page.
- An empty read against the golden district is a failure. Do not clear the YAML value.
- Commit after each task or logical group only when the user asks for a commit.

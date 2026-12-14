---
description: "Task list for the Screen 7 educational institutions donut total"
---

# Tasks: Screen 7 Donut Total Count

**Input**: Design documents from `/specs/067-screen7-donut-total/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen7-donut-total.md, quickstart.md

**Tests**: The Screen 7 sanity module already exists and fails on `dashboard.screen_7_educational_institutions.educational_institutions.סך_הכל` (`ui='100'` against golden `12`). Do not add a test file. US1 re-runs that module. US2 does not open the portal again. Fleet smoke is not a gate: `core/portal` and `core/components` are not edited.

**Organization**: Tasks follow user stories in spec.md. US1 stores the measure paired with the painted caption `סה"כ` on `סך_הכל`. US2 keeps a percent, a zero, and a grouped number from being stored as that total. Both stories edit `pages/authorities_status/page.py`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1 or US2 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`AuthoritiesStatusPage`)
- Golden record (do not edit): `data/reshuyot/db_sanity.yaml` block `dashboard.screen_7_educational_institutions`
- Existing Screen 7 test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`
- Assertion helper (do not edit): `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- Contract: `specs/067-screen7-donut-total/contracts/screen7-donut-total.md`
- OFF-LIMITS: `core/portal/`, `core/components/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, `specs/066-screen3-table-back/`, `specs/064-screen7-filter-read/`

Do not switch git branches. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed `12`, `100`, `100.0`, or `חלקית` in `pages/authorities_status/page.py` as the total, the percent, or the policy. Do not edit `_metric_near`, `_zipped_metrics`, `_adjacent_number`, `_measure_text`, `_percent_near_label`, `_filter_role_name`, `read_screen_7_metrics`, `read_block_metrics`, or the Hebrew-title donut branch of `_read_typed_visual`. Comments inside edited functions stay English. Hebrew stays in the YAML and in the caption the reader looks up (`סה"כ`).

The YAML key `סך_הכל` is spaced by `_filter_role_name` into `סך הכל`. That string is not painted. The painted totals token is `סה"כ`. The card title `מוסדות חינוך` is the heading above `100.0%` and is not the lookup key.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the leaf that returns `100`

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/067-screen7-donut-total"`. Git checkout stays `main`. Do not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `specs/066-screen3-table-back/`, or `specs/064-screen7-filter-read/`.
- [X] T002 [P] Inventory without editing `pages/authorities_status/page.py`. Confirm `_filter_role_name` (about line 6076) replaces `_` with a space, so `סך_הכל` becomes `סך הכל`. Confirm `_read_donut_measures` (about line 7109) sets a scalar leaf with `near = self._metric_near(blob, label, "digit")` and then `found[child] = near or self._donut_callout_number(blob, labels)` (about lines 7154–7155). Confirm `_donut_callout_number` (about line 7076) uses `(\d+(?:\.\d+)?)(?!\s*%)` (about line 7084) and returns the first short Hebrew token that is not contained in a known measure label. Confirm a label containing `אחוז` still calls `_percent_near_label` (about line 7151), and a nested dict such as `פירוט` still calls `_metric_near` once per leaf (about lines 7140–7148). Confirm `_read_typed_visual` calls `_read_donut_measures` only when `kind == "donut" and not title` (about line 7202). In `data/reshuyot/db_sanity.yaml`, confirm `dashboard.screen_7_educational_institutions.educational_institutions` has `סך_הכל: 12`, `אחוז_פתיחה: 100.0`, and `פירוט` of `12 / 0 / 0 / 0 / 0`, and confirm `filters.מדיניות_התגוננות` is `חלקית` and `date` is `10/06/2026`.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Keep the shared pairing helpers and the other Screen 7 readers fixed before either story edits the donut

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, leave these functions as they are for the rest of this slice: `_measure_text` (about line 142), `_filter_role_name` (about line 6076), `_metric_near` (about line 6876), `_adjacent_number` (about line 6895), `_zipped_metrics` (about line 6909), `_donut_measure_labels` (about line 6978), `_donut_measure_blob` (about line 6994), `_percent_near_label` (about line 7093), `read_block_metrics`, and `read_screen_7_metrics` (about line 9332). Leave the Hebrew-title donut branch of `_read_typed_visual` (the `status` / `count` / `percentage` path after the untitled-donut return, about line 7205) unchanged. Screen 4 donuts use that branch and do not call `_read_donut_measures`. The only later edits are `_read_donut_measures` and `_donut_callout_number`.

**Checkpoint**: Shared pairing and the Screen 4 donut branch stay. Screen 7 still fails the same way.

---

## Phase 3: User Story 1 - The institutions total is the count beside `סה"כ` (Priority: P1) 🎯 MVP

**Goal**: `educational_institutions.סך_הכל` is the count paired with the painted caption `סה"כ`. On the current screen that count is `12`. The donut center `100.0%` stays on `אחוז_פתיחה`.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

### Implementation for User Story 1

- [X] T004 [US1] In `_read_donut_measures` in `pages/authorities_status/page.py`, when the scalar YAML child is `סך_הכל`, set `found[child]` to `self._metric_near(blob, 'סה"כ', "digit")` and do not append `or self._donut_callout_number(...)`. Do not call `_metric_near` with `סך הכל` or with `מוסדות חינוך` for this leaf. Leave every other scalar leaf on `near or self._donut_callout_number(blob, labels)`. Leave the `אחוז` branch on `_percent_near_label`. Leave the nested `פירוט` loop on `_metric_near` per leaf. An empty `סה"כ` measure stays `""`. Do not replace it with the center percent. Do not hardcode `12`, `100`, or `100.0`. The comment on the totals branch is English.
- [ ] T005 [US1] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`. Pass means `dashboard.screen_7_educational_institutions.educational_institutions.סך_הכל` equals `12` under the golden date and `מדיניות_התגוננות`, and `אחוז_פתיחה` still matches `100.0` and `פירוט` still matches `12 / 0 / 0 / 0 / 0`. `ui='100'` is still a failure. If it fails on `סך_הכל`, read the assertion text and `screenshot.png` under `result/runs/<stamp>/authorities_status/screen7/`, fix only the totals branch in `_read_donut_measures` in `pages/authorities_status/page.py`, and run the same command once more. Do not edit `data/reshuyot/db_sanity.yaml`. Do not edit `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` or `tests/sanity/authorities_status_dashboard/yaml_screen.py`. Do not write `100` into the YAML. Do not start a third run. Report the command and pass or fail. Result: two runs, `result/runs/20261210_120513` and `result/runs/20261210_120659`, both ERROR in setup. Login succeeded, then `Page.goto` timed out after 30000ms before Screen 7 opened. The assertion on `סך_הכל` did not run. The page was not changed after the first run.

**Checkpoint**: Screen 7 reads the institutions total from `סה"כ`. The golden file is unchanged.

---

## Phase 4: User Story 2 - A different percent, a zero total, or a grouped total still reads as a count (Priority: P2)

**Goal**: `סך_הכל` stays the `סה"כ` measure when the center percent is not `100.0%`, when that measure is `0`, and when that measure is written with a comma or a grouping space. The callout scan does not treat a percent as a count.

**Independent Test**: The Screen 7 command in T005 covers the live `12`. This story checks the reader rules in `pages/authorities_status/page.py`. No second portal run.

### Implementation for User Story 2

- [X] T006 [US2] In `_donut_callout_number` in `pages/authorities_status/page.py`, change the number pattern so a match cannot be the integer prefix of a percent. The current pattern `(\d+(?:\.\d+)?)(?!\s*%)` (about line 7084) accepts `100` from `100.0%` because `.` is not `%`. The negative lookahead must also reject an optional `.` plus digits before `%`, so `100.0%`, `75.5%`, `0%`, and `0.0%` produce no number. A count that is not followed by `%` still matches. Keep the Hebrew token group, the known-label skip, and the first-hit return. This function is not the reader for `סך_הכל`. Do not call it from the totals branch added in T004. The comment or docstring stays English.
- [X] T007 [US2] In `_read_donut_measures` in `pages/authorities_status/page.py`, confirm the `סך_הכל` assignment from T004 stores the `_metric_near` string with no `or` and no `\d+` slice. A measure line `0` stays `0`. A measure line `1,234` or `1 234` stays that whole line, because `_metric_near` already returns it and `_assert_value` strips grouping marks. An empty result stays `""` and is not filled by `_donut_callout_number` or by the center percent. The `פירוט` loop and the `אחוז` branch are still the code T003 left in place. Do not start a pytest. Do not add a test file.

**Checkpoint**: A percent cannot become `סך_הכל`. Zero and grouped totals stay on the `סה"כ` pairing.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the edit stayed inside the two donut helpers

- [X] T008 Confirm the diff edits only `pages/authorities_status/page.py` plus this feature's specs under `specs/067-screen7-donut-total/`. Confirm it does not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, `specs/066-screen3-table-back/`, or `specs/064-screen7-filter-read/`. Confirm `pages/authorities_status/page.py` contains no new literal `12` used as the institutions total, no new literal `100` or `100.0` used as that total, and no new literal `חלקית`. Confirm comments added in `_read_donut_measures` and `_donut_callout_number` are English. Confirm `_metric_near`, `_zipped_metrics`, `_adjacent_number`, `_measure_text`, `_percent_near_label`, and `read_screen_7_metrics` are unchanged. Fleet smoke is not required. Screens 1–6 are not a gate. Result: this slice adds the `סה"כ` assignment in `_read_donut_measures` and the percent lookahead in `_donut_callout_number`. Those helpers, the golden file, the tests, and `core/` were not edited. `git diff` against HEAD also contains the uncommitted Screen 3 exit work from spec 066; this slice did not change that work.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks both user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. No dependency on User Story 2.
- **User Story 2 (Phase 4)**: Depends on Foundational and on the totals assignment in User Story 1. Both stories edit `pages/authorities_status/page.py`.
- **Polish (Phase 5)**: Depends on User Story 1 and User Story 2.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T003. Delivers the live `סה"כ` count. MVP.
- **User Story 2 (P2)**: Starts after T004. Keeps a percent, `0`, and a grouped measure from replacing that count. It does not add a second lookup and it does not open the portal again.

### Within Each User Story

- T004 before T005. T005 is the Screen 7 pytest, not a new test file.
- T006 after T004. T007 after T004 and T006. T007 reads the assignment T004 wrote.

### Parallel Opportunities

- T002 can run alongside T001. Both are read-only and touch different files.
- T004 and T006 cannot run in parallel. They edit `pages/authorities_status/page.py`.
- User Story 2 cannot run in parallel with User Story 1. It checks the assignment User Story 1 writes.
- T005 is the only pytest. Do not run it beside another authorities sanity module.

---

## Parallel Example: Setup

```text
Task: "Confirm .specify/feature.json pins specs/067-screen7-donut-total"
Task: "Inventory _read_donut_measures, _donut_callout_number, and the Screen 7 golden donut without editing"
```

User Story 1 and User Story 2 have no parallel tasks. Each step edits `pages/authorities_status/page.py` or checks the edit that came before it.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: leave the shared pairing helpers and the Screen 4 donut branch in `pages/authorities_status/page.py` as they are.
3. Complete Phase 3: read `סך_הכל` from `סה"כ`, then run Screen 7.
4. **STOP and VALIDATE**: `educational_institutions.סך_הכל` equals `12`.

### Incremental Delivery

1. Setup and the do-not-edit fence add no behavior.
2. User Story 1 makes the institutions total the `סה"כ` count. Screen 7 is the MVP check.
3. User Story 2 rejects a percent inside `_donut_callout_number` and keeps `0` and a grouped measure on the direct assignment.
4. Polish confirms the golden file, the tests, and `core/` were not edited.

### Parallel Team Strategy

One implementer. The totals leaf and the callout scan are the same page object, and the live sanity check uses the portal. Do not split T004 and T006 across two edits that land separately.

---

## Notes

- [P] is only on T002. Every other task is sequential.
- [US1] and [US2] map to spec.md. Setup, Foundational, and Polish have no story label.
- The Screen 7 test already encodes `12` and `100.0`. Do not copy those numbers into the page as the read result.
- `ui='100'` against golden `12` is a failure. Do not write `100` into the YAML.
- Commit after each task or logical group only when the user asks for a commit.

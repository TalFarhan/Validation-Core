---
description: "Task list for the Hasbara chart-host, hourly-label, and Screen 4 deferred-table revision"
---

# Tasks: Hasbara Dashboard UI Sanity Validation (chart host, hourly labels, Screen 4 body)

**Input**: Design documents from `/specs/049-hasbara-ui-validation/`

**Prerequisites**: plan.md revision 2026-12-16 remaining failures (required), spec.md (required), research.md R23–R25, data-model.md revision 2026-12-16 remaining mismatches, contracts/hasbara-ui-validation.md revision 2026-12-16, quickstart.md revision 2026-12-16

**Tests**: No new test module and no new test names. The ten functions in `tests/sanity/public_inquiries_dashboard/test_data_validation.py` stay. Browser checks are the five pytest commands in Phase 9. `core/` is not edited, so fleet smoke is not a gate.

**Supersedes**: The metadata, survey-settle, and platform-list checklist previously in this file (that revision's T001–T021), which is already implemented. `select_satisfaction_tab`, `_dashboard_info`, `items_are_visible`, and the Screen 3 per-region settle stay as shipped. This revision edits `pages/public_inquiries/page.py`, `tests/sanity/public_inquiries_dashboard/test_data_validation.py`, and three surgical spots in `data/hasbara/db_sanity.yaml`. It does not edit Screen 4 golden cells.

**Working tree**: Edit files in place. Do not `git checkout`, `git restore`, or otherwise revert uncommitted work. Do not run `/speckit-git-commit`. Do not start these tasks until this list is approved. This file is the tasks phase. It does not change production code, tests, or YAML by itself.

**Organization**: Tasks follow the six user stories in spec.md. The chart-host rule and the row-identity rule block the stories that read charts and grids. YAML edits share one file and stay sequential.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1–US6 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Sanity test: `tests/sanity/public_inquiries_dashboard/test_data_validation.py`
- Page: `pages/public_inquiries/page.py`
- Golden record: `data/hasbara/db_sanity.yaml` root `hasbara_dashboard`
- Contract: `specs/049-hasbara-ui-validation/contracts/hasbara-ui-validation.md`
- Research: `specs/049-hasbara-ui-validation/research.md` decisions R23, R24, R25
- OFF-LIMITS: `core/portal/`, `core/components/` (including `core/components/visual_table.py`), `pages/fleet_dashboard/`, `db/`, root `conftest.py`, `tests/ui/public_inquiries_dashboard/test_dashboard_smoke.py`, `specs/072-yaml-sanity-suite/`

Do not add `pages/public_inquiries/__init__.py`. New comments, docstrings, method names, and wait names stay English. Hebrew stays in YAML and in existing page constants. Do not call `page.wait_for_timeout` or `page.wait_for_load_state("networkidle")`. The page does not load the YAML. A wait has a deadline of `self.timeout`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the five remaining failures and the three guardrails without writing code

- [X] T001 Read `_visual_container`, `_read_category_chart`, `_map_category_row`, `_hourly_from_rows`, `_HOUR_LABEL`, `_read_grid`, `_map_table_rows`, `_INVESTIGATION_HEADERS`, `_FEEDBACK_HEADERS`, `_wait_until_ready` for `screen_4`, and `read_feedback_rows` in `pages/public_inquiries/page.py`. Read `assert_rows` and `test_hasbara_screen4_feedback_rows_match_golden` in `tests/sanity/public_inquiries_dashboard/test_data_validation.py`. Read `kpi_metrics.inquiries_summary.total_conversations`, the `customer_name` on request ids `124485` and `124484`, `leading_contact_channels` channel `מידע מהרשויות המקומיות`, and `feedback_investigation_table_data` in `data/hasbara/db_sanity.yaml`. Confirm the approved plan: the topics reader clicks the title chip, hourly labels drop `0:00`–`9:00`, Screen 4 is a deferred `visual-tableEx` with a header-only `.mid-viewport`, and the golden edits are the KPI key, the two customer spellings, and the one channel label. Do not edit any file (plan.md revision 2026-12-16 remaining failures, research.md R23–R25).

**Checkpoint**: The five failures and the three guardrails match the approved plan. No file has changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Chart-body selection and scroll-safe row identity, shared by Screens 1, 2, 3, and 4

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T002 Replace the host choice in `_visual_container` in `pages/public_inquiries/page.py`. Ignore a host that wraps the report chrome (the host that also contains the report title, or a host nearly the size of the iframe). Among the remaining visible hosts that contain the title and are chart-sized (height at least 80 and width at least 160), return the smallest. When no chart-sized host contains the title, treat the title as a detached text box: return the chart-sized visual that overlaps the title horizontally and whose top is at or just below the title bottom. For `נושאים מובילים` that host is the body of about 611×354, not the 164×43 title chip. For `פילוח פלטפורמות` that host is the sibling body under the 34px title, not the report host. Do not edit `core/components/visual_table.py`. Do not edit the sanity test or the YAML in this task. Depends on T001 (research.md R23, contract `_visual_container`).

- [X] T003 Change `_map_table_rows` in `pages/public_inquiries/page.py` so a row is kept or dropped by its full normalized tuple, not by `request_id` alone. Build each item from `header_map` as today, and still skip a total row whose first cell starts with `סה"כ` or `סה״כ`. The identity is the tuple of stripped field values in `header_map` key order. A tuple already stored is a virtual-scroll repeat and is dropped. A new tuple is appended even when `request_id` is blank or already present on a different tuple. Delete the branch that `continue`s when the id is empty or already in `found`. Keep first-seen order. Screen 2 identical re-reads collapse to one row. Screen 4 rows that share a blank or repeated `request_id` and differ in `phone_number` or any other field all stay. Do not key Screen 2 on `phone_number`. Do not edit `core/components/visual_table.py`, the sanity test, or the YAML in this task. Depends on T002 (research.md R25).

**Checkpoint**: A title chip and the report chrome are not chart hosts. Two different feedback rows with the same `request_id` both survive. Two identical scroll copies become one row.

---

## Phase 3: User Story 1 - Date range and default filters on every tab (Priority: P1) 🎯 MVP

**Goal**: The four filter tests stay green. This revision does not change date apply or slicer reads.

**Independent Test**: `pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -k "screen1_filters or screen2_filters or screen3_filters or screen4_filters"` in Phase 9.

### Implementation for User Story 1

- [X] T004 [US1] Leave `apply_date_range`, `_assert_date_and_filters`, `_apply_screen`, and `test_hasbara_screen1_filters_match_golden`, `test_hasbara_screen2_filters_match_golden`, `test_hasbara_screen3_filters_match_golden`, and `test_hasbara_screen4_filters_match_golden` unchanged in `pages/public_inquiries/page.py` and `tests/sanity/public_inquiries_dashboard/test_data_validation.py`. This revision does not add a task that edits those functions. Depends on T001 (spec.md User Story 1).

**Checkpoint**: Filter behavior is the behavior that already passes. Phase 9 rechecks it.

---

## Phase 4: User Story 2 - Written Response matches the golden KPIs and charts (Priority: P1)

**Goal**: Screen 1 KPI keys match the reader, `leading_topics` returns the 10 golden rows, and hourly labels are `00:00` through `23:00`.

**Independent Test**: `pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -k "screen1_filters or screen1_kpi or screen1_charts"`.

### Implementation for User Story 2

- [X] T005 [US2] In `_hourly_from_rows` in `pages/public_inquiries/page.py`, accept an hour cell of `H:MM` as well as `HH:MM`, and emit `HH:MM` (`0:00` becomes `00:00`, `9:00` becomes `09:00`, `10:00` stays `10:00`). Update `_HOUR_LABEL` only as far as this padding needs. Series names stay `מקסימום פניות` and `ממוצע פניות`. Do not compare or rewrite the golden series arrays. Do not edit the YAML in this task. Depends on T002 (research.md R24).

- [X] T006 [US2] In `_map_category_row` in `pages/public_inquiries/page.py`, add `ConversationLabels` to the `topic` aliases and `#CountTicketLabelID` to the `count` aliases. A numeric topic is still not required. Do not drop the existing Hebrew and English aliases. Do not edit the YAML in this task. Depends on T005 (research.md R23).

- [X] T007 [P] [US2] In `data/hasbara/db_sanity.yaml`, under `hasbara_dashboard.screen_1_written_response.kpi_metrics.inquiries_summary` only, rename the key `total_conversations` to `total_chats`. Leave the value `779`. Leave `total_requests: 1234`, `open_requests: 0`, `closed_requests: 1234`, and both duration widgets byte-for-byte. Do not edit `pages/public_inquiries/page.py` in this task. Depends on T001 (data-model.md revision 2026-12-16).

**Checkpoint**: Screen 1 filters, KPI, and charts pass. Language zero-count extras stay ignored. Golden topic counts and hourly series arrays are unchanged.

---

## Phase 5: User Story 3 - Written investigation rows match the golden sample (Priority: P1)

**Goal**: Requests `124485` and `124484` use the live customer spelling, and `124480` still reads `agent_name` `Admin` from the header `שם מטפל`.

**Independent Test**: `pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -k "screen2_investigation"`.

### Implementation for User Story 3

- [X] T008 [US3] Add `שם מטפל` to the `agent_name` aliases in `_INVESTIGATION_HEADERS` in `pages/public_inquiries/page.py`. Keep `שם נציג` and `נציג`. Do not change Screen 2's `assert_rows` key. It stays `request_id` in `tests/sanity/public_inquiries_dashboard/test_data_validation.py`. Do not edit the YAML in this task. Depends on T003 (research.md R25).

- [X] T009 [P] [US3] In `data/hasbara/db_sanity.yaml`, change `customer_name` from `Sureshbhadur Kunwar` to `Sureshbahadur Kunwar` on the two investigation rows whose `request_id` is `124485` and `124484`. Leave every other field on those rows, and leave the other 12 investigation rows, unchanged. Leave `124480` `agent_name: "Admin"`. Depends on T007 (data-model.md revision 2026-12-16).

**Checkpoint**: The 14 golden investigation rows match. Extra UI rows stay ignored. `124480` agent stays `Admin` because the header alias maps `שם מטפל`.

---

## Phase 6: User Story 4 - Satisfaction feedback matches the golden cards and bars (Priority: P1)

**Goal**: The contact-channel label matches the live singular form. Platform counts stay the golden numbers. The chart body comes from T002.

**Independent Test**: `pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -k "screen3_filters or screen3_surveys or screen3_distributions"`.

### Implementation for User Story 4

- [X] T010 [US4] In `data/hasbara/db_sanity.yaml`, under `hasbara_dashboard.screen_3_satisfaction_feedback.leading_contact_channels`, change the channel `מידע מהרשויות המקומיות` to `מידע מהרשות המקומית`. Leave `count: 9`. Leave the other five channels, `surveys_summary`, `message_reception`, both `service_reception.questions` blocks, and `platforms_breakdown` unchanged, including `Whatsapp`, `129`, `76.79%`, `33`, and `19.64%`. Do not edit `pages/public_inquiries/page.py` in this task. Depends on T009 (data-model.md revision 2026-12-16, research.md R23).

**Checkpoint**: Screen 3 filters and surveys stay green. Distributions pass, including `platforms_breakdown`, with no platform count edited.

---

## Phase 7: User Story 5 - Feedback investigation rows match the golden sample (Priority: P1)

**Goal**: Screen 4 waits for the deferred table body, reads distinct rows including blank and repeated ids, and looks those rows up by `request_id` or `phone_number`. A genuinely empty visual fails with a diagnostic. Golden Screen 4 cells stay.

**Independent Test**: `pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -k "screen4_feedback"`.

### Implementation for User Story 5

- [X] T011 [US5] In `_FEEDBACK_HEADERS` in `pages/public_inquiries/page.py`, rename the id field from `inquiry_id` to `request_id` and keep its aliases `מזהה פנייה`, `מזהה פניה`, and `מזהה בירור`. Rename `is_service_courteous` to `service_courteous`, `is_service_professional` to `service_professional`, and `did_info_help` to `info_helpful`. Add alias `שם מטפל` on `agent_name`, `מועד שליחת הסקר` on `survey_sent_time`, and `האם מידע סייע` on `info_helpful`. Keep the existing aliases. In `_read_grid`, choose the name `feedback grid` when `survey_sent_time` is in `header_map` (the check is no longer `"inquiry_id" in header_map`). Investigation grids still use the name `investigation grid`. Do not edit the YAML. Depends on T003 (research.md R25, contract revision 2026-12-16).

- [X] T012 [US5] Add a Screen 4 body wait in `pages/public_inquiries/page.py` and call it from `read_feedback_rows` before `_read_grid`. Do not run this wait for Screen 2. On the `visual-tableEx` host that contains `שליחת הסקר`: scroll that host into view; wait until any visible `[class*='spinner']` or `[aria-busy='true']` inside that host only is hidden (a missing spinner is success; do not wait on an iframe-wide spinner); then wait until `.mid-viewport` inside that host contains a non-header row or is taller than the header viewport. Bound every wait by `self.timeout`. Do not use `wait_for_timeout` or `networkidle`. If the deadline passes and the visual still has zero data rows (no `gridcell`, no `td`, no body `pivotTableCellWrap` beyond the header, `.mid-viewport` still header-sized), raise `AssertionError` with the message `Screen 4 feedback table rendered zero data rows for the applied date range` and do not call `VisualTable.read_rows`. When data cells exist, call `read_rows` as today. Call a page-local `pivotTableCellWrap` reader only when those cells exist in the DOM and `read_rows` raises `has no accessible table`. Map them with `_FEEDBACK_HEADERS` and then `_map_table_rows`. Do not use the pivot path on an empty body. Do not edit `core/components/visual_table.py` or `data/hasbara/db_sanity.yaml`. Depends on T011 (research.md R25).

- [X] T013 [US5] In `tests/sanity/public_inquiries_dashboard/test_data_validation.py`, add `_assert_feedback_rows(yaml_path, actual_rows, golden_rows)` and call it from `test_hasbara_screen4_feedback_rows_match_golden` instead of `assert_rows(..., "inquiry_id")`. Leave `assert_rows` unchanged for every other test, including Screen 2. The helper counts `request_id` in the golden rows. A golden row whose `request_id` is non-empty and appears once is found on `request_id`. A golden row whose `request_id` is blank or appears more than once is found on `phone_number`. Compare every golden field with `assert_value`. Extra UI rows do not fail. A missing key fails with `yaml_path`, the key that was used, and the golden value. Update the test docstring so it says `request_id`, with `phone_number` for a blank or repeated id. Do not rename the test. Do not edit `data/hasbara/db_sanity.yaml`, including `feedback_investigation_table_data`. Depends on T011 (research.md R25).

**Checkpoint**: Screen 4 either matches the golden rows, including the five blank ids and both `124386` rows, or it fails with the zero-row diagnostic. No Screen 4 golden cell is edited in either case.

---

## Phase 8: User Story 6 - Existing freshness smoke stays green (Priority: P2)

**Goal**: The smoke test and `core/` stay untouched. Fleet smoke is not run.

**Independent Test**: `git diff --name-only` is empty for `core/`, `tests/ui/public_inquiries_dashboard/`, and `pages/fleet_dashboard/`.

### Implementation for User Story 6

- [X] T014 [US6] Confirm this revision's diff does not include `core/`, `tests/ui/public_inquiries_dashboard/test_dashboard_smoke.py`, `pages/fleet_dashboard/`, or `specs/072-yaml-sanity-suite/`. Do not edit those paths. Do not run fleet smoke. Do not add a Hasbara label to `core/components/visual_table.py`. Depends on T012 and T013 (spec.md User Story 6, constitution Principle II).

**Checkpoint**: Off-limits paths are clean.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Run the approved pytest sequence. Report a Screen 4 field diff. Do not rewrite it into the golden file.

- [X] T015 Set `PLAYWRIGHT_BROWSERS_PATH` to `%USERPROFILE%\AppData\Local\ms-playwright` and run these commands in order with `.\.venv\Scripts\python.exe` from the repo root. `.\venv\Scripts\python.exe` is not the environment. Stop on the first failing command. If Screen 4 raises `Screen 4 feedback table rendered zero data rows for the applied date range`, stop and report that message. If a Screen 4 field compare fails, report the YAML path, the golden value, and the UI value, and do not edit `feedback_investigation_table_data` in `data/hasbara/db_sanity.yaml`. Do not git commit.

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = "$env:USERPROFILE\AppData\Local\ms-playwright"
.\.venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -k "screen1_filters or screen1_kpi or screen1_charts" -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -k "screen3_filters or screen3_surveys or screen3_distributions" -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -k "screen2_investigation or screen4_feedback" -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -k "screen2_filters or screen4_filters" -v
.\.venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -v
```

Depends on T004, T006, T007, T008, T009, T010, T012, T013, and T014 (quickstart.md revision 2026-12-16).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Starts immediately.
- **Foundational (Phase 2)**: Depends on T001. Blocks T005, T008, T011, and T012.
- **User Story 1 (Phase 3)**: Depends on T001. No code. Already green before this revision.
- **User Story 2 (Phase 4)**: Depends on T002. YAML key T007 depends only on T001 and can proceed beside the page edits.
- **User Story 3 (Phase 5)**: Depends on T003. YAML spelling T009 depends on T007 because both edit `data/hasbara/db_sanity.yaml`.
- **User Story 4 (Phase 6)**: Depends on T002 (chart body) and T009 (same YAML file).
- **User Story 5 (Phase 7)**: Depends on T003 and T011 before the wait and the test helper.
- **User Story 6 (Phase 8)**: Depends on the page and test edits being finished.
- **Polish (Phase 9)**: Depends on all story phases.

### User Story Dependencies

- **User Story 1 (P1)**: No code in this revision. Filter pytest is the regression check.
- **User Story 2 (P1)**: Starts after the chart-host rule. Independent of Screen 4.
- **User Story 3 (P1)**: Starts after tuple dedup. Independent of Screen 3.
- **User Story 4 (P1)**: Uses the chart-host rule from Phase 2. Its only new edit is the channel label, after the other YAML edits.
- **User Story 5 (P1)**: Uses tuple dedup from Phase 2. The test helper needs the page to emit `request_id`.
- **User Story 6 (P2)**: After the edits. Confirms `core/` and the smoke test were not touched.

### Parallel Opportunities

- T007 (YAML KPI key) can run beside T005 and T006 (page hourly and aliases).
- T009 (YAML customer names) can run beside T008 (investigation header alias) after T007.
- T004 (no-edit guard for filters) can run beside Phase 2.
- T010, T011, T012, and T013 stay sequential with their stated dependencies. T010 shares the YAML file with T009. T012 and T013 both follow T011. T012 and T013 edit different files and can run beside each other after T011.

---

## Parallel Example: User Story 2

```powershell
# Page edits stay sequential in pages/public_inquiries/page.py:
# T005 hourly padding, then T006 topic and count aliases

# Beside those page edits, one YAML key rename:
# T007 total_conversations -> total_chats in data/hasbara/db_sanity.yaml
```

---

## Implementation Strategy

### MVP First (User Story 2)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 4 (hourly padding, topic aliases, `total_chats`).
3. Stop and run the Screen 1 pytest command from T015.
4. User Story 1 is already green and has no code in this revision.

### Incremental Delivery

1. Setup + foundational chart host and tuple dedup.
2. User Story 2 → Screen 1 KPI and charts green.
3. User Story 3 → investigation rows green, including `Admin` via `שם מטפל`.
4. User Story 4 → distributions green, platform counts untouched.
5. User Story 5 → Screen 4 reads distinct rows, or fails with the zero-row diagnostic. Golden Screen 4 cells stay.
6. User Story 6 → off-limits diff is empty.
7. Phase 9 runs the full module.

### Parallel Team Strategy

1. One person owns `pages/public_inquiries/page.py` (T002, T003, T005, T006, T008, T011, T012).
2. Another owns `data/hasbara/db_sanity.yaml` in order T007, T009, T010.
3. The test helper T013 starts after T011's field names are fixed.

---

## Notes

- `[P]` tasks use different files and do not depend on an unfinished task.
- `[Story]` labels map to spec.md. Setup, Foundational, and Polish have no story label.
- `[US1]` is a guard, not a code change.
- Screen 4 golden cells are out of scope even when a field diff appears. Report the path, the golden value, and the UI value.
- Commit is out of scope. Do not run `/speckit-git-commit`.

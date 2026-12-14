---
description: "Task list for the Screen 7 institutions total column and the Screen 3 table exit"
---

# Tasks: Screen 7 Institutions Total and Screen 3 Table Exit

**Input**: Design documents from `/specs/068-screen7-total-screen3-exit/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen7-institutions-total.md, contracts/screen3-table-exit.md, quickstart.md

**Tests**: The sanity modules already exist. Do not add a test file. US1 re-runs `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`. US3 re-runs `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`. US2 does not open the portal. Polish re-runs the full `authorities_status_dashboard` sanity suite. Fleet smoke is not a gate: `core/portal` and `core/components` are not edited.

**Organization**: Tasks follow user-story priority in spec.md. US1 (P1) reads `סך_הכל` from the `סה"כ` column. US3 (P1) returns from `_back_to_report` when the Screen 3 report is already restored. US2 (P2) keeps a real `0`, a grouped measure, and a missing measure on that same column. US1 and US3 both edit `pages/authorities_status/page.py`, so they stay sequential.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, or US3 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`AuthoritiesStatusPage`)
- Golden record (do not edit): `data/reshuyot/db_sanity.yaml`
- Existing Screen 7 test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`
- Existing Screen 3 test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`
- Assertion helper (do not edit): `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- Contracts: `specs/068-screen7-total-screen3-exit/contracts/screen7-institutions-total.md`, `specs/068-screen7-total-screen3-exit/contracts/screen3-table-exit.md`
- Evidence: `result/runs/20261210_130755` (Screen 7 `ui='0' golden=12`; Screen 3 `export_grid=True` on the normal report)
- OFF-LIMITS: `core/portal/`, `core/components/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, `specs/066-screen3-table-back/`, `specs/067-screen7-donut-total/`

Do not switch git branches. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed `12`, `0` as a sentinel, `100`, `100.0`, `חלקית`, `ציון_סופי`, or `גליל עליון` in `pages/authorities_status/page.py` as the total, the percent, the policy, or the summary. Do not edit `_metric_near`, `_zipped_metrics`, `_adjacent_number`, `_measure_text`, `_percent_near_label`, `_donut_callout_number`, `_donut_measure_blob`, `_filter_role_name`, `read_screen_7_metrics`, `read_screen_3_metrics`, `_probe_show_table`, `_summary_mapping`, or `_read_screen3_table`. Comments inside edited functions stay English. Hebrew stays in the YAML and in the captions the reader looks up (`סה"כ"`, `חזרה לדוח`).

The YAML key `סך_הכל` is spaced by `_filter_role_name` into `סך הכל`. That string is not painted. The painted totals token is `סה"כ"`. The card title `מוסדות חינוך` is the heading beside `100.0%` and is not the lookup key. The current `_metric_near` call on `סה"כ"` returns a status `0` because `_zipped_metrics` pairs number lines with caption lines by index. `"0"` is non-empty, so the column above `סה"כ"` is never read.

The Screen 3 error flag is `_visible_export_grid()` inside `_back_to_report`. That locator matches the authority table, which is on screen in the normal report. The still-open check is `_export_grid_open()` (`_non_authority_export_grid`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record both failure sites

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/068-screen7-total-screen3-exit"`. Git checkout stays `main`. Do not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `specs/066-screen3-table-back/`, or `specs/067-screen7-donut-total/`.
- [X] T002 [P] Inventory without editing `pages/authorities_status/page.py` or `data/reshuyot/db_sanity.yaml`. In the page, confirm `_read_donut_measures` (about line 7113) sets `סך_הכל` with `self._metric_near(blob, 'סה"כ', "digit")` (about line 7158) and does not call `_donut_callout_number` for that leaf. Confirm `_metric_near` (about line 6876) returns `_zipped_metrics` before `_adjacent_number`. Confirm `_back_to_report` (about line 4562) raises `export_grid={export_open}` from `_visible_export_grid()` (about line 4570 and about line 4828) when `_click_back_to_report` (about line 4435) returns false. Confirm `_export_grid_open` (about line 5837) is `_non_authority_export_grid` (about line 5803), and `_compact_back_visible` (about line 5841) already walks `_export_search_roots` (about line 4333). Confirm `_summary_from_open_export` (about line 5937) reads rows and then calls `_back_to_report("show_as_table_summary")`. In `data/reshuyot/db_sanity.yaml`, confirm `dashboard.screen_7_educational_institutions.educational_institutions` has `סך_הכל: 12`, `אחוז_פתיחה: 100.0`, and `פירוט` of `12 / 0 / 0 / 0 / 0`, and confirm `dashboard.screen_3_reference_yaklar.show_as_table_summary` has `ציון_סופי: 100`.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Keep the shared readers fixed before either story edits the page

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, leave these functions as they are for the rest of this slice: `_measure_text` (about line 142), `_filter_role_name` (about line 6076), `_metric_near` (about line 6876), `_adjacent_number` (about line 6895), `_zipped_metrics` (about line 6909), `_donut_measure_labels` (about line 6978), `_donut_measure_blob` (about line 6994), `_donut_callout_number` (about line 7076), `_percent_near_label` (about line 7097), `_summary_mapping`, `_probe_show_table` (about line 5900), `_read_screen3_table`, `read_screen_3_metrics` (about line 5986), `read_block_metrics`, and `read_screen_7_metrics`. Leave the Hebrew-title donut branch of `_read_typed_visual` unchanged. Screen 4 donuts use that branch. The only later edits are a new caption-column method, the `סך_הכל` branch of `_read_donut_measures`, and `_back_to_report`.

**Checkpoint**: Shared pairing, the Screen 3 open path, and the Screen 4 donut branch stay. Both failures still reproduce the same way.

---

## Phase 3: User Story 1 - The institutions total is the `סה"כ` column (Priority: P1) 🎯 MVP

**Goal**: `educational_institutions.סך_הכל` is the measure in the same column as the painted `סה"כ` caption on the institutions card. On the current screen that measure is `12`. A status `0` and the center `100.0%` are not that column.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

### Implementation for User Story 1

- [X] T004 [US1] Add `_caption_column_measure(self, labels, caption) -> str` on `AuthoritiesStatusPage` in `pages/authorities_status/page.py`, next to `_read_donut_measures`. The docstring is English. The method evaluates inside `self.page.frames`, using the same host scoring `_donut_measure_blob` already uses (label length at least 3, score at least 12, smallest matching text). Do not change `_donut_measure_blob`. Do not read the newline blob. Inside that host, find an element whose folded text is exactly `caption` (`סה"כ"`, with `"` and `״` folded the way the blob script already folds quotes), whose text length is at most 16, and which is not inside `[role='grid']`, `[role='table']`, `[role='treegrid']`, or `[role='columnheader']`. If several remain, keep the one nearest the top of the host so the legend wins over the lower summary table. A measure candidate is an element in that host whose text has no `%` and is a number after commas, spaces, NBSP, and narrow NBSP are removed (the same shape `_measure_text` accepts). Its box bottom is at or above the caption box top, allowing 8px of slack. Its horizontal center is nearer to this caption than to any other element in the host whose folded text is `נפתחו פיזית באופן מלא`, `מקוון`, `קפסולות`, `סגורים`, or `סיום לימודים`. Return that element's full text, not a `\d+` slice. If none qualifies, return `""`. Do not call `_metric_near`, `_zipped_metrics`, `_adjacent_number`, or `_donut_callout_number`. Do not hardcode `12` or `0`.
- [X] T005 [US1] In `_read_donut_measures` in `pages/authorities_status/page.py`, when the scalar YAML child is `סך_הכל`, set `found[child]` to `self._caption_column_measure(labels, 'סה"כ')` and `continue`. Remove the `_metric_near(blob, 'סה"כ', "digit")` assignment for that leaf. Do not append `or self._metric_near(...)` or `or self._donut_callout_number(...)`. Do not look up `סך הכל` or `מוסדות חינוך`. Leave every other scalar leaf on `near or self._donut_callout_number(blob, labels)`. Leave the `אחוז` branch on `_percent_near_label`. Leave the nested `פירוט` loop on `_metric_near` per leaf. The comment on the totals branch is English.
- [ ] T006 [US1] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`. Pass means `dashboard.screen_7_educational_institutions.educational_institutions.סך_הכל` equals `12` under the golden date and `מדיניות_התגוננות`, and `אחוז_פתיחה` still matches `100.0` and `פירוט` still matches `12 / 0 / 0 / 0 / 0`. `ui='0'` is still a failure. If it fails on `סך_הכל`, read the assertion text and `screenshot.png` under `result/runs/<stamp>/authorities_status/screen7/`, fix only `_caption_column_measure` or the `סך_הכל` branch in `pages/authorities_status/page.py`, and run the same command once more. Do not edit `data/reshuyot/db_sanity.yaml`. Do not edit `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` or `tests/sanity/authorities_status_dashboard/yaml_screen.py`. Do not write `0` into the YAML when the `סה"כ` column shows `12`. Do not start a third run. Report the command and pass or fail.

**Checkpoint**: Screen 7 reads the institutions total from the `סה"כ` column. The golden file is unchanged.

---

## Phase 4: User Story 3 - Screen 3 already back on the report is not a missed exit (Priority: P1)

**Goal**: After the Screen 3 summary rows are read, a missing `'חזרה לדוח'` does not fail the test when the page is already the normal report. A non-authority export grid that is still open still requires the leave control. The authority table is not that grid.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`

### Implementation for User Story 3

- [X] T007 [US3] In `_back_to_report` in `pages/authorities_status/page.py`, keep the existing Escape only for `_menu_blocks_back()`. Keep the first `_click_back_to_report()` call. When that call returns false, call `_compact_back_visible(4000)`. That helper already searches `_export_search_roots()` (report content frame, every other `page.frames` entry, and the host page) and already bounds the wait at 4 seconds. If it returns true, call `_click_back_to_report()` once more. When a click returns true, keep the existing `_back_button_gone(timeout_ms=4000)` check and the existing "stayed visible" `AssertionError`. When no click succeeds, branch on `self._export_grid_open()` and do not call `_visible_export_grid()`. If `_export_grid_open()` is true, raise `AssertionError` with the name, the text `'חזרה לדוח' was not visible to leave Show as a table`, and `export_grid=True`. If `_export_grid_open()` is false, return without raising. Do not press Escape on that path. Do not change the open-failure sentence at the start of `_summary_from_open_export`, and do not change the empty-summary `AssertionError` after the `_back_to_report` call. The comment in `_back_to_report` is English.
- [X] T008 [US3] From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`. Pass means `show_as_table_summary` is read and the test exits. A screenshot that is already the normal report (`ציון סופי` `100` and the map, no `'חזרה לדוח'`) is not a failure. If it fails, read the assertion text and `screenshot.png` under `result/runs/<stamp>/authorities_status/screen3/`. If the picture is the normal report and the error still says `export_grid=True`, the flag is still `_visible_export_grid()`; fix only `_back_to_report` in `pages/authorities_status/page.py` and run the same command once more. If a non-authority export grid is still open and the control is visible in a frame, the 4s search missed it; fix only that search or the second click in `_back_to_report` and run the same command once more. Do not edit `data/reshuyot/db_sanity.yaml` or `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`. Do not start a third run. Report the command and pass or fail.

**Checkpoint**: Screen 3 returns the summary when the report is already restored. A still-open non-authority grid still requires `'חזרה לדוח'`.

---

## Phase 5: User Story 2 - A real zero total and a grouped total stay on that column (Priority: P2)

**Goal**: The `סה"כ` column measure is returned as its own text when it is `0`, when it is written with a comma or a grouping space, and when it is missing. A neighboring status `0` does not fill a non-zero column or an empty column.

**Independent Test**: The Screen 7 command in T006 covers the live `12`. This story checks `_caption_column_measure` in `pages/authorities_status/page.py`. No second portal run.

### Implementation for User Story 2

- [X] T009 [US2] In `_caption_column_measure` in `pages/authorities_status/page.py`, confirm the return value is the measure element's full text. A column whose text is `0` returns `0` and is not treated as missing because the string is falsy. A column whose text is `1,234` or `1 234` returns that whole text and is not reduced with a `\d+` or `\d++` match. No qualifying measure returns `""`, and that empty string is not replaced with a status `0`, with `_metric_near`, with `_donut_callout_number`, or with a node that contains `%`. A `0` whose nearest caption is `מקוון`, `קפסולות`, `סגורים`, or `סיום לימודים` is not returned when another measure is nearer to `סה"כ"`. If any of those rules is missing, fix only this method. Do not edit `_read_donut_measures` except to keep the T005 call. Do not start a pytest. Do not add a test file. The docstring stays English.

**Checkpoint**: Zero and grouped totals stay on the `סה"כ` column. A missing column stays empty.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the edit stayed on the authorities page, then run the full sanity suite

- [ ] T010 Confirm the diff for this slice edits only `pages/authorities_status/page.py` plus specs under `specs/068-screen7-total-screen3-exit/`. Confirm it does not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, `specs/066-screen3-table-back/`, or `specs/067-screen7-donut-total/`. Confirm `pages/authorities_status/page.py` contains no new literal `12` used as the institutions total, no new literal `100`, `100.0`, `חלקית`, `ציון_סופי`, or `גליל עליון` used as a read result. Confirm comments added in `_caption_column_measure`, `_read_donut_measures`, and `_back_to_report` are English. Confirm `_metric_near`, `_zipped_metrics`, `_adjacent_number`, `_measure_text`, `_donut_callout_number`, `_percent_near_label`, `_donut_measure_blob`, `read_screen_7_metrics`, and `read_screen_3_metrics` are unchanged. Confirm `_back_to_report` does not call `_visible_export_grid`. Fleet smoke is not required.
- [ ] T011 From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v`. Pass means Screens 1, 2, 3, 4, 5, 6, and 7 pass. Screen 5 shares `_back_to_report`; a still-open Screen 5 export must still leave through the control. If Screen 7 fails on `סך_הכל`, fix only `_caption_column_measure` in `pages/authorities_status/page.py`. If Screen 3 fails on `'חזרה לדוח'` while `screenshot.png` is the normal report, fix only `_back_to_report` in `pages/authorities_status/page.py`. If Screen 5 fails on the same leave helper, fix only `_back_to_report` so a non-authority grid that is still open still raises. Run the full command once more after a fix. Do not edit the golden YAML or the tests. Do not start a third full run. Report the command and pass or fail.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **User Story 1 (Phase 3)**: Depends on Foundational. No dependency on User Story 2 or User Story 3.
- **User Story 3 (Phase 4)**: Depends on Foundational. No dependency on the column reader. It edits `pages/authorities_status/page.py`, so it runs after User Story 1 instead of beside it.
- **User Story 2 (Phase 5)**: Depends on the method added in User Story 1. It does not depend on User Story 3.
- **Polish (Phase 6)**: Depends on User Story 1, User Story 3, and User Story 2.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T003. Delivers the live `סה"כ` column. MVP.
- **User Story 3 (P1)**: Starts after T006. Delivers the already-restored Screen 3 exit. It does not read the donut.
- **User Story 2 (P2)**: Starts after T004. Audits `0`, grouped text, and a missing measure on `_caption_column_measure`. It does not open the portal.

### Within Each User Story

- T004 before T005. T005 before T006. T006 is the Screen 7 pytest, not a new test file.
- T007 before T008. T008 is the Screen 3 pytest, not a new test file.
- T009 reads the method T004 added. It does not start pytest.

### Parallel Opportunities

- T002 can run alongside T001. Both are read-only and touch different files.
- T004, T005, T007, and T009 cannot run in parallel. They edit `pages/authorities_status/page.py`.
- T006 and T008 cannot run in parallel. Each opens the live portal.
- User Story 3 cannot run in parallel with User Story 1. Same page file.
- T011 is the only full-suite pytest. Do not run it beside T006 or T008.

---

## Parallel Example: Setup

```text
Task: "Confirm .specify/feature.json pins specs/068-screen7-total-screen3-exit"
Task: "Inventory _read_donut_measures, _back_to_report, and the two golden blocks without editing"
```

User Story 1, User Story 3, and User Story 2 have no parallel tasks. Each implementation step edits `pages/authorities_status/page.py` or checks the edit that came before it.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: leave the shared pairing helpers and the Screen 3 open path in `pages/authorities_status/page.py` as they are.
3. Complete Phase 3: read `סך_הכל` from the `סה"כ` column, then run Screen 7.
4. **STOP and VALIDATE**: `educational_institutions.סך_הכל` equals `12`.

### Incremental Delivery

1. Setup and the do-not-edit fence add no behavior.
2. User Story 1 makes the institutions total the `סה"כ` column. Screen 7 is the MVP check.
3. User Story 3 treats an already restored Screen 3 report as a clean exit and still fails a non-authority grid that stays open. Screen 3 is that check.
4. User Story 2 keeps `0`, `1,234`, and a missing measure on the column method. No second portal run.
5. Polish runs the full authorities sanity suite so Screens 1, 2, 4, 5, and 6 stay green.

### Parallel Team Strategy

One implementer. The column reader and the leave helper are the same page object, and the sanity checks use one portal session. Do not split T004 and T007 across two edits that land separately.

---

## Notes

- [P] is only on T002. Every other task is sequential.
- [US1], [US2], and [US3] map to spec.md. Setup, Foundational, and Polish have no story label.
- The Screen 7 test already encodes `12` and `100.0`. The Screen 3 test already encodes `ציון_סופי: 100`. Do not copy those numbers into the page as the read result.
- `ui='0'` against golden `12` is a failure when the `סה"כ` column shows `12`. Do not write `0` into the YAML.
- `export_grid=True` from `_visible_export_grid()` on the normal report is a failure of the flag. The authority table is not the export grid.
- Commit after each task or logical group only when the user asks for a commit.

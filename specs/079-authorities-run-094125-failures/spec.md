# Feature Specification: Fix Authorities Sanity Failures From Run 20261222_094125

**Feature Branch**: `test/rescue-dashborad` (spec directory `079-authorities-run-094125-failures`; planning does not switch the checkout)

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Fix run `20261222_094125` authorities sanity failures (5/7 failed). Screens 3 and 4 passed and stay the regression gate. Do not modify `core/`. Plan fixes for Screen 5 table view and navigation, Screen 1 survey count `53` vs `18`, and data mismatches on Screen 2 `protection_data` and Screen 7 `alerts.table_data` after DWH verification. Do not edit code until the plan is approved."

## Clarifications

### Session 2026-12-22

- Q: Which feature directory and git checkout? → A: New directory
  `specs/079-authorities-run-094125-failures`. `.specify/feature.json` is
  repointed here. Checkout stays `test/rescue-dashborad`. Spec 078 is the
  earlier authorities stabilize slice for run `20261220_084406`. It is not
  rewritten.
- Q: Which run is the evidence? → A: `result/runs/20261222_094125`.
  Screens 3 and 4 passed. Screens 1, 2, 5, 6, and 7 failed.
- Q: Did Screen 1 fail because Haifa filters did not apply? → A: No. The
  screenshot shows `מחוז חיפה`, `נפת גדור`, date `15/06/2025`, and painted
  survey count `18`. The assertion is `ui='53' golden=18`.
- Q: Is Screen 5 already in table view when the summary is read? → A: Yes.
  The screenshot shows `חזרה לדוח` and a grid with column `רשות`. The
  context menu on that grid is `הצג את הרמה הבאה` / `הרחב לרמה הבאה`.
- Q: Why did Screens 6 and 7 fail in under one second? → A: They never
  left Screen 5 table view. Visible controls include `חזרה לדוח`. Screen
  navigation titles are absent.
- Q: May the golden file change in this slice? → A: Not during reader
  fixes. Screen 2 and Screen 7 YAML values change only after a DWH
  verification step confirms the live UI.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Screen 5 reads the open table and returns to the report (Priority: P1)

A validation author opens Screen 5 with `view_mode: "הצג טבלה"`. The page
already shows the table. The summary is read from that visible table.
`חזרה לדוח` returns to the report even when the summary read fails.
Screens 6 and 7 can then open from their titles.

**Why this priority**: Screen 5 failed while trying to reopen `הצג כטבלה`
on an already-open grid. Screens 6 and 7 then failed because navigation
controls were hidden behind `חזרה לדוח`.

**Independent Test**: Screen 5 `show_as_table_summary` is read without a
second context-menu open. After Screen 5, `open_screen_by_title` for
Screen 6 finds `התייצבות יקל"ר`.

**Acceptance Scenarios**:

1. **Given** Screen 5 already shows `חזרה לדוח`, **When**
   `show_as_table_summary` is read, **Then** the open export grid is read
   and the context menu is not reopened.
2. **Given** the open export grid has a `רשות` column, **When** the page
   decides whether Show as a table is open, **Then** visible `חזרה לדוח`
   is enough.
3. **Given** `view_mode == "הצג טבלה"`, **When** the summary is read,
   **Then** the values come from the visible table or pivot.
4. **Given** Screen 5 summary read raises, **When** the read returns,
   **Then** `חזרה לדוח` has already been attempted in a `finally` block.
5. **Given** `חזרה לדוח` is visible, **When** `open_screen_by_title` runs,
   **Then** that control is clicked before screen navigation is searched.

---

### User Story 2 - Screen 1 survey count is the painted 18 (Priority: P2)

After Screen 1 filters, the survey card paints `18` next to
`רשויות הזינו את הסקר`. The reader returns that painted digit. The
golden file stays `18`.

**Why this priority**: The Haifa view is already on screen. The compare
fails because the SVG `aria-label` still carries `53`.

**Independent Test**: `read_screen_1_metrics()["survey_status"]["filled"]`
equals the painted card digit `18`.

**Acceptance Scenarios**:

1. **Given** the survey card paints `18` beside `רשויות הזינו את הסקר`,
   **When** Screen 1 metrics are read, **Then** `survey_status.filled` is
   `18`.
2. **Given** the same SVG `aria-label` contains `53`, **When** painted
   `text` / `tspan` is present, **Then** the painted digit wins.
3. **Given** painted text has no digit, **When** `aria-label` has a digit,
   **Then** that label is the fallback.

---

### User Story 3 - Golden mismatches are verified against DWH before YAML edits (Priority: P3)

Screen 2 live `protection_data` differs from `data/reshuyot/db_sanity.yaml`.
Screen 7 `alerts.table_data` for `מטה יהודה` is expected to differ once
navigation is unblocked. Reader code stays unchanged for these compares.
The golden file is updated only after DWH agrees with the live UI.

**Why this priority**: These failures are data compares, not missing
locators. Editing YAML from the screenshot alone would hide a warehouse
or reader error.

**Independent Test**: A DWH check for Screen 2 `mamad_mamak` and Screen 7
`מטה יהודה` / `מתחילת_המלחמה` is recorded before any YAML value change.

**Acceptance Scenarios**:

1. **Given** Screen 2 shows `317,607` / `51.4%` for `ממד / ממ"ק`, **When**
   DWH is queried for the same date and filters, **Then** the YAML update
   uses the warehouse value only when it matches the live UI.
2. **Given** Screen 7 is reachable again, **When** `מטה יהודה`
   `מתחילת_המלחמה` is read, **Then** DWH is checked before `5434` is
   changed.
3. **Given** DWH still matches the current golden values, **When** the
   live UI differs, **Then** the YAML file stays and the mismatch is
   reported as a product or reader issue.

### Edge Cases

- Screen 5 `table_data` already reads the visible `רשות` grid. The summary
  path must not reopen Show as a table on that same grid.
- `_export_grid_open` currently skips any grid with a `רשות` column. Screen
  5's export grid has that column, so the open-view check must not depend
  on that skip.
- `_read_wide_menu_rows` calls `_open_show_as_table` before its `try`.
  A menu miss never reaches `finally`, so `חזרה לדוח` stays on screen.
- Screen 3 authority tables also have `רשות`. Detecting export view by
  `חזרה לדוח` must not treat a normal Screen 3 grid as Show as a table.
- Screen 4 survey read already prefers painted card text. Screen 1 must
  not change Screen 4's passing path.
- Screen 2 compare stops at the first mismatch. Other `protection_data`
  buckets on the same screenshot also differ and belong in the DWH check.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When `חזרה לדוח` is already visible, Screen 5 summary MUST
  read the open export grid and MUST NOT reopen the context menu.
- **FR-002**: Open Show-as-a-table view MUST be detected from visible
  `חזרה לדוח`, including when the grid has a `רשות` column.
- **FR-003**: When `view_mode == "הצג טבלה"`, the summary MUST be read
  from the visible table or pivot.
- **FR-004**: Screen 5 MUST attempt to return to the report in a `finally`
  block, including when the summary read raises.
- **FR-005**: `open_screen_by_title` MUST click visible `חזרה לדוח` before
  searching for screen navigation controls.
- **FR-006**: Screen 1 `survey_status.filled` MUST be the painted digit
  next to `רשויות הזינו את הסקר`. SVG `text` / `tspan` MUST be read before
  `aria-label`.
- **FR-007**: `aria-label` MUST remain a fallback when painted text has no
  digit.
- **FR-008**: `data/reshuyot/db_sanity.yaml` MUST stay unchanged during
  the Screen 1 and Screen 5 reader fixes.
- **FR-009**: Screen 2 `protection_data` and Screen 7 `alerts.table_data`
  MUST be verified against DWH before any golden value is updated.
- **FR-010**: `core/` MUST NOT be edited.
- **FR-011**: Screens 3 and 4 MUST remain passing after the reader fixes.

### Key Entities

- **Screen 5 table view**: `view_mode` `הצג טבלה`, visible grid with
  `רשות`, compact `חזרה לדוח`.
- **Screen 1 survey card**: caption `רשויות הזינו את הסקר`, painted digit,
  SVG `aria-label` starting with `GOALS_COUNT_MUNI`.
- **Screen 2 protection bucket**: `mamad_mamak` count and population
  percentage under date `10/03/2026`, district `מחוז דרום`, sub-district
  `נפת לכיש`.
- **Screen 7 alerts row**: `רשות` `מטה יהודה`, measure `מתחילת_המלחמה`.
- **Golden record**: `data/reshuyot/db_sanity.yaml`.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) stays report-agnostic and is not
  edited.
- **AC-002**: Domain page objects continue to inherit or compose
  `ReportShell`.
- **AC-003**: Hebrew labels `חזרה לדוח`, `הצג טבלה`, `הצג כטבלה`, and
  `רשויות הזינו את הסקר` stay on `pages/authorities_status/page.py`.
- **AC-004**: Tests keep driving the browser through page objects.
- **AC-005**: Authorities sanity remains UI versus
  `data/reshuyot/db_sanity.yaml`. DWH is the verification source before a
  golden value changes. Business SQL does not move into `core/` or the
  page object.
- **AC-006**: Failure screenshots and traces stay attached to the run.

## Success Criteria *(mandatory)*

- **SC-001**: Screen 5 reads `show_as_table_summary` from the already-open
  table and leaves table view.
- **SC-002**: Screens 6 and 7 open from their titles after Screen 5.
- **SC-003**: Screen 1 `survey_status.filled` is `18` while the card paints
  `18`.
- **SC-004**: Screens 3 and 4 still pass.
- **SC-005**: `core/` has no diff.
- **SC-006**: Golden values for Screen 2 and Screen 7 change only after
  DWH verification.
- **SC-007**: After approved implementation, the full authorities sanity
  suite is the live gate, with Screen 2 / Screen 7 data compares either
  matching YAML or waiting on the DWH decision.

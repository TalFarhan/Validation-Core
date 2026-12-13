# Feature Specification: Screen 3 Back to Report After Show as a Table

**Feature Branch**: `main` (spec directory `066-screen3-table-back`; git checkout stays put)

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "`test_screen3_sanity.py::test_authorities_screen3_matches_golden` fails while reading `show_as_table_summary`. `_read_show_as_table_summary` calls `_summary_from_open_export`, which calls `_back_to_report(\"show_as_table_summary\")` and raises `AssertionError: show_as_table_summary: 'חזרה לדוח' was not visible after Show as a table`. The failure screenshot shows Screen 3 in normal report view, not a Show as a table split view with `'חזרה לדוח'`."

## Clarifications

### Session 2026-12-10

- Q: Which feature directory and git checkout? → A: New directory
  `specs/066-screen3-table-back`. `.specify/feature.json` is
  repointed here. Checkout stays `main`. Spec 065 is the portal shell
  sanity slice and is not edited.
- Q: What is in scope to change? → A: The Screen 3 Show-as-a-table
  open check and the shared Back-to-report exit on
  `pages/authorities_status/page.py`. The Screen 3 test, the golden
  YAML, and `core/` stay as they are.
- Q: What must a failed open say? → A: That the Show as a table view
  did not open. That sentence is not the exit sentence. `_back_to_report`
  runs only after the view is confirmed open.
- Q: Where can `'חזרה לדוח'` live? → A: In the report iframe, in a
  nested frame, or on the host page. The open check and the exit
  search use the same set of frames. `Back to report` counts. A long
  paragraph that merely contains the words does not.
- Q: What stays compared on Screen 3? → A: Date, filters, `table_data`,
  and `show_as_table_summary` keep today's golden compare. The summary
  value is still whatever the totals row shows (`ציון_סופי: 100` in
  the file today). That number is not hardcoded.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Summary is read only from an open table view (Priority: P1)

A validation author runs the Screen 3 golden check. Show as a table
opens, `'חזרה לדוח'` (or `Back to report`) is visible, the summary row
is read, and the page returns to the report before the compare.

**Why this priority**: The check fails today on the exit sentence
while the screenshot is still the normal report. The summary is never
compared.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** Screen 3 is open and the visual menu can show Show as a table,
   **When** the summary is read,
   **Then** the table view is confirmed open before any summary cells
   are taken and before Back to report is clicked.
2. **Given** the table view is open,
   **When** the summary mapping is built,
   **Then** `show_as_table_summary` matches the golden totals row.
3. **Given** the summary was read,
   **When** the reader returns,
   **Then** `'חזרה לדוח'` is gone and Screen 3 is back in report view.

---

### User Story 2 - A missed open is not reported as a missed exit (Priority: P1)

A validation author inspects a failure where the menu never opened the
table, or the menu closed before the click, or the report was already
in normal view. The error says the Show as a table view did not open.
It does not say `'חזרה לדוח'` was missing after that view.

**Why this priority**: The current sentence is raised both when the
button was never painted and when the click that should leave the
view cannot find it. The screenshot cannot tell those apart.

**Independent Test**: The same Screen 3 command. On a red run, the
assertion text and `screenshot.png` agree about which state the page
was in.

**Acceptance Scenarios**:

1. **Given** Show as a table did not open, or it closed before the
   summary read,
   **When** the reader stops,
   **Then** the error names a failed open and `_back_to_report` was
   not called for that attempt.
2. **Given** the table view was confirmed open and Back to report
   cannot be clicked,
   **When** the reader stops,
   **Then** the error names a failed exit, including whether an
   export grid is still visible.
3. **Given** Back to report is clicked and stays on screen,
   **When** the reader stops,
   **Then** the error says the control stayed visible.

---

### User Story 3 - Other Screen 3 sections and later table exits stay (Priority: P2)

A validation author still sees date, filters, and `table_data`
compared as they are today. Screen 5, which leaves Show as a table
through the same exit helper, still returns to the report after its
export.

**Why this priority**: `_back_to_report` is also how Screen 5 and
`extract_visual_as_table` leave the export. A frame search that is
too wide, or an Escape that closes a view that just opened, would
turn a different screen red.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** Screen 3's non-summary sections are visible,
   **When** the golden compare runs,
   **Then** date, filters, and `table_data` still use the current
   readers and assertion rules.
2. **Given** Screen 5's block declares Show as a table,
   **When** that summary is read,
   **Then** the page still leaves the export through Back to report.

---

### Edge Cases

- The visual menu closes before Show as a table is clicked. The next
  probe may run. A closed menu is not an open table view.
- `'חזרה לדוח'` is painted in the report iframe, in a nested Power BI
  frame, or on the host page. A search that only looks at
  `_report_frame()` misses the other two.
- The label is `Back to report`, or Hebrew with a leading `<` and
  bidi marks. Those are the same control. A paragraph longer than the
  compact control is not.
- A context menu or overlay covers the control. One Escape is allowed
  only while the table view is not yet confirmed. Escape is not sent
  after the view is open.
- The report is already in normal view. The open error is used. The
  exit helper is not asked to click a control that was never shown.
- Show as a table opens and the totals grid has no summary row. The
  existing empty-summary error still fires, after the view is closed.
- The golden number `100` changes in the live report. The page does
  not hardcode it. The YAML is not edited to force a pass.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Before `_summary_from_open_export` reads cells or calls
  `_back_to_report`, the page MUST confirm that Show as a table
  opened. Confirmation is a compact visible `'חזרה לדוח'` or
  `Back to report`, or a visible export grid that is not the Screen 3
  authority table already on the report.
- **FR-002**: That confirmation MUST search the report iframe, nested
  frames, and the host page. The same roots are used when clicking
  Back to report and when waiting until that control is gone.
- **FR-003**: If the view did not open, or it was dismissed before the
  read, the error MUST say the Show as a table view did not open.
  `_back_to_report` MUST NOT run for that attempt.
- **FR-004**: `_back_to_report` MUST keep a short, bounded search. If
  the control is absent, the error MUST say it was not visible to
  leave the view, and MUST include whether an export grid is still
  visible. If the control stays after the click, the existing
  stayed-visible error remains.
- **FR-005**: A confirmed open MUST still return one summary mapping
  from the export rows. `show_as_table_summary` keeps the golden
  compare. The golden file is not edited.
- **FR-006**: Date, filters, and `table_data` on Screen 3 keep their
  current readers. The Screen 3 test body stays.
- **FR-007**: Screen 5's Show-as-a-table exit still uses
  `_back_to_report` after its own open check. The click still happens
  when the control is visible. An Escape is not sent into an export
  that is already open.
- **FR-008**: New or edited comments in the page MUST be English.
  Assertion text may keep the Hebrew UI labels.

### Key Entities

- **Show as a table view**: The split view Power BI opens from the
  visual menu. Its leave control is `'חזרה לדוח'` or `Back to report`.
- **Summary mapping**: One totals dict from the export grids.
  `dashboard.screen_3_reference_yaklar.show_as_table_summary` is
  `ציון_סופי: 100` today.
- **Normal report view**: Screen 3 without that leave control and
  without the export grid. The authority table may still be visible.
- **Exit**: The pointer click on the compact Back to report control,
  then a wait until that control is no longer painted.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic. This
  slice does not edit it. Back to report stays on the authorities page,
  which already owns the helper.
- **AC-002**: `AuthoritiesStatusPage` already subclasses `ReportShell`.
  This slice does not re-implement login, catalog search, iframe wait,
  or last-refresh. It does not replace `_report_frame()`.
- **AC-003**: Report-ready state stays on the authorities page.
- **AC-004**: `read_screen_3_metrics` keeps its keys. The Screen 3 test
  still calls it. No locator is added in the test body.
- **AC-005**: Layer 2 (`core/components/`) is not edited. `core/` does
  not load `data/reshuyot/`.
- **AC-006**: The only code edit is `pages/authorities_status/page.py`.
  No report SQL is added. No new wait of `sleep`, `wait_for_timeout`,
  or `networkidle`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v` passes, including `dashboard.screen_3_reference_yaklar.show_as_table_summary`.
- **SC-002**: A run that never opens Show as a table fails with the open sentence, not with `'חזרה לדוח' was not visible after Show as a table`.
- **SC-003**: `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v` still passes. Screen 5 still leaves the export.
- **SC-004**: `data/reshuyot/db_sanity.yaml` and the Screen 3 test are unchanged. `core/` is not modified.
- **SC-005**: Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

## Assumptions

- The failure screenshot is the normal Screen 3 report, so the leave
  control is not on screen at the assertion. The two current raise
  sites share one sentence, so the traceback line may be either
  `_summary_from_open_export` or `_back_to_report`.
- The menu probes already Escape between missed clicks. This slice
  does not add a new gesture list. It refuses to treat a missed open
  as a successful one.
- Screen 5's `view_mode` is Show as a table. That path calls
  `_back_to_report` and is the regression check for the shared exit.
- `ציון_סופי: 100` stays in the YAML. The page reads it from the grid.
- Inline comments added or rewritten in the page are English only.

# Feature Specification: Screen 7 Institutions Total and Screen 3 Table Exit

**Feature Branch**: `main` (spec directory `068-screen7-total-screen3-exit`; git checkout stays put)

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Fix Screen 7 `סך_הכל` (`0` vs `12`) and Screen 3 `'חזרה לדוח'` after `export_grid=True`. The institutions total must be the count on the `סה\"כ` column of the `מוסדות חינוך` card, not a `0` from `מקוון`, `קפסולות`, `סגורים`, or `סיום לימודים`. After Show as a table, a missing `'חזרה לדוח'` on the normal Screen 3 report (`ציון סופי` `100` and the map) must not be reported as a failed exit while `export_grid=True`."

## Clarifications

### Session 2026-12-10

- Q: Which feature directory and git checkout? → A: New directory
  `specs/068-screen7-total-screen3-exit`. `.specify/feature.json` is
  repointed here. Checkout stays `main`. Spec 067 is the donut percent
  miss (`ui='100'`) and is already implemented. Spec 066 is the earlier
  Show-as-a-table open check. Neither spec is edited.
- Q: What is in scope to change? → A: `pages/authorities_status/page.py`
  only. Screen 7: the `educational_institutions` `סך_הכל` read. Screen 3:
  `_back_to_report` after `_summary_from_open_export`, including the
  flag that today prints `export_grid=True`. The tests, the golden
  YAML, `yaml_screen.py`, and `core/` stay.
- Q: What does `סך_הכל` return? → A: The measure in the same column as
  the painted `סה"כ` caption on the institutions card (`12` on the
  current screen). It is not a neighboring status count, and it is not
  the donut center percent.
- Q: What does a missing `'חזרה לדוח'` mean? → A: If no compact leave
  control is visible in any frame and no non-authority export grid is
  open, the page is already in report view. That is a clean return.
  If a non-authority export grid is still open, the exit still fails
  and says so. The Screen 3 authority table is not that export grid.
- Q: What stays compared? → A: Screen 7 keeps the date, the policy
  filter, `summary`, `אחוז_פתיחה`, `פירוט`, the compliance table, the
  daily trend, and the bottom tabs. Screen 3 keeps the date, the
  filters, `table_data`, and `show_as_table_summary`. Golden `12` and
  `100` are not hardcoded and are not rewritten.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The institutions total is the `סה"כ` column (Priority: P1)

A validation author runs the Screen 7 golden check. The donut center
shows `100.0%`. The legend row shows `12` above `סה"כ`, `12` above
`נפתחו פיזית באופן מלא`, and `0` above `מקוון`, `קפסולות`, `סגורים`,
and `סיום לימודים`. `educational_institutions.סך_הכל` equals the `12`
in the `סה"כ` column.

**Why this priority**: The check fails today on this leaf
(`ui='0' golden=12`) in `result/runs/20261210_130755`. The percent
miss from spec 067 is already gone. The remaining miss is a status
zero.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** Screen 7 is open on the golden date and the policy filter,
   **When** `educational_institutions` is read,
   **Then** `סך_הכל` is the count in the `סה"כ` column (`12` in the
   golden file today).
2. **Given** `מקוון`, `קפסולות`, `סגורים`, and `סיום לימודים` are `0`,
   **When** `סך_הכל` is read,
   **Then** none of those zeros is the total while the `סה"כ` column
   shows a non-zero count.
3. **Given** the donut center shows `100.0%`,
   **When** `סך_הכל` is read,
   **Then** that percent is not the total. `אחוז_פתיחה` still carries
   the percent.

---

### User Story 2 - A real zero total and a grouped total stay on that column (Priority: P2)

The same reader later sees `0` in the `סה"כ` column, or a total written
with a thousands comma or a grouping space. The total is still that
column's measure.

**Why this priority**: The live screen is `12`. A later zero total must
not be discarded, and a grouped total must not be cut to its first
digits. Those shapes are rules of the same read, not a second live run.

**Independent Test**: The Screen 7 command covers the live `12`. The
column rule covers the other shapes.

**Acceptance Scenarios**:

1. **Given** the measure in the `סה"כ` column is `0`,
   **When** `סך_הכל` is read,
   **Then** the result is `0`. A neighboring status is not substituted.
2. **Given** the measure in the `סה"כ` column is `1,234` or `1 234`,
   **When** `סך_הכל` is read,
   **Then** the result is that whole measure. The reader does not
   return `1`.
3. **Given** the `סה"כ` column has no measure,
   **When** `סך_הכל` is read,
   **Then** the result stays empty. A status `0` and the center percent
   do not fill the gap.

---

### User Story 3 - Screen 3 already back on the report is not a missed exit (Priority: P1)

A validation author runs the Screen 3 golden check. Show as a table is
reported open (`export_grid=True` on the current error). By the time
the reader looks for `'חזרה לדוח'`, the screenshot is the normal report:
`ציון סופי` `100` and the map, with no leave control. The summary read
finishes and the test continues. A table view that is still open still
leaves through `'חזרה לדוח'`.

**Why this priority**: The same run fails Screen 3 before it reaches
the golden compare. The error says the leave control was missing while
an export grid was open. The screenshot is the normal report.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** the summary rows were read and the page is already the
   normal Screen 3 report,
   **When** the reader leaves Show as a table,
   **Then** a missing `'חזרה לדוח'` does not raise, and
   `show_as_table_summary` is still returned for the golden compare.
2. **Given** a non-authority export grid is still open and the leave
   control is in the report iframe, a nested frame, or the host page,
   **When** the reader leaves,
   **Then** a bounded search finds the control and clicks it.
3. **Given** a non-authority export grid is still open and no compact
   leave control appears in any frame,
   **When** the reader leaves,
   **Then** the error says the control was not visible while that
   export grid was open. It does not treat the authority table as that
   grid.

---

### Edge Cases

- The YAML key `סך_הכל` is spaced as `סך הכל`. That string is not
  painted. The painted totals token is `סה"כ`.
- The card title `מוסדות חינוך` sits beside `100.0%`. It identifies the
  card. It is not the lookup key for the count.
- The summary table under the donut also has a `סה"כ` column whose
  value is `12`. The total for this leaf is the legend column on the
  card, not a grid header.
- A line-index pairing of the legend can assign `סה"כ` the first `0`
  in the status row. That pairing is not the total.
- `export_grid=True` in the current Screen 3 error is
  `_visible_export_grid()`, which matches the authority table that is
  on screen in normal report view. That flag is not
  `_export_grid_open()`.
- Screen 5 uses the same leave helper after its own table view. A
  still-open Screen 5 export must still require the leave control.
- Golden `12`, `100.0`, and `ציון_סופי: 100` stay in the YAML.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `educational_institutions.סך_הכל` MUST be the measure
  painted in the same column as `סה"כ` on the institutions card.
- **FR-002**: A `0` belonging to `מקוון`, `קפסולות`, `סגורים`, or
  `סיום לימודים` MUST NOT be returned as `סך_הכל` when the `סה"כ`
  column has a different count.
- **FR-003**: A donut center percent MUST NOT be returned as `סך_הכל`.
  The card title `מוסדות חינוך` MUST NOT be the lookup key.
- **FR-004**: A `סה"כ` measure of `0` MUST be returned as `0`. A
  measure written with commas or grouping spaces MUST be returned as
  the whole measure. A missing measure MUST stay empty.
- **FR-005**: `אחוז_פתיחה` MUST still be the percent. `פירוט` MUST
  still be the five status counts. The rest of Screen 7 MUST stay on
  its current readers.
- **FR-006**: `_back_to_report` MUST search the report iframe, nested
  frames, and the host page, with a bounded wait, before it decides
  the leave control is absent.
- **FR-007**: When that search finds no compact `'חזרה לדוח'` or
  `Back to report` and no non-authority export grid is open, the helper
  MUST return without raising. The Screen 3 summary already read MUST
  still be returned.
- **FR-008**: When a non-authority export grid is still open and the
  leave control never appears, the helper MUST raise. The authority
  table MUST NOT be reported as that export grid.
- **FR-009**: A visible compact leave control MUST still be clicked,
  and the helper MUST still fail if that control stays on screen.
- **FR-010**: The golden file MUST stay unchanged. `12`, `100.0`, and
  `ציון_סופי: 100` are not hardcoded in the page.
- **FR-011**: New or edited comments in the page MUST be English.

### Key Entities

- **Donut block**: `educational_institutions` under
  `dashboard.screen_7_educational_institutions`. `type` is `donut`.
- **Total**: `סך_הכל`, golden integer `12`. Painted caption `סה"כ`
  on the institutions card.
- **Opening percent**: `אחוז_פתיחה`, golden float `100.0`.
- **Breakdown**: `פירוט` with `נפתחו_פיזית_באופן_מלא`, `מקוון`,
  `קפסולות`, `סגורים`, `סיום_לימודים`.
- **Screen 3 summary**: `show_as_table_summary` under
  `dashboard.screen_3_reference_yaklar`. Golden `ציון_סופי: 100`.
- **Leave control**: compact `חזרה לדוח` or `Back to report`.
- **Export grid**: a visible data grid that is not the Screen 3
  authority table.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic. This
  slice does not edit it.
- **AC-002**: `AuthoritiesStatusPage` already subclasses `ReportShell`.
  This slice does not re-implement login, catalog search, iframe wait,
  or last-refresh.
- **AC-003**: Report-ready state stays on the authorities page.
- **AC-004**: `read_screen_7_metrics` and `read_screen_3_metrics` keep
  their current return shapes. The test bodies stay.
- **AC-005**: Layer 2 (`core/components/`) is not edited. The
  institutions caption and the leave control stay on the authorities
  page. `core/` does not load `data/reshuyot/`.
- **AC-006**: The only code edit is `pages/authorities_status/page.py`.
  No report SQL is added.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v` passes, including `educational_institutions.סך_הכל` equal to `12`.
- **SC-002**: `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v` passes, including `show_as_table_summary` read and a clean exit.
- **SC-003**: `pytest tests/sanity/authorities_status_dashboard/ -m sanity -v` passes for Screens 1, 2, 4, 5, and 6 as well.
- **SC-004**: `data/reshuyot/db_sanity.yaml` is unchanged. `yaml_screen.py` is unchanged. `core/` is not modified.
- **SC-005**: Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

## Assumptions

- The date and the policy filter are already applied before the Screen 7
  read. This slice fixes the totals column, not navigation or the filter
  click.
- The failure recorded in `result/runs/20261210_130755` is the current
  evidence. Screen 7 asserts `ui='0' golden=12`. The screenshot shows
  `12` above `סה"כ` and `0` on the four status captions. Screen 3
  asserts `'חזרה לדוח' was not visible to leave Show as a table
  (export_grid=True)`. The screenshot shows the normal report, with
  `ציון סופי` `100` and the map.
- Spec 067 already stopped the totals leaf from reading `100` out of
  `100.0%`. This slice does not reopen that percent rule except to
  keep the percent off the totals column.
- Inline comments added or rewritten in the page are English only.

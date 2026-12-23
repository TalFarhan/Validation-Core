# Feature Specification: Public Inquiries Feedback Date Range

**Feature Branch**: `test/rescue-dashborad` (spec directory `077-public-inquiries-feedback-date-range`; planning does not switch the checkout)

**Created**: 2026-12-19

**Status**: Draft

**Input**: User description: "Fix `test_hasbara_screen4_feedback_rows_match_golden` in `tests/sanity/public_inquiries_dashboard/test_data_validation.py`, where the feedback table returns `ui=[]` because the date-range control remains on `כלל התאריכים` instead of applying `screen_4_feedback_investigation.dashboard_info.date_range` (`01/10/2026 - 31/10/2026`) from YAML."

## Clarifications

### Session 2026-12-19

- Q: Which feature directory and git checkout? → A: New directory
  `specs/077-public-inquiries-feedback-date-range`. `.specify/feature.json` is
  repointed here. Checkout stays `test/rescue-dashborad`. Spec 076 is the
  grid-wait and platform-visual slice and already has a plan. It is not
  rewritten.
- Q: Which run is the evidence? → A: `result/runs/20261219_203121`. Screen 4
  filters passed. Screen 4 feedback rows failed with `ui=[]`. The failure
  screenshot shows the date inputs at `19/12/2026`–`19/12/2026` and a
  header-only feedback grid. Run `result/runs/20261217_214937` failed the
  same test; that screenshot still shows `כלל התאריכים`.
- Q: Does the Screen 4 rows test apply the YAML range today? → A: Yes.
  `_apply_screen` calls `open_screen("screen_4")` and then
  `apply_date_range` with `dashboard_info.date_range`. The rows test does
  not assert `read_date_range()` afterwards. `apply_date_range` returns
  after fill without checking that the inputs still show the YAML range.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - YAML date range is the active Screen 4 range (Priority: P1)

A validation author opens Screen 4 and applies
`01/10/2026 - 31/10/2026` from the golden file. The period control leaves
`כלל התאריכים` and the current-day default. The start and end inputs show
the YAML dates before any feedback row is read.

**Why this priority**: The failing screenshot is a header-only grid under
the default period. Golden rows are October 2026. Reading the grid while
the default period is still active produces `ui=[]`.

**Independent Test**: After `_apply_screen` for Screen 4,
`read_date_range()` equals `dashboard_info.date_range`. A range that stays
on `כלל התאריכים`, `יום נוכחי`, or the current calendar day fails before
the grid compare.

**Acceptance Scenarios**:

1. **Given** Screen 4 opens with `כלל התאריכים` or with current-day inputs,
   **When** the golden date range is applied, **Then** the start input is
   `01/10/2026` and the end input is `31/10/2026`.
2. **Given** the date inputs are replaced while the range is typed,
   **When** the apply step finishes, **Then** the live inputs still show
   the YAML range.
3. **Given** the inputs do not show the YAML range after apply, **When**
   the rows test continues, **Then** it fails with the YAML path, the
   shown range, and the expected range. It does not compare `ui=[]` as
   the first diagnosis.

---

### User Story 2 - Feedback rows are read after data cells paint (Priority: P1)

After the YAML range is active, the Screen 4 feedback visual paints data
cells. The reader waits for those cells. A header row alone is not treated
as a finished October table.

**Why this priority**: `_wait_until_ready` for Screen 4 stops at the
survey-sent header, because the default view can be header-only. The rows
read currently keeps that header-only body and returns `[]`.

**Independent Test**: `read_feedback_rows` waits until the survey-sent
`visual-tableEx` has a non-empty data cell, or it raises with the step,
the selector, and the cause. The golden compare then sees the October
rows.

**Acceptance Scenarios**:

1. **Given** the YAML range is active and the feedback visual is still
   painting, **When** feedback rows are read, **Then** the reader waits
   for a data cell on that visual.
2. **Given** the wait budget ends with headers and no data cell, **When**
   the golden block has rows, **Then** the failure names the Screen 4
   feedback read, the survey-sent table host, and the header-only cause.
3. **Given** data cells are present, **When** rows are mapped, **Then**
   the existing `request_id` / `phone_number` compare stays the oracle.

---

### User Story 3 - Shared helpers and other screens keep their contracts (Priority: P2)

The date-range apply and the feedback-row wait stay on the public
inquiries page. `core/` date, slicer, and grid helpers keep their current
callers. Screen 1–3 sanity checks and the Screen 4 filter check keep
passing.

**Why this priority**: The constitution allows reuse of a generic helper
when one exists. It rejects a report label or a changed default inside
`core/` for one dashboard.

**Independent Test**: The diff does not modify `core/`. The public
inquiries sanity suite still passes, including Screen 4 filters.

**Acceptance Scenarios**:

1. **Given** this slice is implemented, **When** `core/` is inspected,
   **Then** it has no `כלל התאריכים`, `תאריך התחלה`, or `שליחת הסקר`
   label added by this slice.
2. **Given** `apply_date_range` still accepts the YAML range string,
   **When** Screen 1–4 filter tests run, **Then** they still compare
   `read_date_range()` to the golden range.

### Edge Cases

- `כלל התאריכים` and `יום נוכחי` are period labels. Neither label is a
  successful YAML range.
- Current-day inputs such as `19/12/2026 - 19/12/2026` are an unapplied
  default. They are filled with the YAML dates.
- A second click on the already selected Screen 4 tab can restore the
  default period. Apply runs after `open_screen` and restores the YAML
  range.
- Power BI can replace a date input after Enter. The next fill or value
  check uses a newly resolved input.
- One period-toggle click unlocks the inputs. A second click is not used
  to recover a missed fill.
- Screen 4 ready-state for navigation stays the survey-sent header.
  Data-cell waiting belongs to the feedback row read after the range is
  applied.
- `data/hasbara/db_sanity.yaml` stays the oracle. The October range and
  the feedback golden rows stay in that file.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Screen 4 feedback rows are read only after
  `dashboard_info.date_range` is the active range.
- **FR-002**: Apply opens the period control when the inputs are locked,
  types the YAML start and end, and re-resolves replaced inputs.
- **FR-003**: Apply verifies the live start and end values. A mismatch
  raises with the shown range and the YAML range.
- **FR-004**: After a verified range, the feedback reader waits for a
  non-empty data cell on the survey-sent table host.
- **FR-005**: A header-only feedback visual after that wait fails with
  the step, the selector, and the cause when golden rows exist.
- **FR-006**: `data/hasbara/db_sanity.yaml` is not edited. New Python
  comments are English.
- **FR-007**: `core/` behavior and signatures stay as they are. Report
  date labels stay on `pages/public_inquiries/page.py`.

### Key Entities

- **YAML date range**: `dashboard_info.date_range` on
  `screen_4_feedback_investigation`. Current value
  `01/10/2026 - 31/10/2026`.
- **Period control**: Filter-bar action labeled `כלל התאריכים` or
  `יום נוכחי`, plus the start and end date inputs.
- **Feedback grid**: Screen 4 `visual-tableEx` whose header includes
  `שליחת הסקר`. Data cells are the readiness signal after the range
  is applied.
- **Feedback row**: Golden fields keyed by `request_id`, or by
  `phone_number` when that id is blank or repeated.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Date-range apply and the feedback data-cell wait live on
  `pages/public_inquiries/page.py`. Layer 0 is unchanged.
- **AC-002**: `core/` does not gain `כלל התאריכים`, `יום נוכחי`,
  `תאריך התחלה`, `תאריך סיום`, or `שליחת הסקר`.
- **AC-003**: `apply_date_range(date_range: str)`, `read_date_range()`,
  and `read_feedback_rows()` keep their names and return shapes.
- **AC-004**: The page stays in `pages/public_inquiries/`. No SQL client
  is added. Root `conftest.py` does not import `PublicInquiriesPage`.
- **AC-005**: Golden values stay in `data/hasbara/db_sanity.yaml`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After Screen 4 apply, `read_date_range()` equals
  `01/10/2026 - 31/10/2026`.
- **SC-002**: `test_hasbara_screen4_feedback_rows_match_golden` compares
  October feedback rows. `ui=[]` is not the result while that golden
  block has rows.
- **SC-003**: `pytest tests/sanity/public_inquiries_dashboard/ -m sanity`
  passes. A portal load failure is reported as environment.
- **SC-004**: `core/` has no diff from this slice. Existing public
  inquiries unit tests still pass.
- **SC-005**: The golden range and the golden feedback rows remain in
  `data/hasbara/db_sanity.yaml`.

## Assumptions

- The operator uses the same portal session the public inquiries sanity
  tests already use.
- The dashboard fixture reuses an open report tab. A later test can land
  on Screen 4 with the default period restored.
- `core/` has no generic date-range picker. Other reports keep their own
  date helpers.
- Screen 4 default view can show column headers and zero data cells.
- Other public inquiries screens already apply the same YAML range
  through `_apply_screen`. This slice keeps that call path.

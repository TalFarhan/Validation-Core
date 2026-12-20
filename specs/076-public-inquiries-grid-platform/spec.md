# Feature Specification: Public Inquiries Grid Wait and Platform Visual

**Feature Branch**: `test/rescue-dashborad` (spec directory `076-public-inquiries-grid-platform`; planning does not switch the checkout)

**Created**: 2026-12-17

**Status**: Draft

**Input**: User description: "Fix the failures observed in `pytest tests/sanity/public_inquiries_dashboard/ -m sanity` in a targeted manner. Reuse an existing generic helper for grid polling or chart/table extraction when one already exists. Fix the grid wait `AttributeError` (`_poll_grid_data` on screens 2 and 4) by moving the wait off a `Locator`. Resolve the screen 3 platform breakdown mismatch, where rating labels were returned instead of platform values. Re-run the public inquiries sanity tests and check callers that share the underlying helpers."

## Clarifications

### Session 2026-12-17

- Q: Which feature directory and git checkout? → A: New directory
  `specs/076-public-inquiries-grid-platform`. `.specify/feature.json` is
  repointed here. Checkout stays `test/rescue-dashborad`. Spec 075 is the
  load-budget and interaction-guard slice and already has a plan. It is
  not rewritten.
- Q: Which run is the evidence? → A: `pytest tests/sanity/public_inquiries_dashboard/ -m sanity`
  on 2026-12-17, run `result/runs/20261217_193751`. Seven tests passed.
  Screen 2 investigation rows, screen 3 distributions, and screen 4
  feedback rows failed.
- Q: What did screen 3 actually read? → A: `platforms_breakdown` came back
  as `במידה רבה` 92 / 55%, `במידה בינונית` 14 / 8%, `במידה מועטה` 62 / 37%.
  Those are the golden `message_reception` rows. The golden platform rows
  are `מוקד טלפוני`, `Whatsapp`, `Messenger`, and `SMS`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Screen 2 and Screen 4 grids are waited on a live node (Priority: P1)

A validation author reads the Screen 2 investigation grid and the Screen 4
feedback grid. The reader waits until a data cell is painted, or until the
short paint budget ends. The wait runs on the current locator. A grid that
Power BI replaces is resolved again on the next check. The call does not
raise `AttributeError`.

**Why this priority**: Both failing grid tests die in `_poll_grid_data`
before any row is compared. `Locator.wait_for_function` is not a Playwright
API on this build.

**Independent Test**: A locator double that implements `evaluate` and has
no `wait_for_function` completes the wait. A header-only body still ends
as header-only. Screen 2 and Screen 4 both go through this one method.

**Acceptance Scenarios**:

1. **Given** the Screen 2 or Screen 4 grid host, **When** the reader waits
   for painted cells, **Then** the wait calls `evaluate` on that locator
   and does not call `wait_for_function` on it.
2. **Given** the grid node is replaced while the wait is running, **When**
   the next check runs, **Then** it uses the locator again so the new node
   is the one inspected.
3. **Given** the paint budget ends with headers and no data cell, **When**
   the wait returns, **Then** it returns without raising, and the empty
   table path stays available.

---

### User Story 2 - Screen 3 platform rows come from the platform visual (Priority: P1)

The reader selects the visual whose own title is the platform breakdown.
A parent card that also contains `האם המידע שהתקבל סייע` is not that
visual. The rows compared to the golden file use platform labels such as
`מוקד טלפוני`. Rating labels from the message chart are not stored in
`platform`.

**Why this priority**: The distribution test reaches the assertion and
fails because the message-reception series was stored under
`platforms_breakdown`. The counts and percents match that neighbor exactly.

**Independent Test**: A pure host decision rejects a body that contains
another chart title and accepts a host whose own title is
`פילוח פלטפורמות`. The golden file is unchanged.

**Acceptance Scenarios**:

1. **Given** a host whose displayed title is `פילוח פלטפורמות` and whose
   body has no other chart title, **When** the platform chart is read,
   **Then** that host is the container passed to the table reader.
2. **Given** a parent whose text contains both `פילוח פלטפורמות` and
   `האם המידע שהתקבל סייע`, **When** the platform chart is selected,
   **Then** that parent is skipped.
3. **Given** the platform visual is read, **When** rows are compared,
   **Then** the label field is the platform value from that visual.

---

### User Story 3 - Shared helpers keep their current callers (Priority: P2)

The grid wait and the host choice stay on the public inquiries page.
`VisualTable.read_rows`, `collect_virtualized_rows`, and `Chart.read` keep
their signatures and their current behavior. Fleet, Hosen, and the other
report pages keep calling them as they do today.

**Why this priority**: The constitution allows a generic helper to be
reused. It rejects a report label or a changed default inside `core/`
for a single dashboard's bug.

**Independent Test**: The diff does not modify `core/`. Existing unit
tests for the visual reader and the virtual grid still pass.

**Acceptance Scenarios**:

1. **Given** this slice is implemented, **When** `core/` is inspected,
   **Then** it has no public-inquiries title, rating label, or platform
   label added by this slice.
2. **Given** `read_rows` and `collect_virtualized_rows` are unchanged,
   **When** their unit tests run, **Then** those tests pass.

### Edge Cases

- A header-only grid stays header-only. The wait does not invent rows.
- A confirmed grid with data cells is what Screen 2 and Screen 4 compare.
- The short alias `פלטפורמות` matches the platform chart title. It does
  not make a host eligible when that host also shows another chart title.
- A chart title that sits above its plot, with an empty title node on the
  plot host, can still be selected when the plot is the chart under that
  title and the plot body has no other chart title.
- A host whose text cannot be read is skipped. The parent is not used as
  a fallback.
- `data/hasbara/db_sanity.yaml` stays the oracle. Rating labels in the
  message and service blocks stay there.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Screen 2 and Screen 4 grid waits use the live locator.
  Each check calls `evaluate` on that locator. `wait_for_function` is not
  called on a `Locator`.
- **FR-002**: A locator that is replaced is resolved again on the next
  check. The wait does not hold an element handle across paints.
- **FR-003**: When the paint budget ends without a data cell, the wait
  returns. It does not raise `AttributeError`. Header-only remains the
  empty-table path already used by `_read_grid`.
- **FR-004**: The platform breakdown container is a host whose displayed
  title belongs to that chart, or the chart directly under that title.
  A host whose body contains another chart title is skipped.
- **FR-005**: Platform rows keep the label, count, and percentage taken
  from the selected platform visual. The message-reception series is not
  written into `platforms_breakdown`.
- **FR-006**: `data/hasbara/db_sanity.yaml` is not edited. New Python
  comments are English.
- **FR-007**: `core/` behavior and signatures stay as they are. The page
  may call the existing `displayed_title_text` helper.

### Key Entities

- **Grid paint wait**: A bounded check that a grid host has a non-empty
  data cell, pivot cell, or table cell. It returns when the cell is
  present or when the paint budget ends.
- **Chart host**: The visual container chosen for one chart key. Its
  displayed title and its body decide whether it is that chart.
- **Platform breakdown row**: `platform`, `count`, and `percentage` from
  the platform visual. Golden examples include `מוקד טלפוני`.
- **Neighbor chart**: Another Screen 3 chart, including
  `האם המידע שהתקבל סייע`, whose rows are `במידה רבה`, `במידה בינונית`,
  and `במידה מועטה`.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: The grid wait and the chart-host decision live on
  `pages/public_inquiries/page.py`. Layer 0 is unchanged.
- **AC-002**: `core/` does not gain a report title, a rating label, or a
  platform label. `displayed_title_text` is called as it exists.
- **AC-003**: `VisualTable.read_rows(container, *, name="visual", bounds=None)`
  and `collect_virtualized_rows` stay valid for current callers.
- **AC-004**: The page stays in `pages/public_inquiries/`. No SQL client
  is added. Root `conftest.py` does not import `PublicInquiriesPage`.
- **AC-005**: Golden values stay in `data/hasbara/db_sanity.yaml`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A unit test drives the grid wait with a locator that has
  `evaluate` and no `wait_for_function`. The wait completes. A timeout
  with no data cell returns.
- **SC-002**: A unit test rejects a host body that contains both the
  platform title and `האם המידע שהתקבל סייע`, and accepts a host whose
  displayed title is `פילוח פלטפורמות`.
- **SC-003**: `pytest tests/sanity/public_inquiries_dashboard/ -m sanity`
  passes, including Screen 2 rows, Screen 3 distributions, and Screen 4
  rows. A portal load failure is reported as environment.
- **SC-004**: Unit tests for `VisualTable` and `collect_virtualized_rows`
  still pass. `core/` has no diff from this slice.
- **SC-005**: The golden platform label `מוקד טלפוני` and the golden
  rating label `במידה רבה` both remain in `data/hasbara/db_sanity.yaml`.

## Assumptions

- The operator uses the same portal session the public inquiries sanity
  tests already use.
- Playwright on this workstation gives `wait_for_function` to `Page` and
  `Frame`. `Locator` and `FrameLocator` do not provide it. The report
  frame used by this page is a `FrameLocator` when `content_frame` is
  absent.
- `expect.poll` is not available in this Playwright build. The page
  already paces locator `evaluate` loops for that reason.
- Screen 3 still shows the message chart and the platform chart on one
  page. The golden file remains the oracle for both.
- Other reports keep their own grid and chart code. This slice does not
  move that code into `core/`.

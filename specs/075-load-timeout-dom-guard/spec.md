# Feature Specification: Load Budget and Interaction Guard

**Feature Branch**: `test/rescue-dashborad` (spec directory `075-load-timeout-dom-guard`; planning does not switch the checkout)

**Created**: 2026-12-17

**Status**: Draft

**Input**: User description: "Extend timeouts due to a slow home internet connection only for page, session, and report loading steps (such as navigating to the portal/catalog and waiting for the report to load and become ready), and do not add blind timeouts that mask DOM bugs. In parallel, fix DOM, UI, and test-logic failures: keep element selection inside the intended visual and below its title; detect and work around blocking overlays such as `rect.tooltip-overlay` and verify the click reaches that target and the exact menu item `הצג כטבלה` / `Show as a table`; handle a date input or grid replaced mid-action and confirm the grid exists before reading rows; do not return a silent empty value for a visible chart that failed; test the relevant cases and separate code/DOM failures from environment or network issues."

## Clarifications

### Session 2026-12-17

- Q: Which feature directory and git checkout? → A: New directory
  `specs/075-load-timeout-dom-guard`. `.specify/feature.json` is
  repointed here. Checkout stays `test/rescue-dashborad`. Spec 074
  is the chart show-as-table read guard and already has a plan and
  an implementation. It is not rewritten.
- Q: Which waits get more time? → A: Page navigation, session
  establishment, catalog open, and report-ready waits. Click, menu,
  grid, date-commit, and slicer waits stay on the action budget.
- Q: What is a silent empty chart? → A: A visible chart whose open
  or read failed and still comes back as `''` or `title: ""`. A
  chart title that is not on screen may still be the absent-section
  result. A confirmed grid with no data rows may still be an empty
  row list.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Slow portal loads finish, clicks still fail fast (Priority: P1)

A validation author on a slow home connection opens the portal,
the catalog, and a report. Those steps wait long enough for the
page and the report to become ready. A click, a menu item, a date
commit, or a grid read that misses still fails on the short action
budget. The extra time is not applied to a wrong node.

**Why this priority**: Catalog and report navigation already stop
around 30 seconds, and one catalog search wait is capped at 20
seconds, while the address itself answers. Raising every Playwright
timeout would also hide a blocked click.

**Independent Test**: The navigation timeout and the report-ready
wait use the load budget. `VisualTable` and the date-field Enter
keep the action budget. A unit check shows the two budgets are
different numbers.

**Acceptance Scenarios**:

1. **Given** the portal or catalog is opening, **When** navigation
   or the catalog search box is not ready yet, **Then** the wait
   uses the load budget, not the action budget.
2. **Given** the report URL is open, **When** the report-ready
   locator is not visible yet, **Then** that ready wait uses the
   load budget.
3. **Given** a right-click, a menu item, a date Enter, or a grid
   read is attempted, **When** the target does not become ready,
   **Then** the wait stays on the action budget.

---

### User Story 2 - The click stays on this visual (Priority: P1)

The reader chooses an `svg`, `canvas`, host, or visual body whose
box is inside the intended visual and below that visual's title.
It does not scan the document for plots and it does not click the
next chart. A blocking overlay such as `rect.tooltip-overlay` is
detected. The workaround still lands on that same visual. The
context menu must show the exact item `הצג כטבלה` or
`Show as a table` before that item is clicked. A data mark under
the pointer is not clicked.

**Why this priority**: A right-click on a chart line filters the
visual to the wrong dates. A `tooltip-overlay` on the same `svg`
blocks an unforced click. A document-wide plot search can select
the neighbor.

**Independent Test**: A pure hit decision rejects a point outside
the host and rejects a chart mark. An in-bounds overlay is the
only cover that may be clicked, and only when the menu item is the
exact show-as-table label. Hosen Screen 2 and Screen 3 read the
chart under the title that was asked for.

**Acceptance Scenarios**:

1. **Given** a plot inside the chart host and below its title,
   **When** the reader chooses a target, **Then** that plot or the
   host is the target, and a plot from the next chart is not.
2. **Given** `rect.tooltip-overlay` covers a point inside the
   verified target, **When** the reader right-clicks, **Then** it
   works around that overlay and the menu contains the exact
   show-as-table item.
3. **Given** the node under the pointer is a chart mark, or a node
   outside the target, **When** the reader would click, **Then** it
   does not click that node.

---

### User Story 3 - A replaced control is read from the live node (Priority: P1)

Typing a date and pressing Enter, clicking, or reading rows can
replace the node mid-action. The reader resolves the date field or
the grid again, confirms the live node, and only then continues.
Rows are read only after a `grid`, `table`, or `treegrid` is in the
DOM and accessible. A second detach is a named failure.

**Why this priority**: Screen 3 fills `תאריך התחלה` and then Enter
waits on a field Power BI has already replaced. A grid that
detaches during row collection cannot be treated as an empty chart.

**Independent Test**: After a detach, the date commit checks a
newly resolved textbox. Row collection starts only when a live
grid is visible. A second detach names `read_grid` and the cause.

**Acceptance Scenarios**:

1. **Given** the date textbox is replaced after the value is typed,
   **When** Enter is committed, **Then** the reader uses the new
   textbox and checks the value on that new textbox.
2. **Given** the show-as-table view has opened, **When** rows are
   collected, **Then** a `grid`, `table`, or `treegrid` is attached
   and visible first.
3. **Given** that grid is replaced again during the read, **When**
   one re-resolve still fails, **Then** the failure names
   `read_grid`, the selector, and the detach cause.

---

### User Story 4 - A failed visible chart keeps its cause (Priority: P1)

A visible chart that fails to open or to be read is logged and
raised. The log and the error name the step, the selector, and the
cause. The result is not `''` and not `title: ""`. A load or
network timeout is a load failure, not that chart step.

**Why this priority**: An empty title compares cleanly to the
golden caption and drops the click or navigation error, so a DOM
bug and a slow link look the same.

**Independent Test**: The failure text for a chart step contains
the step, the selector, and the cause. A navigation timeout is a
load failure and does not use those chart step names.

**Acceptance Scenarios**:

1. **Given** a chart title is on screen and the open or the read
   fails, **When** the error surfaces, **Then** it names the step,
   the selector, and the cause, and a log line carries the same
   facts.
2. **Given** that same failure, **When** metrics are returned,
   **Then** they do not include `title: ""` or `''` for that chart.
3. **Given** portal, catalog, session, or report-ready navigation
   times out, **When** the error surfaces, **Then** it is a load
   failure. It is not reported as `right_click_target`,
   `context_menu`, `show_as_table_click`, or `read_grid`.

---

### Edge Cases

- The chart title is not on screen. The absent-section result may
  still be an empty chart. A visible title that fails is not
  treated as absent.
- A confirmed grid with no data rows may return an empty row list.
  That path is not a failed click and is not `title: ""`.
- Both Hebrew and English menu labels are accepted, exact match.
  A menu that shows neither is `context_menu`.
- An overlay whose box is outside the verified target is not
  clicked.
- A short visibility probe that only decides "already open" stays
  short. It is not a load wait.
- The fleet load-time assertion stays the existing SLA. A slow
  home link can still fail that measurement. It does not lengthen
  click waits.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Page navigation, session establishment (including the
  SSO popup load), catalog open, and report-ready waits use one
  load budget. The action budget is unchanged.
- **FR-002**: Right-click, menu, show-as-table click, grid read,
  date Enter, and slicer interaction keep the action budget. This
  slice does not add `sleep`, `wait_for_timeout`, or `networkidle`
  to hide a miss.
- **FR-003**: The click target is an `svg`, `canvas`, host, or
  visual body whose box lies inside the intended visual and below
  its title. Plot candidates come from that host. The reader does
  not scan the document for plots.
- **FR-004**: Before and during the right-click, the reader
  classifies the node under the pointer. An in-bounds overlay such
  as `rect.tooltip-overlay` may be worked around. A chart mark, or
  a node outside the target, is not clicked.
- **FR-005**: The show-as-table item is clicked only when the
  visible menu contains the exact label `הצג כטבלה` or
  `Show as a table`, and that item is enabled. Any other menu is
  `context_menu`.
- **FR-006**: A date textbox or a grid that is replaced mid-action
  is resolved again. The value check and the row read use the live
  node. Rows are collected only after a `grid`, `table`, or
  `treegrid` is attached and visible. A second failure raises.
- **FR-007**: A visible chart whose open or read fails is logged
  and raised with the step, the selector, and the cause. It is not
  returned as `''` or `title: ""`.
- **FR-008**: A timeout of navigation, catalog, session, or
  report-ready is a load failure. A failed target, overlay, menu,
  date commit, or grid is a DOM failure. Verification names which
  of the two occurred.
- **FR-009**: `data/hosen/db_sanity.yaml` is not edited. New Python
  comments are English. The fleet load SLA number is not raised.

### Key Entities

- **Load budget**: Time allowed for navigation, session
  establishment, catalog open, and report ready.
- **Action budget**: Time allowed for a click, menu, date commit,
  or grid read. It stays the current default timeout.
- **Click target**: `svg`, `canvas`, host, or visual body inside
  the intended visual and below its title.
- **Overlay hit**: A cover such as `rect.tooltip-overlay` whose box
  lies inside the verified target.
- **Show-as-table command**: The exact menu item `הצג כטבלה` or
  `Show as a table`.
- **Live control**: The date textbox or the `grid` / `table` /
  `treegrid` resolved after a replace.
- **Read failure**: Step, selector, and cause for a DOM miss.
- **Load failure**: Navigation, catalog, session, or report-ready
  timeout.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: The load budget is configuration consumed by the
  session context and by Layer 0 `ReportShell`. Domain pages do
  not copy portal navigation.
- **AC-002**: Overlay classification and the menu check live in
  Layer 2 `core/components/visual_table.py`. `core/` does not gain
  a report title or a date label.
- **AC-003**: Which Hosen chart is under which title, and the
  geographic date textbox, stay on `pages/hosen_status/page.py`.
- **AC-004**: `read_rows(container, *, name="visual", bounds=None)`
  stays valid for current callers. Fleet `read_chart_segments`
  keeps its call shape.
- **AC-005**: The page stays in `pages/hosen_status/`. No SQL client
  is added. Root `conftest.py` does not import `HosenPage`. The
  session fixture may set the navigation timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A unit test shows the load budget is greater than the
  action budget, and a chart click path does not read the load
  budget.
- **SC-002**: A unit test rejects a box or a hit outside the host,
  rejects a chart-mark hit, and accepts an in-bounds overlay only
  as an overlay workaround. The failure text names the step and
  the target.
- **SC-003**: On a live session, Hosen Screen 2 and Screen 3 either
  match their golden files or fail with a chart step or a load
  failure. A visible chart miss is not `title: ""`. A catalog or
  report-ready timeout is a load failure.
- **SC-004**: `pytest tests/ui/fleet_dashboard/` passes. The fleet
  load SLA value is unchanged.
- **SC-005**: `הצג כטבלה` and `Show as a table` remain the menu
  labels. Neither string is added to a Hosen golden file.

## Assumptions

- The operator uses the same portal session the Hosen sanity tests
  already use. A slow link is the reason the load budget grows.
- Power BI still paints `rect.tooltip-overlay` over chart `svg`
  nodes and still uses the two exact show-as-table labels.
- Spec 074's bounds check, step names, and "do not swallow a
  visible final-score read" stay. This slice corrects the overlay
  click that can still select a chart mark, the replaced date
  field, and the load-versus-action budget split.
- Other domain pages that set their own page timeout stay as they
  are. This slice does not raise those page timeouts.
- UI-versus-YAML remains the Hosen contract. No warehouse query is
  added.

# Feature Specification: Chart Show-as-a-Table Read Guard

**Feature Branch**: `test/rescue-dashborad` (spec directory `074-chart-table-read-guard`; planning does not switch the checkout)

**Created**: 2026-12-17

**Status**: Draft

**Input**: User description: "When reading a chart via `VisualTable.read_rows` (especially on visuals like `final_resilience_score`): verify the right-click target is visible and inside the intended visual; confirm the context menu and `הצג כטבלה` / `Show as a table` before clicking; confirm that click and that the grid rendered before reading rows; log the failed step, target, and error instead of returning `''`."

## Clarifications

### Session 2026-12-17

- Q: Which feature directory and git checkout? → A: New directory
  `specs/074-chart-table-read-guard`. `.specify/feature.json` is
  repointed here. Checkout stays `test/rescue-dashborad`. Spec 073
  is the Marsal district dropdown and already has a plan. It is not
  edited.
- Q: Where does the empty string come from? → A: `VisualTable.read_rows`
  already re-raises. `HosenPage._read_chart` catches `AssertionError`,
  tries the host, then skips the node. `_read_final_score_chart` then
  returns `title: ""`. Screen 3 reports that empty title against the
  golden caption, with no right-click step in the message.
- Q: Which visual is the named case? → A: Hosen Screen 3
  `graphs.final_resilience_score`. The title hint `ציון חוסן סופי`
  stays on `pages/hosen_status/page.py`. It is not copied into
  `core/`.
- Q: What may change in golden files? → A: Nothing.
  `data/hosen/db_sanity.yaml` stays. A failed open is an error from
  the read, not a rewritten golden value.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The right-click lands on this visual (Priority: P1)

A validation author reads a chart through `VisualTable.read_rows`.
The click target is the `svg` or `canvas` under that visual's title,
or the visual body itself. The target is visible, and its box lies
inside the intended visual. An adjacent chart is not clicked.

**Why this priority**: `final_resilience_score` chooses a plot from
every `svg` and `canvas` in the document within 280px below the
title. The right-click uses `force=True`, so a neighbor or an
overlap receives the click. The context menu then has no
show-as-table item, and the chart comes back empty.

**Independent Test**: The pure bounds check rejects a box that sits
below the host. The Hosen Screen 3 golden test reads
`final_resilience_score` from the plot inside that chart's host.

**Acceptance Scenarios**:

1. **Given** a visible `svg` or `canvas` whose box lies inside the
   intended visual, **When** `read_rows` runs, **Then** the
   right-click is on that target.
2. **Given** a plot whose box is outside the intended visual,
   **When** `read_rows` is about to click, **Then** it does not
   click, and the failure names the step, the target, and the
   bounds.
3. **Given** the Hosen final-score title is on screen, **When** the
   plot is chosen, **Then** the candidate is an `svg` or `canvas`
   inside that chart host, or the host itself. A plot from the next
   chart is not a candidate.

---

### User Story 2 - Show as a table is confirmed before rows are read (Priority: P1)

The reader right-clicks, sees the context menu, and sees
`הצג כטבלה` or `Show as a table` visible and actionable. It clicks
that item, confirms the click, and waits until a grid is in the DOM
before collecting rows.

**Why this priority**: A click that does not open the table still
falls through to an empty chart. The menu labels are already the
Power BI pair in `VisualTable`. This story checks them instead of
adding a third label.

**Independent Test**: A failed menu or a missing grid raises before
`_collect_rows`. Screen 3 still compares golden rows when the grid
opens.

**Acceptance Scenarios**:

1. **Given** the right-click opened a menu, **When** the show-as-table
   item is visible and enabled, **Then** the reader clicks it.
2. **Given** the menu is missing, or the item is not visible, or the
   item is not enabled, **When** the reader would have clicked,
   **Then** it does not click and reports the `context_menu` step.
3. **Given** the item was clicked, **When** rows are collected,
   **Then** a grid, table, or treegrid is already in the DOM and the
   click outcome was observed (the item hid, or Back to report / the
   grid became visible).

---

### User Story 3 - A failed read keeps its cause (Priority: P1)

Right-click, menu, click, or grid failure is logged and raised. The
log and the error name the step, the target or selector inspected,
and the underlying error. `final_resilience_score` does not become
`title: ""` after that failure.

**Why this priority**: The current Screen 3 failure is
`graphs.final_resilience_score.title: ui=''` with the Playwright or
assertion cause discarded.

**Independent Test**: Unit check of the failure text. On a live miss,
Screen 3 fails with the step name rather than `ui=''`.

**Acceptance Scenarios**:

1. **Given** the right-click, the menu item, or the grid read fails,
   **When** the exception surfaces, **Then** the message contains the
   step (`right_click_target`, `context_menu`, `show_as_table_click`,
   or `read_grid`), the target or selector, and the cause, and a log
   line carries the same facts.
2. **Given** the final-score section is visible and the read fails,
   **When** Screen 3 metrics are read, **Then** the failure propagates.
   The reader does not return `{"title": "", "legend": "", "data": []}`.
3. **Given** the show-as-table grid is open and has no data rows,
   **When** collection finishes, **Then** the reader may return an
   empty row list. That path is not a failed click and is not reported
   as a swallowed exception.

---

### Edge Cases

- The target is hidden, has no bounding box, or has zero width or
  height. The reader fails at `right_click_target` and does not use
  `force=True`.
- The title is not on screen. The empty chart remains the "section
  absent" result. A visible section that fails to open is not treated
  as absent.
- Both Hebrew and English menu labels are accepted, exact match, as
  today. A menu that shows neither is `context_menu`, not an empty
  table.
- Several grids are already on the page. The existing host / header
  choice stays. Row collection still waits until the chosen grid has
  a data cell, including after Scroll down.
- One virtualized row detaches during scroll. That row may be skipped.
  A failure of the grid read itself is `read_grid`.
- Callers other than the Hosen chart path that already catch
  `AssertionError` and return `[]` are unchanged. `read_rows` itself
  still raises.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Before the right-click, `read_rows` checks that the
  target is visible and that its bounding box lies inside the intended
  visual. The intended visual is an optional bounds locator. When the
  caller omits it, the target is its own bounds.
- **FR-002**: The right-click is a normal click (`button="right"`),
  not `force=True`. A target that fails FR-001 is not clicked.
- **FR-003**: After the right-click, the reader waits until a context
  menu or the show-as-table item is visible. It clicks `הצג כטבלה` or
  `Show as a table` only when that item is visible and enabled.
- **FR-004**: After that click, the reader confirms the click outcome
  and confirms a `grid`, `table`, or `treegrid` is in the DOM before
  collecting rows.
- **FR-005**: Failure of the target check, the right-click, the menu,
  the menu click, or the grid read is logged and raised. The log and
  the error include the step name, the target or selector inspected,
  and the underlying error. `read_rows` does not turn that failure
  into `[]` or `""`.
- **FR-006**: Hosen's chart read for `final_resilience_score` uses a
  plot inside the chart host, or the host body. It does not catch the
  read error and replace the chart with an empty title. The Hebrew
  title stays on the page.
- **FR-007**: `data/hosen/db_sanity.yaml` is not edited. `core/portal`
  is not edited. New Python comments are English.
- **FR-008**: `read_rows(container, *, name="visual")` still accepts
  the current callers. The bounds locator is an optional keyword.

### Key Entities

- **Click target**: The locator `read_rows` right-clicks. For a chart,
  an `svg` or `canvas` under the title, or the visual body.
- **Intended visual**: The chart host whose box must contain the
  target. Hosen passes the host. Other callers use the container
  itself.
- **Show-as-table command**: The visible, enabled menu item named
  `הצג כטבלה` or `Show as a table`.
- **Data grid**: A `grid`, `table`, or `treegrid` present before row
  collection.
- **Read failure**: Step name, target or selector, and cause. Steps
  are `right_click_target`, `context_menu`, `show_as_table_click`,
  and `read_grid`.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: The checks live in Layer 2 `core/components/visual_table.py`.
  `core/` does not gain `final_resilience_score`, `ציון חוסן סופי`,
  or any other report title.
- **AC-002**: Plot selection for the Hosen chart stays on
  `pages/hosen_status/page.py`. The page composes `VisualTable` and
  passes the host as the bounds. It does not copy a second menu
  clicker.
- **AC-003**: `ReportShell`, login, catalog search, iframe wait, and
  last-refresh stay on Layer 0.
- **AC-004**: Fleet `read_chart_segments` keeps calling
  `read_rows(chart_section(...), name=chart_key)`. Its signature stays.
- **AC-005**: The page stays in `pages/hosen_status/`. No SQL client
  is added. Root `conftest.py` does not import `HosenPage`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A target box outside the intended visual fails in a unit
  test without a browser, and the failure text names the step and the
  target.
- **SC-002**: `pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v`
  reads `final_resilience_score` from the in-bounds plot. A failed
  open raises with the step, the selector, and the cause, not
  `graphs.final_resilience_score.title: ui=''`.
- **SC-003**: `pytest tests/ui/fleet_dashboard/` passes. Fleet still
  calls `read_rows` with the chart section and no bounds argument.
- **SC-004**: `הצג כטבלה` and `Show as a table` remain the menu labels.
  Neither string is added to a Hosen golden file.

## Assumptions

- The operator opens Hosen with the session the Screen 3 sanity test
  already uses.
- Power BI still paints the show-as-table command under those two
  exact labels, and Back to report under the labels `VisualTable`
  already uses.
- An empty row list after a confirmed grid means the visual has no
  data rows. It is not proof the click missed.
- Other domain pages that catch `AssertionError` around `read_rows`
  stay on that behavior in this slice. The shared reader still raises.
- UI-versus-YAML remains the Screen 3 contract. No warehouse query is
  added.

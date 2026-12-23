# Feature Specification: Marsal Dependent Filter Settle

**Feature Branch**: `test/marsel` (spec directory `078-marsal-filter-settle`; planning does not switch the checkout)

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Dates and district (`מחוז דן`) are selected, then the dependent slicer (`נפה`) refreshes. `wait_for_dashboard_idle` only waits for spinner/header disappearance, not `נפה` settling. `_filter_dropdown_name("נפה")` runs once too early, returns `""`, and `_slicer_for` immediately fails on the anchor even though the post-failure screenshot shows `נפה` populated. After selecting a district, hover stays on the visual and the Power BI toolbar covers the district row. Edit only `pages/marsal/page.py`. After filter selection, wait for the next filter's label and dropdown. Retry in `_filter_dropdown_name` and `_slicer_for`. After `Slicer.select`, close the dropdown and move the mouse off the visual. Keep dynamic `aria-label` as the `Slicer` anchor. Do not modify `data/marsel/db_sanity.yaml`. Run `pytest tests/sanity/marsal_dashboard/ -m sanity -v` and repeat."

## Clarifications

### Session 2026-12-22

- Q: Which feature directory and git checkout? → A: New directory
  `specs/078-marsal-filter-settle`. `.specify/feature.json` is
  repointed here. Checkout stays `test/marsel`. Spec 077 is the
  public inquiries date-range slice and already has a plan. Spec 073
  is the Marsal caption-to-dropdown lookup and already has a plan.
  Neither is rewritten.
- Q: Which run is the evidence? → A: `result/runs/20261222_092553`.
  The golden test failed in `apply_dashboard_filters` with
  `dashboard.right_sidebar.filters[sub_district]: העוגן לא נמצא ולכן הבלוק לא נבדק`.
  The failure screenshot shows dates `28/02/2026`–`07/03/2026`,
  district `מחוז דן`, and `נפה` already showing `הכל`. The Power BI
  visual toolbar covers the district row.
- Q: What may change in `data/marsel/db_sanity.yaml`? → A: Nothing.
  Filter labels and `selected_value` leaves stay. `sub_district`
  stays `label: נפה` and `selected_value: הכל`.
- Q: Which files may change? → A: Only `pages/marsal/page.py`.
  `core/`, the sanity test, and the golden file stay.
- Q: How is the next filter identified? → A: From the YAML `label`
  already passed into the filter loop. The page does not hardcode
  `נפה`, `מחוז`, or a field `aria-label`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The next sidebar filter is ready after a cascade (Priority: P1)

A validation author applies the golden date range and district
`מחוז דן`. The dependent slicer refreshes. Before the page operates
the next filter, that filter's caption and dropdown are visible and
actionable. The run does not raise the missing-anchor error while
the post-refresh screenshot would already show the control.

**Why this priority**: The reported failure stops at
`dashboard.right_sidebar.filters[sub_district]` after district is
applied. The screenshot taken after that failure already shows
`נפה` with `הכל`.

**Independent Test**: `pytest tests/sanity/marsal_dashboard/ -m sanity -v`
gets past `sub_district`. A second run of the same command also
gets past that filter.

**Acceptance Scenarios**:

1. **Given** dates and district `מחוז דן` are applied and the
   dependent slicer is still refreshing,
   **When** the filter loop reaches the next YAML label,
   **Then** the page waits until that label's caption and dropdown
   are visible and actionable, then calls `_slicer_for`.
2. **Given** the next dropdown becomes visible within the page
   timeout,
   **When** `_slicer_for` runs,
   **Then** it receives that dropdown's live `aria-label` and does
   not raise the missing-anchor error.
3. **Given** the next caption or dropdown never becomes actionable
   before the page timeout,
   **When** the wait ends,
   **Then** the page raises
   `dashboard.right_sidebar.filters[<id>]: העוגן לא נמצא ולכן הבלוק לא נבדק`
   and keeps the last lookup error for debugging.

---

### User Story 2 - Dropdown lookup retries until the page deadline (Priority: P1)

A validation author hits a cascade where the caption is on screen
and the dropdown is briefly missing or not yet paired. The lookup
and the slicer bind retry until the page timeout. A single empty
check does not fail the filter.

**Why this priority**: `_filter_dropdown_name` currently returns
`""` on the first miss, and `_slicer_for` raises immediately.

**Independent Test**: The same sanity suite. A transient empty
lookup during refresh does not fail the test. A lookup that stays
empty through the timeout still raises the existing anchor.

**Acceptance Scenarios**:

1. **Given** `_filter_dropdown_name` first returns `""` while the
   slicer is refreshing,
   **When** the dropdown becomes pairable before the page timeout,
   **Then** the lookup returns the live `aria-label`.
2. **Given** `_slicer_for` cannot bind on the first attempt,
   **When** the control becomes available before the page timeout,
   **Then** it returns a `Slicer` whose `role_name` is the live
   `aria-label`.
3. **Given** every attempt until the deadline fails,
   **When** `_slicer_for` raises,
   **Then** the message is the existing anchor for that filter id,
   and the last error is retained as the cause.

---

### User Story 3 - The visual toolbar leaves the filter row (Priority: P1)

After a dropdown value is selected, the list closes and the pointer
moves off the visual. The Power BI toolbar is no longer covering
the district row when the next filter is resolved or later read.

**Why this priority**: The failure screenshot shows hover remaining
on the district visual, with the toolbar covering that row.

**Independent Test**: After `Slicer.select` in
`apply_dashboard_filters`, the dropdown is closed and the pointer
is on a neutral point off the visual. The next filter lookup is
not blocked by the toolbar.

**Acceptance Scenarios**:

1. **Given** `Slicer.select` has just chosen a sidebar value,
   **When** apply continues,
   **Then** the page presses Escape, moves the mouse to a neutral
   point off the visual, and waits for dashboard idle.
2. **Given** the shown value already contains `selected_value`,
   **When** apply skips `Slicer.select`,
   **Then** it does not need a new selection click. A later select
   still dismisses the toolbar.

---

### User Story 4 - The filter contract stays the same (Priority: P2)

The golden file, the test body, and Layer 2 stay as they are.
Each filter is still found from its YAML `label`. `Slicer` still
receives the dropdown's live `aria-label`. No field name is
written into Python.

**Why this priority**: Spec 073 already established the caption
lookup. This slice adds settle and retry around that lookup.

**Independent Test**: The diff is limited to `pages/marsal/page.py`.
`data/marsel/db_sanity.yaml` is unchanged. The page source does
not gain `MahoznamePQR` or a hardcoded `נפה` / `מחוז` lookup.

**Acceptance Scenarios**:

1. **Given** this slice is implemented,
   **When** `pages/marsal/page.py` is inspected,
   **Then** `_slicer_for` still passes the live dropdown
   `aria-label` to `Slicer`, and the Hebrew YAML label is not the
   fallback `role_name`.
2. **Given** `core/` is inspected,
   **Then** it has no Marsal filter label added by this slice.

### Edge Cases

- `wait_for_dashboard_idle` still waits for spinner hide and the
  report ready locator. That wait is not treated as proof that the
  next filter dropdown has settled.
- During cascade, the dependent dropdown can be hidden. Walking
  from the caption can then reach an ancestor with several visible
  dropdowns and return no name. Retry continues until the
  one-dropdown pairing returns.
- `sub_district` `selected_value` is `הכל`. The failure is lookup,
  before any value compare or select.
- A filter whose shown text already contains `selected_value` still
  needs a successful `_slicer_for` bind.
- `_read_filter_values` also calls `_slicer_for`. The retry applies
  there as well, so a later read is not a single empty check.
- `SlicerDate` stays on the date-range writer. The filter lookup
  still skips that `aria-label`.
- A portal or report-ready timeout is a load failure, reported as
  environment.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: After a sidebar filter is applied, and before the next
  filter is bound, the page waits until that next filter's YAML
  label and dropdown are visible and actionable.
- **FR-002**: `_filter_dropdown_name` retries within the page
  timeout instead of returning `""` on the first miss. The last
  error is kept for debugging.
- **FR-003**: `_slicer_for` retries the live-name bind within the
  page timeout. An empty name after that deadline raises the
  existing filter anchor and keeps the last error as the cause.
- **FR-004**: After `Slicer.select`, the page closes the dropdown,
  moves the mouse to a neutral point off the visual, and waits for
  dashboard idle.
- **FR-005**: `Slicer` still receives the dropdown's live
  `aria-label`. The page does not hardcode field names or slicer
  captions.
- **FR-006**: Only `pages/marsal/page.py` is edited.
  `data/marsel/db_sanity.yaml` is not edited. New Python comments
  are English.
- **FR-007**: `core/` behavior and signatures stay as they are.
  `Slicer.select` remains the click path.

### Key Entities

- **Sidebar filter**: One entry under `dashboard.right_sidebar.filters`.
  Fields used here: `id`, `label`, `selected_value`.
- **Caption**: The visible `span.textRun` whose text is `label`.
- **Filter dropdown**: The combobox in that caption's slicer. Its
  accessible name is its live `aria-label`.
- **Cascade settle**: The period after a parent filter changes,
  during which the dependent dropdown may be missing, unpaired, or
  covered.
- **Anchor**: The existing missing-block assertion. The path for a
  filter is `dashboard.right_sidebar.filters[<id>]`.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Settle, retry, and pointer dismissal live on
  `pages/marsal/page.py`. Layer 0 and Layer 2 are unchanged.
- **AC-002**: `core/` does not gain `מחוז`, `נפה`, `MahoznamePQR`,
  or another Marsal filter label.
- **AC-003**: `apply_dashboard_filters(block)`, `wait_for_dashboard_idle()`,
  and `read_dashboard(block)` keep their names and return shapes.
- **AC-004**: The page stays in `pages/marsal/`. No SQL client is
  added. Root `conftest.py` does not import `MarsalPage`.
- **AC-005**: Golden values stay in `data/marsel/db_sanity.yaml`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/marsal_dashboard/ -m sanity -v`
  gets past `dashboard.right_sidebar.filters[sub_district]` and
  finishes the golden comparison.
- **SC-002**: A second run of the same command also passes, so the
  cascade wait is not a one-off timing accident.
- **SC-003**: A filter whose caption and dropdown never become
  actionable still fails with the existing anchor for that filter
  id.
- **SC-004**: The diff is only `pages/marsal/page.py`. The golden
  file and `core/` stay unchanged. Fleet smoke is not required.
- **SC-005**: After district select, the failure mode of a toolbar
  covering the district row is removed by closing the dropdown and
  moving the pointer off the visual.

## Assumptions

- The operator uses the same portal session the Marsal sanity tests
  already use.
- Spec 073's caption-to-dropdown lookup remains the way the live
  `aria-label` is discovered.
- The dependent slicer after district is the next YAML filter,
  currently `נפה`. Later filters can cascade the same way, so the
  wait is generic.
- `DEFAULT_TIMEOUT` is the page deadline for the retry loops.
- UI-versus-YAML remains the contract. No warehouse query is added.

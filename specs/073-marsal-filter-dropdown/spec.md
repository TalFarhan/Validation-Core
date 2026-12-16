# Feature Specification: Marsal Filter Dropdown

**Feature Branch**: `test/rescue-dashborad` (spec directory `073-marsal-filter-dropdown`; planning does not switch the checkout)

**Created**: 2026-12-16

**Status**: Draft

**Input**: User description: "`tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden` fails in `pages/marsal/page.py` `apply_dashboard_filters` with `AssertionError: dashboard.right_sidebar.filters[district]: העוגן לא נמצא ולכן הבלוק לא נבדק`. The Hebrew caption (`span.textRun` whose text is `מחוז`) is separate from the dropdown. The dropdown is `div.slicer-dropdown-menu` with `role="combobox"`, `data-testid="slicer-dropdown"`, and `aria-label="MahoznamePQR"`."

## Clarifications

### Session 2026-12-16

- Q: Which feature directory and git checkout? → A: New directory
  `specs/073-marsal-filter-dropdown`. `.specify/feature.json` is
  repointed here. Checkout stays `test/rescue-dashborad`. Spec 072
  is the rescue YAML suite and already has a plan. Spec 062 is the
  Marsal suite and already has a plan. Spec 071 is the Marsal brand
  logo and already has a plan. None of those are edited.
- Q: What may change in `data/marsel/db_sanity.yaml`? → A: Nothing.
  `filters[district].label` stays `מחוז`. `selected_value` stays
  `מחוז דן`. The other sidebar filters keep their labels and values.
- Q: Where does `MahoznamePQR` live? → A: It is the live `aria-label`
  of the district dropdown. The page reads that attribute from the
  dropdown that belongs to the caption. The string is not written
  into Python, into `core/`, or into the YAML.
- Q: Which filters use the new lookup? → A: Every
  `right_sidebar.filters` entry `apply_dashboard_filters` already
  walks. District is the one the current run reports. The same
  caption-to-dropdown lookup serves the rest.
- Q: What stays the operator? → A: `Slicer.select` in
  `core/components/slicer.py`. This slice supplies the dropdown's
  accessible name. It does not copy click-and-retry logic onto the
  page and it does not edit Layer 2.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - District filter is the dropdown beside its caption (Priority: P1)

A validation author runs the Marsal golden check. The sidebar filter
whose YAML label is `מחוז` is applied. The page finds the visible
`span.textRun` for that label, then the single dropdown in that
slicer's container, and operates the combobox whose `aria-label` is
the field name on that dropdown.

**Why this priority**: The run stops at
`dashboard.right_sidebar.filters[district]` before any later block is
compared. The Hebrew caption is not the combobox's accessible name.

**Independent Test**: `pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden -m sanity -v`

**Acceptance Scenarios**:

1. **Given** a visible `span.textRun` whose text is the YAML label
   `מחוז`, and a `div.slicer-dropdown-menu` combobox in the same
   single-dropdown slicer container,
   **When** `apply_dashboard_filters` runs,
   **Then** the combobox it operates is that dropdown, and the
   accessible name it passes to `Slicer` is the dropdown's
   `aria-label` (`MahoznamePQR` on the current report).
2. **Given** that combobox is visible,
   **When** its displayed text does not already contain `מחוז דן`,
   **Then** `Slicer.select` sets that value and the page waits until
   the dashboard is idle.
3. **Given** the caption and a dropdown do not share a container that
   holds exactly one filter dropdown,
   **When** district is applied,
   **Then** the page raises
   `dashboard.right_sidebar.filters[district]: העוגן לא נמצא ולכן הבלוק לא נבדק`.

---

### User Story 2 - The other sidebar filters use the same lookup (Priority: P1)

A validation author continues past district. Sub-district, authority,
desks, request status, and need status are the same kind of dropdown.
Each one is found from its own YAML `label` and its own dropdown
`aria-label`.

**Why this priority**: District is only the first filter in the YAML
list. A lookup that special-cases one field name fails on the next
caption.

**Independent Test**: The same golden test. After district is applied,
the run applies the remaining non-null `selected_value` entries with
the same method.

**Acceptance Scenarios**:

1. **Given** each remaining filter has a visible `span.textRun` equal
   to its YAML `label` and one dropdown in that slicer,
   **When** the filter loop reaches it,
   **Then** `Slicer` receives that dropdown's `aria-label`, and the
   YAML `selected_value` is selected.
2. **Given** a dropdown whose `aria-label` is `SlicerDate`,
   **When** a sidebar filter is resolved,
   **Then** that date control is not used as the filter dropdown.

---

### Edge Cases

- The caption text is `מחוז`. A longer visible string such as
  `מחוז דן` or `מחוזות` is a different node and is not the caption.
- Several `span.textRun` nodes show `מחוז`. The one accepted is the
  one whose ancestor contains exactly one filter dropdown. A chart or
  table cell with that word and no dropdown is skipped.
- The discovered `aria-label` is empty. The page raises the same
  anchor for that filter id. It does not call `Slicer` with the Hebrew
  label.
- Quote variants of the YAML label (`"` and Hebrew gershayim) match
  the caption through the existing fold. The current labels have no
  quotes.
- The date range (`בין התאריכים`, `SlicerDate`) stays on its current
  writer. This slice does not retarget it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `apply_dashboard_filters` resolves each non-null sidebar
  filter from the YAML `label` to the dropdown in that slicer, then
  passes the dropdown's `aria-label` to `Slicer`.
- **FR-002**: The caption node is a visible `span.textRun` whose text
  equals the YAML `label` after the existing quote fold.
- **FR-003**: The dropdown is the visible
  `div.slicer-dropdown-menu` with `role="combobox"` and
  `data-testid="slicer-dropdown"` inside the nearest ancestor of that
  caption that contains exactly one such filter dropdown.
- **FR-004**: `MahoznamePQR` is the district dropdown's live
  `aria-label`. The page reads it. The source files do not gain that
  literal.
- **FR-005**: A missing caption, a missing dropdown, or an ancestor
  that contains more than one filter dropdown raises the existing
  anchor `dashboard.right_sidebar.filters[<id>]: העוגן לא נמצא ולכן הבלוק לא נבדק`.
- **FR-006**: `data/marsel/db_sanity.yaml` is not edited. `core/` is
  not edited. `Slicer.select` remains the click path.
- **FR-007**: New Python comments are English.

### Key Entities

- **Sidebar filter**: One entry under `dashboard.right_sidebar.filters`.
  Fields used here: `id`, `label`, `selected_value`.
- **Caption**: The visible `span.textRun` whose text is `label`.
- **Filter dropdown**: The combobox in that caption's slicer. Its
  accessible name is its `aria-label` (district: `MahoznamePQR`).
- **Anchor**: The existing missing-block assertion. The path for a
  filter is `dashboard.right_sidebar.filters[<id>]`.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: `core/portal` and `core/components` are not edited.
  The Hebrew labels stay in `data/marsel/db_sanity.yaml`. The field
  name is read from the dropdown on `pages/marsal/page.py`.
- **AC-002**: `MarsalPage` inherits `ReportShell` and composes
  `Slicer`. Login, catalog search, iframe wait, and last-refresh stay
  on Layer 0. Dropdown clicks stay on `Slicer.select`.
- **AC-003**: The ready locator and `navigate` stay as they are.
- **AC-004**: The golden file stays Layer 3 data. `core/` does not
  load it. Root `conftest.py` does not import `MarsalPage`.
- **AC-005**: The page stays in `pages/marsal/`. No SQL client is added.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden -m sanity -v`
  gets past `dashboard.right_sidebar.filters[district]`. The district
  dropdown that was operated exposes `aria-label="MahoznamePQR"`.
- **SC-002**: The same run applies the other sidebar filters through
  the same lookup. A later data mismatch is reported with its own YAML
  path. Golden numbers are not rewritten to absorb it.
- **SC-003**: Fleet smoke is unchanged because `core/` and
  `pages/fleet_dashboard/` are not edited.
- **SC-004**: A filter whose caption and dropdown do not share a
  one-dropdown ancestor still fails with the existing anchor for that
  filter id.

## Assumptions

- The operator opens מרס"ל with the same session the Marsal sanity
  suite already uses (`LOGIN_URL`, `AUTH_FILE`, `MANUAL_LOGIN`,
  `HEADLESS`).
- The combobox and its listbox share the field name that `Slicer`
  already matches. District's name on the combobox is `MahoznamePQR`.
- The other five sidebar filters are the same dropdown slicer with
  their own field names. Those names are read from each dropdown.
- The date range stays on the current date writer.
- UI-versus-YAML remains the contract. No warehouse query is added.

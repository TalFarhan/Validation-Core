# Feature Specification: Screen 6 District Filter Read

**Feature Branch**: `054-authorities-screen2-sanity` (spec directory `063-screen6-district-filter`; git checkout stays put)

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Screen 6 sanity fails because `dashboard.screen_6_yaklar_attendance.filters.בחירת_מחוז` reads as empty after the district chip `מחוז צפון` is visibly selected. The placeholder `בחירת מחוז` is gone and the selected token is the element titled `מחוז צפון` inside the sandbox frame. Unselected filters must stay empty, and Screens 4–7 plus the other authorities status blocks must keep their current filter reads."

## Clarifications

### Session 2026-12-09

- Q: Which feature directory and git checkout? → A: New directory
  `specs/063-screen6-district-filter`. `.specify/feature.json` is
  repointed here. Checkout stays `054-authorities-screen2-sanity`.
  Spec 062 is the Marsal dashboard slice and is not edited. Spec 061
  is the Screens 4–7 reader slice and is not edited.
- Q: What is in scope to change? → A: The filter read on
  `pages/authorities_status/page.py` only. The golden file, the Screen
  6 test, `yaml_screen.py`, and `core/` stay as they are.
- Q: What does a selected single filter return? → A: The selected label
  as one string. A golden list still returns a list of labels. No
  selection returns an empty string, or an empty list when the golden
  value is a list.
- Q: May the district name be hardcoded? → A: No. The reader returns
  whatever token the control shows. The golden file remains the
  expected value.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Selected district is read back (Priority: P1)

A validation author runs the Screen 6 golden check. The page selects
the district named in `dashboard.screen_6_yaklar_attendance.filters`,
the blue chip for that district is visible, and the value read back
for `בחירת_מחוז` equals that golden string.

**Why this priority**: The check fails today on this one field
(`ui=''` against the golden district) even though the selection
succeeded. Nothing else in the block can be trusted until this read
matches.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** Screen 6 is open and `בחירת_מחוז` has been applied,
   **When** the block filters are read,
   **Then** `בחירת_מחוז` equals the golden district string.
2. **Given** the same control is read as a single value,
   **When** one district chip is selected,
   **Then** the result is that label as a string.
3. **Given** the same control is read as many values,
   **When** one or more chips are selected,
   **Then** the result is the list of those labels.

---

### User Story 2 - An unselected filter stays empty (Priority: P1)

A validation author reads a sandbox filter that still shows its
`בחירת …` prompt and has no selected chip. The read is empty. Screens
whose golden filter is `null` are not given a district they did not
select.

**Why this priority**: A reader that invents a district on an empty
control would turn the green Screens 4, 5, and 7 checks red, and would
fail every other authorities block that shares this read.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** a filter has no selected chip,
   **When** it is read as a single value,
   **Then** the result is an empty string.
2. **Given** a filter has no selected chip,
   **When** it is read as many values,
   **Then** the result is an empty list.
3. **Given** Screens 4, 5, and 7 already match their golden blocks,
   **When** this read is fixed,
   **Then** those three checks still pass, including their non-null
   filters and their `null` filters.

---

### Edge Cases

- The placeholder `בחירת מחוז` is no longer on the input, and the
  selected label exists only as the chip's title.
- Sibling filters on the same screen still show their `בחירת …`
  placeholders. Their titles and the role-card titles must not be
  returned as the district.
- A clear-control title, a `בחר…` prompt, or a `גלול…` prompt is not a
  selected value.
- Several chips in one control are returned together when the golden
  value is a list, and only the first is returned when it is a string.
- The golden district string is not copied into the page. A different
  live label fails the check and is not written back into the YAML.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: After `בחירת_מחוז` is selected on Screen 6, the block
  filter read MUST return that selected label for the single-value
  read.
- **FR-002**: A many-value read of the same control MUST return the
  selected labels as a list. A single-value read MUST return one
  string.
- **FR-003**: A control with no selected chip MUST return an empty
  string for a single-value read and an empty list for a many-value
  read.
- **FR-004**: The read MUST keep the current result for every filter
  that already matches on Screens 4, 5, 6, and 7, and for the other
  authorities status blocks that use the same filter read.
- **FR-005**: The reader MUST NOT treat the filter's own prompt
  (`בחירת מחוז` or another `בחירת …` / `גלול…` prompt) as the selected
  value.
- **FR-006**: The golden file MUST stay unchanged. An empty read is a
  failure against a real golden label. It is not a reason to clear
  that label.
- **FR-007**: New or edited comments in the page MUST be English.

### Key Entities

- **Filter key**: A key under `filters` in a golden block. Underscores
  in the key are spaces in the control's accessible name
  (`בחירת_מחוז` → `בחירת מחוז`).
- **Selected chip**: The label shown for one chosen value after the
  prompt disappears. On Screen 6 the district chip's title is that
  label.
- **Filter read**: Either one string (golden value is a string) or a
  list of strings (golden value is a list). `null` in the golden file
  means the filter is not applied and is not compared.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic. This
  slice does not edit it.
- **AC-002**: `AuthoritiesStatusPage` already subclasses `ReportShell`.
  This slice does not re-implement login, catalog search, iframe wait,
  or last-refresh.
- **AC-003**: Report-ready state stays on the authorities page.
- **AC-004**: `read_block_metrics`, `apply_block_filters`, and the
  Screen 4–7 test entry points keep their contracts. The Screen 6 test
  body stays.
- **AC-005**: Layer 2 (`core/components/`) is not edited. The district
  label and the chip title stay on the authorities page. `core/` does
  not load `data/reshuyot/`.
- **AC-006**: The only code edit is `pages/authorities_status/page.py`.
  No report SQL is added.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v` passes, including `dashboard.screen_6_yaklar_attendance.filters.בחירת_מחוז` equal to the golden district string.
- **SC-002**: The same single-value read returns an empty string when that control has no chip, and the many-value read returns an empty list.
- **SC-003**: `pytest` on `test_screen4_sanity.py`, `test_screen5_sanity.py`, and `test_screen7_sanity.py` with `-m sanity -v` still passes.
- **SC-004**: `data/reshuyot/db_sanity.yaml` is byte-stable. `core/` is not modified.
- **SC-005**: Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

## Assumptions

- The blue chip is already selected by the existing apply path. This
  slice fixes the read, not the click that chooses the district.
- The selected label is the chip title inside the sandbox frame that
  belongs to that filter, not a title elsewhere on the screen.
- Screens 4, 5, and 7 keep `בחירת_מחוז: null`, so they do not compare
  that key. Their non-null filters still go through the same reader
  and must keep matching.
- Screen 1 still reads `בחירת מחוז` through the placeholder path. That
  path stays for a control whose prompt is still present.
- Inline comments added or rewritten in the page are English only.

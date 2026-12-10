# Feature Specification: Screen 7 Policy Filter Read

**Feature Branch**: `054-authorities-screen2-sanity` (spec directory `064-screen7-filter-read`; git checkout stays put)

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Screen 7 sanity fails because `dashboard.screen_7_educational_institutions.filters.מדיניות_התגוננות` reads as `בחירת שורה` while the blue chip `חלקית` is selected. `בחירת שורה` is the table row selector, not the filter chip. Screen 6 passes in the same working tree. The read must return `חלקית`, and Screens 4–6 must keep passing."

## Clarifications

### Session 2026-12-09

- Q: Which feature directory and git checkout? → A: New directory
  `specs/064-screen7-filter-read`. `.specify/feature.json` is
  repointed here. Checkout stays `054-authorities-screen2-sanity`.
  Spec 063 is the Screen 6 district-chip slice and is not edited.
- Q: What is in scope to change? → A: The filter read on
  `pages/authorities_status/page.py` only. The golden file, the Screen
  7 test, `yaml_screen.py`, and `core/` stay as they are.
- Q: What does the selected policy filter return? → A: The selected
  chip label as one string (`חלקית` in the golden file today). The
  reader does not hardcode that word. A golden list still returns a
  list. No selection returns an empty string, or an empty list when
  the golden value is a list.
- Q: May the row selector be treated as a filter value? → A: No.
  `בחירת שורה` and any other prompt that starts with `בחר` or `בחיר`,
  and any `גלול` prompt, are chrome.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Selected policy chip is read back (Priority: P1)

A validation author runs the Screen 7 golden check. The page selects
`מדיניות_התגוננות`, the blue chip `חלקית` is visible, and the value
read back equals that golden string. The table control `בחירת שורה`
is not the filter value.

**Why this priority**: The check fails today on this one field
(`ui='בחירת שורה'` against golden `חלקית`) even though the chip is
selected. Screen 6 already passes, so this is the remaining filter
miss.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** Screen 7 is open and `מדיניות_התגוננות` has been applied,
   **When** the block filters are read,
   **Then** `מדיניות_התגוננות` equals the golden policy string.
2. **Given** the same control is read as a single value,
   **When** one policy chip is selected,
   **Then** the result is that chip label as a string.
3. **Given** the row selector `בחירת שורה` is visible on the same screen,
   **When** the policy filter is read,
   **Then** the result is the chip, not the row selector.

---

### User Story 2 - Screen 6 and Screens 4–5 stay green (Priority: P1)

A validation author re-runs Screen 6 and Screens 4 and 5 after the
policy read is fixed. Screen 6 still returns the selected district.
Screen 5 still returns its task list. Screen 4 still has only null
filters.

**Why this priority**: The policy filter and the district filter share
`_chips`, `_sandbox_tokens`, and `_read_block_filter`. A chrome filter
that is too wide would turn a passing screen red.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** Screen 6 has selected its district chip,
   **When** `בחירת_מחוז` is read,
   **Then** the result is still the golden district (`מחוז צפון` in the file today).
2. **Given** Screen 5's task filter is a list,
   **When** the block is compared,
   **Then** `בחירת_משימות_מתוך_יעדים` still matches.
3. **Given** a filter has no selected chip,
   **When** it is read,
   **Then** a single-value read is an empty string and a many-value read is an empty list.

---

### Edge Cases

- The policy label `מדיניות התגוננות` does not start with `בחיר`, so
  the unnamed-chip branch that Screen 6 uses does not run for it.
- The row selector is spelled `בחירת` (bet, het, yod, resh, tav). A
  guard that only accepts the prefix `בחר` (bet, het, resh) does not
  match that word.
- `בחר שורה` (no yod) is also chrome. Both spellings are rejected.
- A `גלול` prompt is chrome.
- Sibling filters that still show a `בחירת …` prompt are not this
  filter's value. A chip title outside this filter's token container
  is not this filter's value.
- The golden policy string is not copied into the page. A different
  live label fails the check and is not written back into the YAML.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: After `מדיניות_התגוננות` is selected on Screen 7, the
  single-value filter read MUST return the selected chip label.
- **FR-002**: Sandbox chip extraction MUST be able to return that chip
  for a filter label that does not start with `בחיר`.
- **FR-003**: The read MUST reject chrome that starts with `בחר` or
  `בחיר` (including `בחירת שורה`) and chrome that starts with `גלול`.
  The row selector MUST NOT be returned ahead of the selected chip.
- **FR-004**: A many-value read MUST return the selected labels as a
  list. A single-value read MUST return one string. No chip returns
  `""` or `[]`.
- **FR-005**: Screen 6's district read, Screen 5's task list, and
  Screen 4's null filters MUST keep matching. The branch that already
  reads a `בחיר…` chip stays.
- **FR-006**: The golden file MUST stay unchanged. `חלקית` is not
  hardcoded in the page.
- **FR-007**: New or edited comments in the page MUST be English.

### Key Entities

- **Filter key**: `מדיניות_התגוננות` under
  `dashboard.screen_7_educational_institutions.filters`. The accessible
  name is the key with `_` replaced by a space (`מדיניות התגוננות`).
- **Selected chip**: The blue token for the chosen policy. In the
  golden file today that label is `חלקית`.
- **Row selector**: The table control `בחירת שורה`. It is chrome, not
  a filter chip.
- **Filter read**: One string when the golden value is a string. A
  list when the golden value is a list. `null` means the filter is
  not applied and is not compared.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic. This
  slice does not edit it.
- **AC-002**: `AuthoritiesStatusPage` already subclasses `ReportShell`.
  This slice does not re-implement login, catalog search, iframe wait,
  or last-refresh.
- **AC-003**: Report-ready state stays on the authorities page.
- **AC-004**: `read_block_metrics`, `apply_block_filters`, and the
  Screen 4–7 test entry points keep their contracts. The Screen 7 test
  body stays.
- **AC-005**: Layer 2 (`core/components/`) is not edited. The policy
  label and the chip title stay on the authorities page. `core/` does
  not load `data/reshuyot/`.
- **AC-006**: The only code edit is `pages/authorities_status/page.py`.
  No report SQL is added.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v` passes, including `dashboard.screen_7_educational_institutions.filters.מדיניות_התגוננות` equal to `חלקית`.
- **SC-002**: The same single-value read does not return `בחירת שורה`.
- **SC-003**: `pytest` on `test_screen6_sanity.py`, `test_screen4_sanity.py`, and `test_screen5_sanity.py` with `-m sanity -v` still passes. Screen 6 still matches `בחירת_מחוז`.
- **SC-004**: `data/reshuyot/db_sanity.yaml` is unchanged. `core/` is not modified.
- **SC-005**: Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

## Assumptions

- The blue chip is already selected by the existing apply path. This
  slice fixes the read, not the click that chooses the policy.
- Screen 6 passes in this working tree through the chip path added for
  labels that start with `בחיר`. That path stays.
- Screens 4 and 5 keep their current golden filters. Screen 4's
  filters are all `null`. Screen 5's only non-null filter is the list
  `בחירת_משימות_מתוך_יעדים`.
- Inline comments added or rewritten in the page are English only.

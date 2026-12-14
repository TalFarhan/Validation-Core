# Feature Specification: Screen 7 Donut Total Count

**Feature Branch**: `main` (spec directory `067-screen7-donut-total`; git checkout stays put)

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "In `test_screen7_sanity.py::test_authorities_screen7_matches_golden`, `dashboard.screen_7_educational_institutions.educational_institutions.סך_הכל` fails with `ui='100' golden=12`. The visual shows `100.0%` on the donut and `12` on the `סה"כ` / `מוסדות חינוך` row. The reader must return that count, not the percent."

## Clarifications

### Session 2026-12-10

- Q: Which feature directory and git checkout? → A: New directory
  `specs/067-screen7-donut-total`. `.specify/feature.json` is
  repointed here. Checkout stays `main`. Spec 066 is the Screen 3
  Show-as-a-table exit and is not edited.
- Q: What is in scope to change? → A: The Screen 7
  `educational_institutions` donut read on
  `pages/authorities_status/page.py` (`_read_donut_measures` and
  `_donut_callout_number`). The golden file, the Screen 7 test,
  `yaml_screen.py`, and `core/` stay as they are.
- Q: What does `סך_הכל` return? → A: The count painted on the summary
  row next to `סה"כ` (`12` on the current screen). It is not the donut
  center `100.0%`, and it is not a slice count unless that slice is
  the same number by coincidence.
- Q: Which caption is the total? → A: The short token `סה"כ` (any
  quote mark `_fold_quotes` already treats as the same). The card
  title `מוסדות חינוך` is the same row's subject in the screenshot and
  is also the heading beside the percent, so it is not the lookup key.
- Q: What stays compared on Screen 7? → A: The date, the
  `מדיניות_התגוננות` filter, `summary`, `אחוז_פתיחה`, `פירוט`, the
  compliance table, the daily trend, and the bottom tabs. Golden `12`
  is not hardcoded and is not rewritten.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The institutions total is the count beside `סה"כ` (Priority: P1)

A validation author runs the Screen 7 golden check under the active
date and `מדיניות_התגוננות` filter. The donut center shows a percent.
The summary row under it shows a count beside `סה"כ`.
`educational_institutions.סך_הכל` equals that count.

**Why this priority**: The check fails today on this one leaf
(`ui='100'` against golden `12`) before the rest of the donut is
compared. The percent is a different field (`אחוז_פתיחה`).

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** Screen 7 is open on the golden date and the policy filter,
   **When** `educational_institutions` is read,
   **Then** `סך_הכל` is the count on the `סה"כ` row (`12` in the golden
   file today).
2. **Given** the donut center shows `100.0%`,
   **When** `סך_הכל` is read,
   **Then** that percent is not the total. `אחוז_פתיחה` still carries
   the percent.
3. **Given** the breakdown row shows `נפתחו פיזית באופן מלא`, `מקוון`,
   `קפסולות`, `סגורים`, and `סיום לימודים`,
   **When** `פירוט` is read,
   **Then** each of those counts is unchanged.

---

### User Story 2 - A different percent, a zero total, or a grouped total still reads as a count (Priority: P2)

The same reader later sees a center percent other than `100.0%`, a
`סה"כ` of `0`, or a total written with a thousands comma or a grouping
space. The total is still the full count on the `סה"כ` row.

**Why this priority**: The live screen is `100.0%` and `12`. The miss
that produced `100` also drops the rest of `100.0%`, and the fallback
number scan stops at a comma or a space. Those shapes are not a second
live run. They are rules of the same read.

**Independent Test**: The Screen 7 command covers the live `12`. The
reader rules below cover the other shapes. No second portal scenario
is required.

**Acceptance Scenarios**:

1. **Given** the donut center is `75.5%`, `0%`, or `0.0%`,
   **When** `סך_הכל` is read,
   **Then** the result is the `סה"כ` count, not `75`, `0` from the
   percent, or any other prefix of that percent.
2. **Given** the measure line beside `סה"כ` is `0`,
   **When** `סך_הכל` is read,
   **Then** the result is `0`. An empty fallback is not used.
3. **Given** the measure line beside `סה"כ` is `1,234` or `1 234`,
   **When** `סך_הכל` is read,
   **Then** the result is that whole line. The compare already strips
   grouping commas and spaces. The reader does not return `1`.

---

### Edge Cases

- The YAML key `סך_הכל` is spaced as `סך הכל`. That string is not
  painted. The painted totals token is `סה"כ`.
- The card title `מוסדות חינוך` sits on the line above `100.0%` and
  again as a caption on the summary row. Searching that title for a
  number selects the percent.
- A number scan that accepts `100` out of `100.0%` reports `ui='100'`.
  `_assert_value` would also collapse a percent string, but this
  failure's `actual` is already the string `100`. The assertion helper
  stays.
- A slice label (`מקוון`, `קפסולות`, `סגורים`, `סיום לימודים`,
  `נפתחו פיזית באופן מלא`) is not the totals caption.
- The number above `סה"כ` is the total. The number after `סה"כ` can be
  the next slice. The total read uses the pairing that puts the
  measure on the caption, the same pairing the slices already use.
- Golden `12` and `100.0` stay in the YAML. A different live count
  fails the check and is not written back.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `educational_institutions.סך_הכל` MUST be the non-percent
  count paired with the painted `סה"כ` caption.
- **FR-002**: A donut center percent (`100.0%` or any other percent)
  MUST NOT be returned as `סך_הכל`. The integer prefix of a percent
  MUST NOT be treated as that count.
- **FR-003**: The card title `מוסדות חינוך` MUST NOT be the lookup key
  for the total.
- **FR-004**: `אחוז_פתיחה` MUST still be the percent. `פירוט` MUST still
  be the five status counts. The rest of Screen 7 MUST stay on its
  current readers.
- **FR-005**: A `סה"כ` measure of `0` MUST be returned as `0`. A
  measure written with commas or grouping spaces MUST be returned as
  the whole measure line.
- **FR-006**: When `סה"כ` has no measure, the total MUST stay empty.
  The center percent MUST NOT fill that gap.
- **FR-007**: The golden file MUST stay unchanged. `12` and `100.0`
  are not hardcoded in the page.
- **FR-008**: New or edited comments in the page MUST be English.

### Key Entities

- **Donut block**: `educational_institutions` under
  `dashboard.screen_7_educational_institutions`. `type` is `donut`.
  The YAML key is English, so the visual is located by its measure
  labels, not by using `סך הכל` as a title.
- **Total**: `סך_הכל`, golden integer `12`. Painted caption `סה"כ`.
- **Opening percent**: `אחוז_פתיחה`, golden float `100.0`. Painted as
  the donut center percent.
- **Breakdown**: `פירוט` with `נפתחו_פיזית_באופן_מלא`, `מקוון`,
  `קפסולות`, `סגורים`, `סיום_לימודים`.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic. This
  slice does not edit it.
- **AC-002**: `AuthoritiesStatusPage` already subclasses `ReportShell`.
  This slice does not re-implement login, catalog search, iframe wait,
  or last-refresh.
- **AC-003**: Report-ready state stays on the authorities page.
- **AC-004**: `read_screen_7_metrics` keeps calling `read_block_metrics`.
  The Screen 7 test body stays.
- **AC-005**: Layer 2 (`core/components/`) is not edited. The donut
  labels stay on the authorities page. `core/` does not load
  `data/reshuyot/`.
- **AC-006**: The only code edit is `pages/authorities_status/page.py`.
  No report SQL is added.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v` passes, including `educational_institutions.סך_הכל` equal to `12` under the active date and `מדיניות_התגוננות` filter.
- **SC-002**: The same read does not return `100` or `100.0%` for `סך_הכל` while the center shows `100.0%` and `סה"כ` shows `12`.
- **SC-003**: `אחוז_פתיחה` still matches `100.0`, and `פירוט` still matches the five status counts.
- **SC-004**: `data/reshuyot/db_sanity.yaml` is unchanged. `yaml_screen.py` is unchanged. `core/` is not modified.
- **SC-005**: Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited. Screen 4 donuts do not call this reader.

## Assumptions

- The date and the policy filter are already applied by
  `assert_screen_matches_golden` before the read. This slice fixes the
  donut total, not navigation or the filter click.
- The failure recorded in `result/runs/20261210_111557` is the current
  evidence: `ui='100' golden=12`, with `100.0%` in the donut and `12`
  above `סה"כ`.
- Screen 4 donuts are Hebrew-titled and use `status`, `count`, and
  `percentage`. They do not call `_read_donut_measures`. Their branch
  stays.
- Inline comments added or rewritten in the page are English only.

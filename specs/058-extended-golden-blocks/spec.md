# Feature Specification: Extended Golden Block Validation

**Feature Branch**: `054-authorities-screen2-sanity` (spec directory `058-extended-golden-blocks`; git checkout stays put)

**Created**: 2026-12-07

**Status**: Draft

**Input**: User description: "The golden YAML was extended. Validate only the blocks that were added or changed. Do not rewrite the suite, and do not change assertion rules to force a pass. Diff the golden YAML and list every new or edited key path. Find the single loader that reads this file and the sanity test that compares that path to the live screen. Find the reader that produces the same path. Do not hardcode dates, filter labels, column names, or expected numbers. A new key must be nested under the block the test already loads and must not replace a sibling key of the same name. Each field is its own key on its own line. Sequence items use the same indent style as the existing lists in that block. Run the existing sanity test with the marker and verbosity that test already uses. Apply only the filters already declared in the same golden block. Read the failure as ui versus golden at the YAML path. Treat the live read as the source of the values. Update the golden block so it contains only columns and values the reader actually returns for those filters. Drop a golden field the export does not return. Keep the row identity key the test already uses. If the reader drops, shifts, or truncates columns that are visible for that block, fix the reader and then set the golden values from the corrected read. Re-run that same sanity test once. Report the command, pass or fail, and the YAML paths that were updated."

## Clarifications

### Session 2026-12-07

- Q: Which feature directory and git checkout? → A: New directory
  `specs/058-extended-golden-blocks`. `.specify/feature.json` is repointed here.
  Checkout stays `054-authorities-screen2-sanity`. Specs 054, 056, and 057 are
  not edited. 057 forbids golden edits and is a different slice. 056 repaired
  structure and added readers; this slice reconciles values for the extension
  only.
- Q: Which file, and which paths are in scope? → A: The uncommitted extension of
  `data/reshuyot/db_sanity.yaml`. Scope is every key path `git diff` shows as
  added or value-edited under the block the matching sanity test already loads.
  On 2026-12-07 that block is `dashboard.screen_2_service_targets`, and the
  added keys are `final_grade_trend` and `table_data`. A trailing newline on the
  last existing score line is not a value edit. The implementer re-lists paths
  from the diff. A path that is not in that list is not rewritten.
- Q: Which loader, test, and reader? → A: One loader for this path:
  `load_sanity_data` in
  `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`. The test
  is `test_authorities_screen2_matches_golden` (`@pytest.mark.sanity`). The
  reader is `AuthoritiesStatusPage.read_screen_2_metrics`. Screen 1 loads the
  same file for `dashboard.screen_1_national_status` and is not this comparator.
- Q: What must the parse look like? → A: `yaml.safe_load` succeeds.
  `grade_trends` stays null. The sibling `data` list of `{date, scores}` stays
  that list. `final_grade_trend` is a mapping whose child is `data`. `table_data`
  is a list under the same block. Each field is its own key on its own line.
  Sequence dashes use the indent already used by `service_targets` in that block.
- Q: What may the test file change? → A: Nothing in this slice. Assertion
  helpers, the `ui=` / `golden=` template, `_row_identity`, the marker, the
  fixture, and the filter-apply order stay. `validation_step` wrappers already
  in the working tree stay. Row identity stays `English_Date` for the final-grade
  series and `מחוז` for district rows, because that is what the test already uses.
- Q: Where do replacement values come from? → A: The dict
  `read_screen_2_metrics()` returns after the test has applied only `date` and
  `filters` from this golden block. Unchanged blocks are not refreshed from that
  read. A golden field the export does not return is dropped, except the row
  identity key. A visible column the reader drops, shifts, or truncates is fixed
  in the reader first; the golden value is then copied from that corrected read.
- Q: How many live runs? → A: The existing command once to read failures, then
  the same command once more after the golden (and, only if required, the
  reader) is updated. The second result is the one reported. There is no third
  run and no edit aimed only at turning the second result green.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Only the extension is in scope (Priority: P1)

A validation author diffs the golden file, names every new or edited key path,
and ties each path to the loader, the sanity test, and the reader that already
own that block.

**Why this priority**: Updating the wrong block, or rewriting the suite, would
hide a real mismatch and violate the request.

**Independent Test**: `git diff` of `data/reshuyot/db_sanity.yaml` lists the
paths. The Screen 2 test is the only test whose loaded block contains them.
Screen 1, Hosen, and Hasbara loaders are not used for those paths.

**Acceptance Scenarios**:

1. **Given** the golden file diff, **When** the inventory is written, **Then**
   every added or value-edited key path is listed, and a newline-only change on
   an unchanged scalar is not treated as a new block.
2. **Given** those paths sit under `dashboard.screen_2_service_targets`,
   **When** the owner is named, **Then** it is `load_sanity_data` plus
   `test_authorities_screen2_matches_golden` plus `read_screen_2_metrics`.
3. **Given** a key outside that diff, **When** this slice finishes, **Then**
   its value is unchanged.

---

### User Story 2 - The extension parses under the loaded block (Priority: P1)

The same author loads the file. Each new key is nested under the block the
test already loads. A new key does not replace a sibling of the same name.
Fields stay one key per line, and lists follow the indent already used in
that block.

**Why this priority**: A duplicate `data` key at the sibling indent would drop
the existing trend rows before any live compare runs.

**Independent Test**: `yaml.safe_load` returns `grade_trends is None`, a
sibling `data` list whose first row has `date` and `scores`,
`final_grade_trend["data"]` as its own list, and `table_data` as a list. The
first row of each new list still has the identity key the test already uses.

**Acceptance Scenarios**:

1. **Given** the extended file, **When** `yaml.safe_load` runs, **Then** it
   returns a document and does not raise `ParserError`.
2. **Given** `final_grade_trend.data`, **When** the document is read, **Then**
   it does not replace `dashboard.screen_2_service_targets.data`.
3. **Given** the lists already in that block, **When** a new sequence is
   indented, **Then** its dash column matches those lists and each field is
   on its own line.

---

### User Story 3 - The live read supplies the new values (Priority: P1)

The author runs the existing Screen 2 sanity test once. Failures are read as
`ui` versus `golden` at a YAML path. For the added or changed paths only, the
golden block is updated to the columns and values the reader returned for the
filters that block already declares. The suite and its assertion rules stay.

**Why this priority**: The extension is unverified until the same test that
guards the block has been run against the live screen.

**Independent Test**: Command
`pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v`.
The test applies `date`, then `filters`, from the golden block and no other
slicer. A mismatch message keeps the form `<yaml path>: ui=... golden=...`.

**Acceptance Scenarios**:

1. **Given** the golden block declares `date` and `filters`, **When** the test
   runs, **Then** those are the only filters applied.
2. **Given** a failure under an added or changed path, **When** it is read,
   **Then** the path, the ui value, and the golden value are the evidence.
3. **Given** the reader returns a row for that path, **When** the golden block
   is updated, **Then** it keeps the row identity key and contains only columns
   and values that read returned.
4. **Given** a golden field is absent from the export and is not the row
   identity key, **When** the block is updated, **Then** that field is removed.
5. **Given** a column is visible for that block and the reader drops, shifts,
   or truncates it, **When** the failure is diagnosed, **Then** the reader is
   fixed and the golden values are taken from the corrected read.
6. **Given** a failure under a key the diff did not add or edit, **When** this
   slice updates the file, **Then** that key is left as it was.
7. **Given** any edit in this slice, **When** the test module is reviewed,
   **Then** `assert_value`, `_assert_tree`, `_assert_rows`, and `_row_identity`
   are unchanged.

---

### User Story 4 - One re-run is the report (Priority: P2)

After the golden update (and a reader fix only when story 3 required one), the
author runs that same command once and reports the command, pass or fail, and
the YAML paths that were updated.

**Why this priority**: The request stops after one confirmation run. Further
edits to chase a green result are out of scope.

**Independent Test**: The second pytest invocation uses the same file, marker,
and verbosity. The report names that command, the outcome, and each updated
path. No third invocation is started.

**Acceptance Scenarios**:

1. **Given** the golden paths were updated from the live read, **When** the
   same sanity command runs again, **Then** that result is the reported result.
2. **Given** the second run fails on a path this slice was not allowed to
   change, **When** the result is reported, **Then** the failure is reported
   and the suite is not rewritten to hide it.

### Edge Cases

- The reader raises before the walk, with an empty table or a header sample.
  That is a reader failure for the added block. Fix the reader so the visible
  columns come back, then copy golden values from the corrected read. Do not
  delete the golden block to avoid the error.
- The export returns the identity column under a header the mapper renames.
  The golden row keeps the identity key the test already uses (`English_Date`
  or `מחוז`). The mapper may keep that rename. It must not drop the column.
- The export omits `selected` and the golden series has no `selected` key.
  Do not add `selected` unless the corrected read returns it.
- A displayed score has a fractional part. Store it as a YAML float so the
  existing float check sees the fraction. A whole number stays an int. A
  non-numeric cell, including `ללא ציון`, stays a string. Do not change
  `assert_value` so that an int golden ignores a fraction.
- Extra UI rows and extra UI columns do not fail the current walk. Do not add
  assertions for them. Do not delete a visible exported column from the golden
  file just because an older golden row lacked it: the golden row for an added
  block should contain the columns the corrected read returned.
- An unchanged block fails the same run. Leave it. Report it if it still fails
  on the re-run.
- Do not round-trip the file through a YAML dumper. In-place edits keep the
  rest of the file's indent, quotes, and key order.
- Portal login, a missing report, or a spinner that never settles is an
  environment failure. Do not edit the golden file or the reader to skip it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The slice MUST start from `git diff` of `data/reshuyot/db_sanity.yaml`
  and MUST list every added or value-edited key path before editing values.
- **FR-002**: The comparator MUST be the existing sanity test that loads the
  block containing those paths. For the current diff that test is
  `test_authorities_screen2_matches_golden`, the loader is its
  `load_sanity_data`, and the reader is `read_screen_2_metrics`.
- **FR-003**: A new key MUST be nested under the block that test already loads.
  It MUST NOT replace a sibling key of the same name. `grade_trends` MUST stay
  null. The sibling `data` list MUST keep `{date, scores}` rows.
- **FR-004**: Each field MUST be its own key on its own line. Sequence items
  MUST use the same indent style as the existing lists in that block.
- **FR-005**: The live check MUST be
  `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v`
  and MUST apply only `date` and `filters` already declared in that golden block.
- **FR-006**: A comparison failure MUST be read as `ui` versus `golden` at the
  YAML path the test already prints. Assertion helpers and `_row_identity`
  MUST NOT be changed to force a pass.
- **FR-007**: For added or changed paths only, the golden value MUST be the
  value the reader returns for those filters. The golden row MUST keep the
  identity key the test already uses and MUST contain only columns the
  corrected read returns.
- **FR-008**: A golden field the export does not return MUST be dropped, except
  the row identity key. If that identity key is missing from a visible table,
  the reader MUST be fixed rather than the key removed.
- **FR-009**: If the reader drops, shifts, or truncates a column that is visible
  for that block, the reader MUST be fixed first and the golden values MUST be
  taken from the corrected read. The fix MUST NOT add a hardcoded date, filter
  label, column whitelist, or expected number in order to pass.
- **FR-010**: Unchanged golden blocks, Screen 1, other dashboards, `core/`,
  root `conftest.py`, and specs 054, 056, and 057 MUST NOT be edited. The test
  module MUST NOT be rewritten.
- **FR-011**: After the update, the same sanity command MUST be run once. The
  report MUST include the command, pass or fail, and the YAML paths that were
  updated. The slice MUST NOT start a third run or a follow-up edit.

### Key Entities

- **Golden extension**: The added or value-edited key paths in
  `data/reshuyot/db_sanity.yaml` under the block the Screen 2 test loads.
- **Loaded block**: `dashboard.screen_2_service_targets`, including its `date`
  and `filters`, which are applied and not retargeted.
- **Live read**: The dict from `read_screen_2_metrics()` after those filters.
  It is the source of values for the extension only.
- **Row identity**: `English_Date` on `final_grade_trend.data` rows, `מחוז` on
  `table_data` rows. Already chosen by `_row_identity`.
- **Comparison failure**: A message `<yaml path>: ui=... golden=...` from the
  existing walk.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: `core/portal` and `core/components` MUST NOT be edited. A reader
  fix stays on `pages/authorities_status/page.py`.
- **AC-002**: The test body MUST keep calling `open_screen_2`,
  `select_screen_2_filter`, `wait_for_screen_2_idle`,
  `screen_2_section_visible`, and `read_screen_2_metrics`. It MUST NOT grow
  locators.
- **AC-003**: Root `conftest.py` MUST NOT be edited and MUST NOT import this page.
- **AC-004**: No new SQL client. This sanity block stays UI versus golden YAML.
- **AC-005**: No `sleep`, `wait_for_timeout`, or `networkidle` in a reader fix.
- **AC-006**: Dates, filter labels, column names, and expected numbers MUST NOT
  be added as literals to force a pass. Section labels and identity keys that
  already exist on the page and in the test stay.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The diff inventory names only added or value-edited paths, and
  the loader, test, and reader for that block are the Screen 2 trio above.
- **SC-002**: `yaml.safe_load` succeeds, sibling `{date, scores}` data remains,
  and the new keys stay nested under `dashboard.screen_2_service_targets` in
  the existing list indent.
- **SC-003**: The sanity command runs once as diagnosis and once as the report.
  The report states the command, pass or fail, and every YAML path whose value
  or columns changed.
- **SC-004**: `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`
  assertion helpers are unchanged. Unchanged golden blocks keep their values.
- **SC-005**: A reader edit, if any, is limited to a drop, shift, or truncation
  of a column that is visible for an added or changed block, and the golden
  values after that edit come from the corrected read.

## Assumptions

- The working tree already contains the Screen 2 readers and the test's
  `English_Date` / `מחוז` identity branches. This slice does not revert them
  and does not re-implement feature 056.
- `validation_step` wrappers already in the Screen 2 test stay. They are not
  part of the golden comparison.
- Git checkout stays on `054-authorities-screen2-sanity`. Planning does not
  switch branches.
- The portal session used by `authorities_status_dashboard` is available for
  the two pytest runs. This slice does not add a database client.
- "The golden block" in the request means the added or changed keys inside
  `dashboard.screen_2_service_targets`, not the whole dashboard document.
- Feature 056's note that values must not be edited to force a live number to
  match applied to the structure repair. This slice is the later, explicit
  permission to replace values on the extended paths from the live read, while
  still forbidding assertion changes.

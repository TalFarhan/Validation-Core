# Feature Specification: Screen 3 Golden Block Validation

**Feature Branch**: `054-authorities-screen2-sanity` (spec directory `059-screen3-golden-blocks`; git checkout stays put)

**Created**: 2026-12-07

**Status**: Draft

**Input**: User description: "The golden YAML was extended for Screen 3. Validate only the blocks that were added or changed under Screen 3. Do not rewrite the suite, and do not change assertion rules to force a pass. Diff the golden YAML and list every new or edited key path under Screen 3 (including filters, summary cards, main table rows, map states, and `view_mode` / Show as a table blocks). Find the single loader that reads this file, the sanity test that compares those paths to the live screen, and the reader(s) that produce them. Do not hardcode dates, filter labels, municipality names, column names, or expected numbers. Parse the file. Any new key must be nested under the Screen 3 block the test already loads. It must not replace a sibling key of the same name. Each field is its own key on its own line. Sequence items use the same indent style as the existing lists in that block. Preserve UTF-8 encoding, Hebrew characters, and proper quoting for strings containing quotes or colons. Run the existing sanity test that loads Screen 3, with the marker and verbosity that test already uses. Apply only the filters already declared in that same golden block. If the block specifies a drill-down or `view_mode` (such as right-click then Show as a table), ensure the reader executes that transition and returns to the report cleanly. Read any failure as UI versus golden at the exact YAML path. Treat the live read as the source of the values, unless the live UI returns empty data, error states (`NaN`, `Error`), or broken layout where data is expected, in which case stop and report a genuine product bug. Otherwise, update the golden block so it contains only columns and values the reader actually returns for those filters. Drop any golden field the export/reader does not return. Keep the row identity key the test already uses. If the reader drops, shifts, or truncates visible columns or multi-line text fields for that block, fix the reader and then set the golden values from the corrected read. Re-run that same sanity test once. Report the command, pass or fail, and the exact YAML paths that were updated."

## Clarifications

### Session 2026-12-07

- Q: Which feature directory and git checkout? → A: New directory
  `specs/059-screen3-golden-blocks`. `.specify/feature.json` is repointed here.
  Checkout stays `054-authorities-screen2-sanity`. Specs 054, 056, 057, and 058
  are not edited. 058 reconciles the authorities Screen 2 extension
  (`final_grade_trend`, `table_data`). This slice is Screen 3 only.
- Q: Which paths are in scope on 2026-12-07? → A: None. `git diff` of
  `data/reshuyot/db_sanity.yaml` adds keys only under
  `dashboard.screen_2_service_targets`. `data/hosen/db_sanity.yaml` and
  `data/hasbara/db_sanity.yaml` are clean. A Screen 3 key that is not in the
  diff is not rewritten. The implementer re-lists paths from the diff before
  any edit. An empty list stops the slice.
- Q: Which Screen 3 loader, test, and reader already exist? → A: Hosen is the
  only single Screen 3 comparator. Loader `load_sanity_data` in
  `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`. Test
  `test_hosen_screen3_matches_golden` (`@pytest.mark.sanity`). Reader
  `HosenStatusPage.read_screen_3_metrics`. Its block is
  `hosen_dashboard.screen_3_geographic_investigation`. Hasbara Screen 3 is
  three tests against `hasbara_dashboard.screen_3_satisfaction_feedback` and
  is also clean. Authorities has no `screen_3` key, no `test_screen3`, and no
  `read_screen_3_metrics`. This slice does not add them.
- Q: What is the row identity and the Show-as-a-table rule? → A: Keep the
  identity key the matching test already uses. On the existing Hosen Screen 3
  test that key is `date` for chart `data` rows and `title` for category
  charts. `רשות` is an example of an identity key, not a key to insert.
  A `view_mode` or drill-down transition runs only when that golden block
  already declares it, through the reader the test already calls. No golden
  file currently has a `view_mode` key.
- Q: When does the live read stop being the source? → A: Empty data, `NaN`,
  `Error`, or a broken layout where that block expects data is a product bug.
  Stop. Do not write those states into the golden file and do not change
  assertions to pass them.
- Q: How many live runs when the inventory is empty? → A: Zero. Do not open
  the portal to refresh an unchanged Screen 3 block. When the diff later
  lists Screen 3 paths, run that block's existing sanity command once to
  read failures, then the same command once more after the golden update
  (and a reader fix only when the read dropped, shifted, or truncated a
  visible column or a multi-line text field). The second result is the one
  reported. No third run.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Only a Screen 3 diff is in scope (Priority: P1)

A validation author diffs the golden files, names every new or edited key
path that sits under a Screen 3 block, and ties each path to the loader, the
sanity test, and the reader that already own that block.

**Why this priority**: Updating Screen 2, or writing a new Screen 3 suite,
would hide a real mismatch and violate the request.

**Independent Test**: `git diff` of `data/reshuyot/db_sanity.yaml`,
`data/hosen/db_sanity.yaml`, and `data/hasbara/db_sanity.yaml`. On
2026-12-07 the Screen 3 path list is empty. The authorities additions
`final_grade_trend` and `table_data` are absent from that list.

**Acceptance Scenarios**:

1. **Given** the golden diffs, **When** the inventory is written, **Then**
   every added or value-edited key path under a Screen 3 block is listed,
   including filters, summary cards, main table rows, map states, and
   `view_mode` when those keys actually changed. A newline-only change on an
   unchanged scalar is not a new block.
2. **Given** the inventory is empty, **When** this slice finishes, **Then**
   no golden file, page, or test is edited, and no sanity command is started.
3. **Given** a path under `dashboard.screen_2_service_targets`, **When** this
   slice finishes, **Then** that path is unchanged by this slice.
4. **Given** a later diff adds keys under the Hosen Screen 3 block, **When**
   the owner is named, **Then** it is `load_sanity_data` plus
   `test_hosen_screen3_matches_golden` plus `read_screen_3_metrics`.

---

### User Story 2 - A new Screen 3 key stays nested (Priority: P1)

When the diff does contain Screen 3 keys, the same author loads the file.
Each new key is nested under the Screen 3 block the test already loads. A
new key does not replace a sibling of the same name. Fields stay one key per
line. Lists follow the indent already used in that block. UTF-8 and Hebrew
stay. A string that contains a quote or a colon is quoted.

**Why this priority**: A duplicate sibling key would drop an existing Screen
3 list before any live compare runs.

**Independent Test**: `yaml.safe_load` returns the Screen 3 block the test
already loads, with each new key nested inside it and the previous sibling
of the same name still present.

**Acceptance Scenarios**:

1. **Given** an extended Screen 3 file, **When** `yaml.safe_load` runs,
   **Then** it returns a document and does not raise `ParserError`.
2. **Given** a new key, **When** the document is read, **Then** it sits under
   the Screen 3 block and does not replace a sibling key of the same name.
3. **Given** the lists already in that block, **When** a new sequence is
   indented, **Then** its dash column matches those lists and each field is
   on its own line.
4. **Given** a Hebrew string that contains a quote or a colon, **When** the
   line is written, **Then** the file stays UTF-8 and the string is quoted.

---

### User Story 3 - The live read supplies the new Screen 3 values (Priority: P1)

When the inventory is non-empty, the author runs the existing Screen 3
sanity test once. Failures are read as `ui` versus `golden` at a YAML path.
For the added or changed paths only, the golden block is updated to the
columns and values the reader returned for the filters that block already
declares. The suite and its assertion rules stay.

**Why this priority**: A Screen 3 extension is unverified until the same
test that guards the block has been run against the live screen.

**Independent Test**: The command is the one that test file already uses.
For the existing Hosen test that command is
`pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v`.
The test applies only the filters declared in that golden block. A mismatch
message keeps the form `<yaml path>: ui=... golden=...`.

**Acceptance Scenarios**:

1. **Given** the golden block declares filters, **When** the test runs,
   **Then** those are the only filters applied.
2. **Given** the block declares a drill-down or `view_mode`, **When** the
   reader runs, **Then** it performs that transition, including right-click
   then Show as a table when that is the declared transition, and returns to
   the report.
3. **Given** a failure under an added or changed path, **When** it is read,
   **Then** the path, the ui value, and the golden value are the evidence.
4. **Given** the live UI returns empty data, `NaN`, `Error`, or a broken
   layout where that block expects data, **When** the failure is diagnosed,
   **Then** the slice stops and reports a product bug. The golden file is
   not updated from that read.
5. **Given** the reader returns a row for that path, **When** the golden
   block is updated, **Then** it keeps the row identity key the test already
   uses and contains only columns and values that read returned.
6. **Given** a golden field is absent from the export and is not the row
   identity key, **When** the block is updated, **Then** that field is removed.
7. **Given** a visible column or a multi-line text field is dropped, shifted,
   or truncated, **When** the failure is diagnosed, **Then** the reader is
   fixed and the golden values are taken from the corrected read.
8. **Given** any edit in this slice, **When** the test module is reviewed,
   **Then** its assertion helpers and row-identity function are unchanged.

---

### User Story 4 - One re-run is the report (Priority: P2)

After a golden update (and a reader fix only when story 3 required one), the
author runs that same command once and reports the command, pass or fail,
and the YAML paths that were updated. An empty inventory reports that no
command ran and no path was updated.

**Why this priority**: The request stops after one confirmation run. Further
edits to chase a green result are out of scope.

**Independent Test**: When a diagnostic run happened, the second pytest
invocation uses the same file, marker, and verbosity. The report names that
command, the outcome, and each updated path. No third invocation is started.

**Acceptance Scenarios**:

1. **Given** the inventory was empty, **When** the result is reported,
   **Then** the report says no sanity command ran and no YAML path was updated.
2. **Given** the golden paths were updated from the live read, **When** the
   same sanity command runs again, **Then** that result is the reported result.
3. **Given** the second run fails on a path this slice was not allowed to
   change, **When** the result is reported, **Then** the failure is reported
   and the suite is not rewritten to hide it.

### Edge Cases

- The Screen 3 path list is empty. Stop before pytest. Do not borrow the
  authorities Screen 2 extension as a substitute.
- The reader raises before the walk, with an empty table or a header sample,
  and the block expects rows. That is a reader failure for the added block.
  Fix the reader so the visible columns and multi-line text come back, then
  copy golden values from the corrected read. Do not delete the golden block
  to avoid the error.
- The live UI shows `NaN`, `Error`, an empty table, or a broken layout where
  the block expects data. Stop and report a product bug. Do not store those
  states as golden values.
- The export returns the identity column under a header the mapper renames.
  The golden row keeps the identity key the test already uses. The mapper
  may keep that rename. It must not drop the column.
- A displayed score has a fractional part. Store it as a YAML float so the
  existing float check sees the fraction. A whole number stays an int. A
  non-numeric cell stays a string. Do not change `assert_value`.
- Extra UI rows and extra UI columns do not fail the current walk. Do not
  add assertions for them.
- An unchanged block fails the same run. Leave it. Report it if it still
  fails on the re-run.
- Do not round-trip the file through a YAML dumper. In-place edits keep the
  rest of the file's indent, quotes, and key order.
- Portal login, a missing report, or a spinner that never settles is an
  environment failure. Do not edit the golden file or the reader to skip it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The slice MUST start from `git diff` of the golden YAML files
  and MUST list every added or value-edited key path under a Screen 3 block
  before editing values. Filters, summary cards, main table rows, map states,
  and `view_mode` are in that list only when the diff shows them.
- **FR-002**: On an empty Screen 3 list the slice MUST stop. It MUST NOT edit
  a golden file, a page, or a test, and it MUST NOT start a sanity command.
- **FR-003**: The comparator MUST be the existing sanity test that loads the
  Screen 3 block containing those paths. This slice MUST NOT add an
  authorities Screen 3 test or reader.
- **FR-004**: A new key MUST be nested under the Screen 3 block that test
  already loads. It MUST NOT replace a sibling key of the same name. Each
  field MUST be its own key on its own line. Sequence items MUST use the
  same indent style as the existing lists in that block. The file MUST stay
  UTF-8, Hebrew characters MUST be preserved, and a string that contains a
  quote or a colon MUST be quoted.
- **FR-005**: When the inventory is non-empty, the live check MUST be that
  test's existing command, including its marker and verbosity, and MUST apply
  only the filters already declared in that golden block.
- **FR-006**: When that block declares a drill-down or `view_mode`, the
  reader the test already calls MUST execute that transition and return to
  the report. The test module MUST NOT grow a new transition.
- **FR-007**: A comparison failure MUST be read as `ui` versus `golden` at
  the YAML path the test already prints. Assertion helpers and the row
  identity function MUST NOT be changed to force a pass.
- **FR-008**: Empty data, `NaN`, `Error`, or a broken layout where the block
  expects data MUST stop the slice as a product bug. Those states MUST NOT
  be written into the golden file.
- **FR-009**: For added or changed paths only, and only after a usable read,
  the golden value MUST be the value the reader returns for those filters.
  The golden row MUST keep the identity key the test already uses and MUST
  contain only columns the corrected read returns.
- **FR-010**: A golden field the export does not return MUST be dropped,
  except the row identity key. If that identity key is missing from a visible
  table, the reader MUST be fixed rather than the key removed.
- **FR-011**: If the reader drops, shifts, or truncates a visible column or
  a multi-line text field for that block, the reader MUST be fixed first and
  the golden values MUST be taken from the corrected read. The fix MUST NOT
  add a hardcoded date, filter label, municipality name, column whitelist, or
  expected number in order to pass.
- **FR-012**: Unchanged golden blocks, authorities Screen 2 paths, `core/`,
  root `conftest.py`, and specs 054, 056, 057, and 058 MUST NOT be edited.
  The test module MUST NOT be rewritten.
- **FR-013**: After a golden update, the same sanity command MUST be run once.
  The report MUST include the command, pass or fail, and the YAML paths that
  were updated. An empty inventory MUST report that no command ran. The slice
  MUST NOT start a third run or a follow-up edit.

### Key Entities

- **Screen 3 extension**: The added or value-edited key paths under the
  Screen 3 block a sanity test already loads. Empty on 2026-12-07.
- **Loaded block**: The Screen 3 mapping that test already passes to its
  reader. For the existing Hosen test this is
  `hosen_dashboard.screen_3_geographic_investigation`.
- **Live read**: The dict from that screen's existing read method after the
  filters in the golden block. It is the source of values for the extension
  only, and only when it is not an empty, `NaN`, `Error`, or broken-layout
  result where data is expected.
- **Row identity**: The key the test already uses to match rows. On the
  existing Hosen Screen 3 test, `date` for chart points and `title` for
  category charts.
- **Comparison failure**: A message `<yaml path>: ui=... golden=...` from
  the existing walk.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: `core/portal` and `core/components` MUST NOT be edited. A reader
  fix stays on the domain page that already owns that Screen 3.
- **AC-002**: The test body MUST keep calling the open, filter, idle, and
  read methods it already calls. It MUST NOT grow locators.
- **AC-003**: Root `conftest.py` MUST NOT be edited and MUST NOT import a
  report page.
- **AC-004**: No new SQL client. This sanity block stays UI versus golden YAML.
- **AC-005**: No `sleep`, `wait_for_timeout`, or `networkidle` in a reader fix.
- **AC-006**: Dates, filter labels, municipality names, column names, and
  expected numbers MUST NOT be added as literals to force a pass. Section
  labels and identity keys that already exist on the page and in the test stay.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The diff inventory names only added or value-edited Screen 3
  paths. On the current tree that list is empty, and the authorities Screen 2
  keys are named as out of scope.
- **SC-002**: When the list is empty, no golden byte, page method, or test
  line changes, and pytest is not started.
- **SC-003**: When the list is non-empty, `yaml.safe_load` succeeds, new keys
  stay nested under the loaded Screen 3 block, and quoting keeps UTF-8 Hebrew
  strings that contain quotes or colons.
- **SC-004**: A non-empty slice runs the existing sanity command once as
  diagnosis and once as the report. The report states the command, pass or
  fail, and every YAML path whose value or columns changed.
- **SC-005**: Assertion helpers are unchanged. A product-bug read (`NaN`,
  `Error`, empty data, broken layout where data is expected) is reported and
  is not copied into the golden file.

## Assumptions

- Git checkout stays on `054-authorities-screen2-sanity`. Planning does not
  switch branches.
- Feature 058 owns the uncommitted authorities Screen 2 value reconciliation.
  This slice does not finish that work and does not revert it.
- "The golden block" means added or changed keys inside the Screen 3 block
  the matching test already loads, not the whole dashboard document and not
  `dashboard.screen_2_service_targets`.
- The examples `יקל"ר` and `אמ"ל` describe how to quote a string that
  contains a quotation mark. They are not values to insert and not filter
  labels to hardcode.
- `רשות` is an example of a row identity key. The key written into a golden
  row is the one the existing test already uses.
- The portal session for a non-empty inventory is the fixture that test
  already uses. This slice does not add a database client.

# Implementation Plan: Extended Golden Block Validation

**Branch**: `054-authorities-screen2-sanity` (git checkout stays; spec directory `058-extended-golden-blocks`) | **Date**: 2026-12-07 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/058-extended-golden-blocks/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/057-rp-test-descriptions`, which
already has a plan and forbids golden YAML edits. This command's input is a
new slice, so planning created `specs/058-extended-golden-blocks/` and
repointed `feature.json` here. Specs 054, 056, and 057 are not edited.
Planning does not switch the git checkout.

## Summary

Validate the uncommitted extension of `data/reshuyot/db_sanity.yaml`. Do not
rewrite the Screen 2 suite, and do not change assertion rules to obtain a pass.

`git diff` adds two keys under the block
`dashboard.screen_2_service_targets`: `final_grade_trend` (a mapping whose
only child is `data`) and `table_data` (a list). The last existing score line
only gains a trailing newline. That is not a value edit. The implementer
re-lists paths from the diff before editing. Anything outside that list stays.

The single loader for this path is `load_sanity_data` in
`tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`. The sanity
test is `test_authorities_screen2_matches_golden` (`-m sanity -v`). The reader
that returns the same keys is `AuthoritiesStatusPage.read_screen_2_metrics`.
Screen 1 loads the same file for a different block and is not this comparator.

The file already parses. `grade_trends` is null. Sibling `data` is still the
`{date, scores}` list. The new sequence dashes match the `service_targets`
list in that block, and each field is on its own line. The parse gate
re-checks that shape after any edit. Do not round-trip the file through a
YAML dumper.

Run the existing command once. It already applies `date`, then `filters`,
from that golden block and no other slicer. Read a failure as
`<yaml path>: ui=... golden=...`. For the added paths only, replace the golden
columns and values with what the reader returned. Keep the row identity key
the test already uses: `English_Date` on the final-grade series, `מחוז` on
district rows. Drop any other golden field the export does not return. If the
reader drops, shifts, or truncates a column that is visible for that block,
fix the reader on the page, then copy golden values from the corrected read.
Do not add dates, filter labels, column whitelists, or expected numbers to
force the compare.

Re-run the same command once. Report the command, pass or fail, and the YAML
paths that were updated. A failure on a block the diff did not change is
reported and left in place. No third run.

## Technical Context

**Language/Version**: Python 3.11. The golden file is PyYAML. The page is the existing Playwright page object.

**Primary Dependencies**: `pytest`, `PyYAML`, the existing `authorities_status_dashboard` fixture. No new package. No SQL client.

**Storage**: `data/reshuyot/db_sanity.yaml`, block `dashboard.screen_2_service_targets`. The page does not load the file. Unchanged blocks stay on disk as they are.

**Testing**:
- Parse gate: `yaml.safe_load` of `data/reshuyot/db_sanity.yaml` (see [quickstart.md](./quickstart.md)). No expected dates, district names, or scores in the assertion.
- Live diagnosis, then one confirmation:
  `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v`

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing sanity fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML under `data/reshuyot/`. Sanity test under `tests/sanity/authorities_status_dashboard/`.

**Performance Goals**: N/A. Two runs of the existing Screen 2 sanity test. No new waits.

**Constraints**:

- Do not rewrite `test_screen2_sanity.py`. Do not change `assert_value`, `_assert_tree`, `_assert_rows`, `_row_identity`, the marker, the fixture, the filter order, or the `ui=` / `golden=` text.
- Do not edit values outside the diff's added or value-edited paths. A failure on `title`, `date`, `filters`, `sector_profile`, `protection_data`, `service_targets`, `grade_trends`, or sibling `data` is out of scope.
- Do not hardcode dates, filter labels, column names, or expected numbers in order to pass. Identity keys and section labels that already exist stay.
- Apply only `date` and `filters` already in the golden block. The test already does this. Do not add a slicer.
- Keep `grade_trends: null` and the sibling `{date, scores}` list. Do not put a second `data` key beside them.
- Each field on its own line. Sequence indent matches `service_targets` in the same block. Edit in place. Do not dump the document.
- A reader fix is allowed only when the live read drops, shifts, or truncates a column that is visible for an added block. The fix lives on `pages/authorities_status/page.py`. Then set golden values from that corrected read.
- No `sleep`, `wait_for_timeout`, or `networkidle`.
- Do not edit `core/`, Screen 1, other dashboards, root `conftest.py`, or specs 054, 056, and 057.
- Do not switch git branches.
- One diagnostic pytest run and one confirmation run. Do not loop.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `data/reshuyot/db_sanity.yaml` | EDIT values only on diff paths | Match the corrected Screen 2 read for `final_grade_trend` and `table_data`. Keep identity keys and list indent. |
| `pages/authorities_status/page.py` | EDIT only if the reader drops, shifts, or truncates a visible column | Return the columns the visual actually shows. No new expected literals. |
| `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` | NONE | Loader, marker, filters, and assertion rules stay. |
| `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` | NONE | Same file, different block. |
| `core/` | NONE | |
| `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/` | NONE | Closed slices. |

The working tree already has the Screen 2 readers and the test's identity-key branches. This plan does not revert them and does not re-do feature 056's structure repair. `validation_step` wrappers already in the test stay.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. No Layer 0 edit. Login, catalog search, iframe wait, and last-refresh stay in `ReportShell`. A conditional reader fix stays on `AuthoritiesStatusPage`.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. Hebrew labels that already live on the page stay there. This slice does not add a column whitelist or a golden number to `core/` or to the test.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. The Screen 2 test module is not rewritten. Assertion helpers and public navigation methods stay. Fleet smoke is not a gate: Layer 0, Layer 2, and the fleet page are not edited. A reader-internal fix on the authorities page does not change the fleet navigation surface.
- **Page object discipline (IV)**: PASS. The test still drives the screen through `open_screen_2`, `select_screen_2_filter`, `wait_for_screen_2_idle`, `screen_2_section_visible`, and `read_screen_2_metrics`. No new locator in the test body.
- **Warehouse as source of truth (V)**: PASS for this sanity slice. Feature 054 established UI versus this golden file, with no SQL client. The live Screen 2 read is the source of the values written back into the added paths only. No measure, slicer, or query is added. Unchanged blocks are not refreshed.
- **Observability (VI)**: PASS. The test stays a normal pytest sanity test. CSV, screenshot, and trace hooks on the shared session stay. Failure text stays `<yaml path>: ui=... golden=...`.
- **Extract shared behavior only (VII)**: PASS. No new generic reader and no new helper under `tests/helpers/` or `core/components/`.

**Post-design re-check**: PASS. Phase 1 adds no `core/` surface, no assertion change, no SQL client, and no branch switch. The contract limits golden edits to the diff paths and limits a page edit to a visible-column defect. The second pytest run is the reported result even when it fails.

## Project Structure

### Documentation (this feature)

```text
specs/058-extended-golden-blocks/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── extended-golden-blocks.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
data/reshuyot/db_sanity.yaml
  # EDIT: values and columns on added or value-edited paths only
pages/authorities_status/page.py
  # EDIT only when the reader drops, shifts, or truncates a visible column
tests/sanity/authorities_status_dashboard/test_screen2_sanity.py
  # NOT rewritten. Existing loader and assertions stay
core/                               # NOT touched
tests/sanity/authorities_status_dashboard/test_screen1_sanity.py
                                    # NOT touched
```

**Structure Decision**: Keep the compare in the existing Screen 2 test. Update
the golden extension in place. Touch the page only when the live failure shows
the reader lost a visible column. Do not add a second loader or a second test.

## Complexity Tracking

No constitution violations require justification.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — diff inventory, the one loader, parse shape, how a failure becomes a golden edit or a reader fix.
- [data-model.md](./data-model.md) — loaded block, the two added entities, what may change in a value update.
- [contracts/extended-golden-blocks.md](./contracts/extended-golden-blocks.md) — parse gate, reader rule, golden update rule, the two pytest runs.
- [quickstart.md](./quickstart.md) — diff, parse, diagnostic run, one confirmation run, what to report.

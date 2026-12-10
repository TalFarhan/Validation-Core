# Implementation Plan: Screen 3 Golden Block Validation

**Branch**: `054-authorities-screen2-sanity` (git checkout stays; spec directory `059-screen3-golden-blocks`) | **Date**: 2026-12-07 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/059-screen3-golden-blocks/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/058-extended-golden-blocks`, which
already has a plan for the authorities Screen 2 extension. This command's
input is Screen 3, so planning created `specs/059-screen3-golden-blocks/` and
repointed `feature.json` here. Specs 054, 056, 057, and 058 are not edited.
Planning does not switch the git checkout.

## Summary

Validate only Screen 3 keys that `git diff` shows as added or value-edited.
Do not rewrite a sanity suite, and do not change assertion rules to obtain a
pass.

On 2026-12-07 that Screen 3 list is empty. The only dirty golden file is
`data/reshuyot/db_sanity.yaml`, and its additions sit under
`dashboard.screen_2_service_targets` (`final_grade_trend`, `table_data`).
Those paths belong to feature 058. `data/hosen/db_sanity.yaml` and
`data/hasbara/db_sanity.yaml` have no uncommitted edits. Hosen is the only
report that already has one Screen 3 loader, one Screen 3 sanity test, and
one Screen 3 reader. Its golden block is unchanged, so this slice does not
refresh it.

The implementer re-lists paths from the diff before editing. An empty list
stops the slice: no golden edit, no page edit, no test edit, and no pytest
run. A later non-empty list is handled by the test that already loads that
block. New keys stay nested under that block, one field per line, in the
list indent that block already uses, UTF-8, with quotes around strings that
contain a quote or a colon. The live command is the one that test already
uses. It applies only the filters declared in the same golden block. A
declared drill-down or `view_mode` stays inside the reader the test already
calls, including a return to the report after Show as a table.

A usable live read is the source of the new values. Empty data, `NaN`,
`Error`, or a broken layout where the block expects data stops the slice as
a product bug. Otherwise the golden block keeps the row identity key the
test already uses and drops every other field the reader does not return.
A visible column or multi-line text field that the reader drops, shifts, or
truncates is fixed on the domain page first. Golden values then come from
that corrected read. Do not hardcode a date, a filter label, a municipality
name, a column name, or an expected number.

Re-run the same command once when a diagnostic run happened. Report the
command, pass or fail, and the YAML paths that were updated. An empty
inventory reports that no command ran. No third run.

## Technical Context

**Language/Version**: Python 3.11. Golden files are PyYAML. Pages are the existing Playwright page objects.

**Primary Dependencies**: `pytest`, `PyYAML`, the fixture the existing Screen 3 test already uses. No new package. No SQL client.

**Storage**: The golden file whose Screen 3 block the diff actually changes. On 2026-12-07 no file qualifies. The unchanged Hosen block is `hosen_dashboard.screen_3_geographic_investigation` in `data/hosen/db_sanity.yaml`. The page does not load the file.

**Testing**:
- Inventory gate: `git diff` of `data/reshuyot/db_sanity.yaml`, `data/hosen/db_sanity.yaml`, and `data/hasbara/db_sanity.yaml`. An empty Screen 3 list ends the slice.
- Parse gate, only after a Screen 3 edit: `yaml.safe_load` of that file (see [quickstart.md](./quickstart.md)). No expected dates, municipality names, or scores in the assertion.
- Live diagnosis, then one confirmation, only when the inventory is non-empty. For the existing Hosen test the command is `pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v`.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing sanity fixture. The portal is not opened while the Screen 3 inventory is empty.

**Project Type**: Internal validation framework. Domain pages under `pages/<report>/`. Golden YAML under `data/<report>/`. Sanity tests under `tests/sanity/<report>_dashboard/`.

**Performance Goals**: N/A. Zero portal runs while the Screen 3 inventory is empty. At most two runs of the existing Screen 3 sanity test when it is not. No new waits.

**Constraints**:

- Re-diff before any edit. Scope is added or value-edited keys under a Screen 3 block only. A newline-only change on an existing scalar is not a value edit.
- The current authorities diff (`final_grade_trend`, `table_data`) is Screen 2. Leave it to feature 058.
- Do not add `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` or `read_screen_3_metrics` on `AuthoritiesStatusPage`. Authorities has no Screen 3 block for those to load.
- Do not rewrite the Hosen or Hasbara Screen 3 tests. Do not change their assertion helpers, row identity, marker, fixture, filter order, or the `ui=` / `golden=` text.
- Do not hardcode dates, filter labels, municipality names, column names, or expected numbers in order to pass. Identity keys and section labels that already exist stay.
- Apply only filters already declared in the same golden block. The existing test already does this. Do not add a slicer.
- Each field on its own line. Sequence indent matches the lists already in that block. Edit in place. Do not dump the document. Keep UTF-8 and Hebrew. Quote a string that contains a quote or a colon.
- A `view_mode` or right-click Show-as-a-table transition runs only when that block already declares it, inside the reader the test already calls, and the reader returns to the report. Do not add a `view_mode` key so the transition will run.
- Empty data, `NaN`, `Error`, or a broken layout where the block expects data is a product bug. Stop. Do not copy it into the golden file.
- A reader fix is allowed only when the live read drops, shifts, or truncates a visible column or a multi-line text field for an added Screen 3 block. The fix lives on that report's domain page. Then set golden values from that corrected read.
- No `sleep`, `wait_for_timeout`, or `networkidle`.
- Do not edit `core/`, root `conftest.py`, or specs 054, 056, 057, and 058.
- Do not switch git branches.
- One diagnostic pytest run and one confirmation run, and only after the inventory is non-empty. Do not loop.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `data/hosen/db_sanity.yaml` | NONE while its Screen 3 block is absent from the diff | Existing `screen_3_geographic_investigation` stays. |
| `data/hasbara/db_sanity.yaml` | NONE while its Screen 3 block is absent from the diff | Existing `screen_3_satisfaction_feedback` stays. |
| `data/reshuyot/db_sanity.yaml` | NONE in this slice | Screen 2 additions stay with feature 058. |
| `pages/hosen_status/page.py` | EDIT only if a future Screen 3 diff shows the reader dropped, shifted, or truncated a visible column or multi-line field | Return what the visual shows. No new expected literals. |
| `pages/public_inquiries/page.py` | EDIT only under the same rule, and only if the diff is the Hasbara Screen 3 block | Same rule. |
| `pages/authorities_status/page.py` | NONE | No Screen 3 reader is added. |
| `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` | NONE | Loader, marker, filters, and assertion rules stay. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py` | NONE | Hasbara Screen 3 tests stay. |
| `core/` | NONE | |
| `specs/054-authorities-screen2-sanity/`, `specs/056-screen2-yaml-coverage/`, `specs/057-rp-test-descriptions/`, `specs/058-extended-golden-blocks/` | NONE | Closed or separately owned slices. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. No Layer 0 edit. Login, catalog search, iframe wait, and last-refresh stay in `ReportShell`. A conditional reader fix stays on the domain page that already owns that Screen 3.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. Hebrew labels that already live on a domain page stay there. This slice does not add a column whitelist or a golden number to `core/` or to a test.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. No Screen 3 test module is rewritten, and no authorities Screen 3 test is created. Assertion helpers and public navigation methods stay. Fleet smoke is not a gate: Layer 0, Layer 2, and the fleet page are not edited.
- **Page object discipline (IV)**: PASS. A test still drives the screen through the open, filter, idle, and read methods it already calls. No new locator in a test body.
- **Warehouse as source of truth (V)**: PASS for this sanity slice. The existing Screen 3 tests compare UI to golden YAML, with no SQL client. The live read is the source of values for added Screen 3 paths only, and only when that read is usable. An empty inventory refreshes nothing. Unchanged blocks are not refreshed.
- **Observability (VI)**: PASS. An existing test stays a normal pytest sanity test. CSV, screenshot, and trace hooks on the shared session stay. Failure text stays `<yaml path>: ui=... golden=...`.
- **Extract shared behavior only (VII)**: PASS. No new generic reader and no new helper under `tests/helpers/` or `core/components/`.

**Post-design re-check**: PASS. Phase 1 adds no `core/` surface, no assertion change, no SQL client, no new test module, and no branch switch. The contract refuses a golden edit while the Screen 3 diff is empty, and it refuses to store `NaN`, `Error`, empty data, or a broken layout as a golden value. A page edit is limited to a visible-column or multi-line defect on a path the diff added. The second pytest run, when one is allowed, is the reported result even when it fails.

## Project Structure

### Documentation (this feature)

```text
specs/059-screen3-golden-blocks/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── screen3-golden-blocks.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
data/hosen/db_sanity.yaml
  # EDIT only if git diff adds or changes keys under screen_3_geographic_investigation
data/hasbara/db_sanity.yaml
  # EDIT only if git diff adds or changes keys under screen_3_satisfaction_feedback
data/reshuyot/db_sanity.yaml
  # NOT touched by this slice
pages/hosen_status/page.py
  # EDIT only when a Screen 3 diff shows a dropped, shifted, or truncated column or multi-line field
pages/authorities_status/page.py
  # NOT touched. No Screen 3 reader is added
tests/sanity/hosen_status_dashboard/test_screen3_sanity.py
  # NOT rewritten
core/                               # NOT touched
```

**Structure Decision**: Keep the compare in the Screen 3 test that already
loads the changed block. On the current tree no such change exists, so the
slice stops. Do not add a second loader or a second test to manufacture a
Screen 3 scope from the authorities Screen 2 extension.

## Complexity Tracking

No constitution violations require justification.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — the empty Screen 3 inventory, the one existing Hosen comparator, why the authorities diff is out of scope, and how a later diff becomes a golden edit or a reader fix.
- [data-model.md](./data-model.md) — the loaded Hosen Screen 3 block as it exists today, and what a later value update is allowed to change.
- [contracts/screen3-golden-blocks.md](./contracts/screen3-golden-blocks.md) — inventory gate, parse rule, reader rule, product-bug stop, the two pytest runs.
- [quickstart.md](./quickstart.md) — diff, stop when empty, otherwise parse, diagnostic run, one confirmation run, what to report.

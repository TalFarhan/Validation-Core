# Implementation Plan: Mass Events Dashboard YAML Sanity

**Branch**: `main` (spec directory `082-mass-events-yaml-sanity`; git checkout stays put) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/082-mass-events-yaml-sanity/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`. Live dashboard execution belongs to `/speckit-implement`.

`.specify/feature.json` was pinned to `specs/081-marsal-row-pair-read`.
That slice is the Marsal category-row reader and already has a plan.
This command's input is the Mass Events golden file
`data/mass_events/dashboard_mass_events.yaml`, so planning created
`specs/082-mass-events-yaml-sanity/` and repointed `feature.json` here.
Spec 081 is not edited. Planning does not switch the git checkout.

## Summary

Add YAML sanity coverage for תמ"צ אירועים המוניים. The golden source is
`data/mass_events/dashboard_mass_events.yaml` under `dashboard`. The file
already loads. Snapshot mode compares painted values to present leaves.
Derived rules (category sums, filter membership, participant range,
chronology) run on the UI reading. Hidden rows, tooltip suffixes, and
slicer values the YAML does not list stay coverage gaps.

`MassEventsPage` already subclasses `ReportShell`, searches
`תמ"צ אירועים המוניים`, and bypasses ArcGIS secondary auth. The module
does not import today: `self.url` sits at column 0, so Python raises
`IndentationError`. Implementation restores that indent, then adds
screen open, filter apply, idle wait, and readers. The smoke test stays
`verify_freshness()`.

The new suite is `tests/sanity/mass_events_dashboard/`. The comparer
lives next to the tests. There is no SQL client and no new engine under
`tests/helpers/`. `core/` stays unchanged.

## Technical Context

**Language/Version**: Python 3.11+ (repo venv is 3.14). Golden file is PyYAML.

**Primary Dependencies**: `pytest`, `PyYAML`, Playwright through
`bind_dashboard(MassEventsPage)`. Layer 2 `Slicer` for dropdown filters.
Layer 2 `KPI` for summary counts. Layer 2 `VisualTable` when a status
table must be read as rows. No new package. No SQL client.

**Storage**: Existing golden file
`data/mass_events/dashboard_mass_events.yaml`, key `dashboard`. The page
does not load the file. The helper does. The file is not edited.

**Testing**:

- Gate: `pytest tests/sanity/mass_events_dashboard/ -m sanity -v`
- Marker `sanity`.
- `tests/ui/mass_events_dashboard/test_dashboard_smoke.py` is not part of
  this gate and is not edited.
- Fleet smoke is not a gate. The planned path does not change `core/`.

**Target Platform**: Windows workstation (PowerShell), Chromium against
the organizational Power BI portal through the existing sanity fixture.
ArcGIS secondary auth uses `pages/secondary_auth.py`.

**Project Type**: Internal validation framework. Domain page
`pages/mass_events/page.py`. Golden YAML `data/mass_events/`. Sanity
tests `tests/sanity/mass_events_dashboard/`.

**Performance Goals**: N/A. One catalog open, two screen opens, date plus
filters on each screen, one read per screen. Spinner wait after
navigation and after each selection. No new fixed delays.

**Constraints**:

- Do not edit golden leaves. A mismatch fails. It does not rewrite YAML.
- Do not copy golden numbers or Hebrew strings from the file into the
  test body. Pass the loaded block in.
- Apply `date` first, then `filters` in YAML key order. A list is one
  selection per item. A later selection does not clear an earlier one.
- `title` locates a screen. Compared data are date, filters, KPIs,
  category labels and descriptions, counts, visible row count, listed
  rows, notice, and legend text.
- `null` is skipped. A golden string ending in `...` matches a painted
  prefix.
- Screen 1 `count: 90` and `visible_rows_count: 7` are both compared.
  The 83 unlisted rows are not invented.
- Screen 2 `start_time` / `end_time` are compared as painted. Chronology
  `start <= end` is a separate derived check and a classified finding
  when it fails.
- Catalog search keeps the existing term `תמ"צ אירועים המוניים` (`צ`,
  U+05E6). The YAML title uses `ץ` (U+05E5). The painted heading is
  compared to the YAML title after the report is open.
- Filter accessible names are absent from the YAML. The domain page maps
  each YAML key to the live control name.
- After navigation and after every date or filter selection, wait until
  no visible spinner remains. No `sleep`, no `wait_for_timeout`, no
  `networkidle`.
- Do not edit `core/`, other dashboards, or the smoke suite. Do not
  switch branches.
- `/speckit-plan` does not run the live suite. Unexecuted live checks
  stay unexecuted until implement.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/mass_events/page.py` | EDIT | Restore `__init__` indent. Add screen open, filters, idle, readers. |
| `data/mass_events/dashboard_mass_events.yaml` | NONE | Golden snapshot. Already loads. |
| `tests/sanity/mass_events_dashboard/` | NEW | Fixture, comparer, Screen 1 test, Screen 2 test. |
| `docs/COVERAGE_CATALOG.md` | EDIT | One new section. Existing rows stay. |
| `tests/ui/mass_events_dashboard/` | NONE | Freshness smoke stays. |
| `core/` | NONE | |
| `tests/helpers/` | NONE | No new engine and no SQL client. |
| `specs/081-marsal-row-pair-read/` | NONE | |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `MassEventsPage` already subclasses
  `ReportShell`. Login, catalog search, iframe wait, last-refresh, and
  ArcGIS bypass stay on the existing surface. New behavior is screen
  open, filters, and visual reading on the domain page.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. Titles, notice,
  legend labels, and filter values stay in the YAML and are passed into
  the page. Filter accessible names discovered on the live report stay
  on `pages/mass_events/page.py`. `core/` does not load the YAML. Root
  `conftest.py` does not import `MassEventsPage`.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS.
  `navigate` and `verify_freshness` keep their contracts. The smoke
  module is not edited. New methods are additive. Fleet smoke is
  required only if Layer 2 changes. The planned path does not change
  Layer 2.
- **Page object discipline (IV)**: PASS. Tests call page methods.
  Locators stay on `MassEventsPage`. The helper compares and does not
  locate.
- **Warehouse as source of truth (V)**: PASS for this slice. The
  contract matches the other YAML sanity suites: UI versus a golden
  file under `data/<report>/`. No business SQL is added to Layer 0. A
  warehouse client for Mass Events is out of scope.
- **Observability (VI)**: PASS. Tests are normal pytest sanity tests.
  `validation_step` wraps open, apply, read, and compare. CSV,
  screenshot, and trace hooks stay. Failure text is
  `<yaml path>: ui=... golden=...` or the Hebrew missing-anchor
  sentence.
- **Extract shared behavior only (VII)**: PASS. Readers stay on
  `MassEventsPage` because the two screens, status tables, and map
  legend are this report. `tests/helpers/` does not gain a Mass Events
  module.

**Post-design re-check**: PASS. The design restores one indent, adds
domain methods, one suite package, and one catalog section. It does not
edit `core/`, the smoke test, spec 081, or any other dashboard. Golden
numbers stay in the YAML.

## Project Structure

### Documentation (this feature)

```text
specs/082-mass-events-yaml-sanity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── mass-events-yaml-sanity.md
│   └── test-matrix.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
data/mass_events/dashboard_mass_events.yaml
  # NONE: golden snapshot, already loads
pages/mass_events/page.py
  # EDIT: restore indent; open_screen, apply_screen_filters,
  # wait_for_screen_idle, read_screen, read_notice, read_map_legend
tests/sanity/mass_events_dashboard/conftest.py
  # NEW: bind_dashboard(MassEventsPage)
tests/sanity/mass_events_dashboard/yaml_screen.py
  # NEW: load dashboard, compare, derived rules
tests/sanity/mass_events_dashboard/test_screen1_sanity.py
  # NEW: Screen 1 snapshot + derived rules
tests/sanity/mass_events_dashboard/test_screen2_sanity.py
  # NEW: Screen 2 snapshot + derived rules
docs/COVERAGE_CATALOG.md
  # EDIT: new section, existing rows unchanged
tests/ui/mass_events_dashboard/          # NOT touched
core/                                    # NOT touched
```

**Structure Decision**: One suite-local helper and two thin screen
tests, matching hosen/authorities multi-screen sanity without importing
those helpers. Schema and comparison stay next to the tests. The page
directory stays `pages/mass_events`.

## Complexity Tracking

No constitution violations require justification.

The reader is two screen methods plus dashboard-level notice and legend
reads because the YAML has two screens and a shared legend. It does not
move report labels into `core/` or `tests/helpers/`.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — why this slice is 082, the page import
  failure, title letter mismatch, snapshot rules, and dispatch.
- [data-model.md](./data-model.md) — the `dashboard` shape and the dicts
  the readers return.
- [contracts/mass-events-yaml-sanity.md](./contracts/mass-events-yaml-sanity.md)
  — page methods, the walk, anchors, and the golden-edit rule.
- [contracts/test-matrix.md](./contracts/test-matrix.md) — derived test
  IDs from the YAML. Live Actual/Status stay unexecuted in this phase.
- [quickstart.md](./quickstart.md) — files to touch and the pytest
  command.

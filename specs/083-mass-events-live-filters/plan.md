# Implementation Plan: Mass Events Live Filter Sanity

**Branch**: `test/mass-events` (spec directory `083-mass-events-live-filters`; git checkout stays put) | **Date**: 2026-12-27 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/083-mass-events-live-filters/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`. Live dashboard execution belongs to `/speckit-implement`.

`.specify/feature.json` was pinned to `specs/082-mass-events-yaml-sanity`.
That slice is the Mass Events snapshot suite and already has a plan.
This command's input is a live-filter repair: calendar date selection,
Eilat apply, and removal of hardcoded live counts. Planning created
`specs/083-mass-events-live-filters/` and repointed `feature.json` here.
Spec 082 is not edited. Planning does not switch the git checkout.

## Summary

Repair the Mass Events sanity filters so the default run uses the
dashboard's current start date, selects a named day through the ArcGIS
calendar when a check needs that day, and proves that `אילת` is applied
before counts are read. Replace snapshot numbers in
`data/mass_events/dashboard_mass_events.yaml` with static configuration.
Keep required keys so the page and helper do not raise `KeyError`.
Assert filter effect, card consistency, and visible-row membership from
the live UI. There is no SQL client and no dashboard UI edit.

`apply_screen_filters` currently calls `_select_dropdown("date", "23.12.2026 ומעלה")`.
The calendar paints day cells such as `יום רביעי, 23 בדצמבר 2026`, and
the open dashboard shows today's default, for example
`27.12.2026 ומעלה`. The dropdown exact-string search cannot select that
control.

## Technical Context

**Language/Version**: Python 3.11+ (repo venv is 3.14). Configuration file is PyYAML.

**Primary Dependencies**: `pytest`, `PyYAML`, Playwright through
`bind_dashboard(MassEventsPage)`. Existing Mass Events readers for
filters, indicator cards, and grid rows. No new package. No SQL client.

**Storage**: `data/mass_events/dashboard_mass_events.yaml`, key
`dashboard`. The page does not load the file. The helper does. Live
counts leave the compared contract. Required keys stay.

**Testing**:

- Gate: `pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py tests/sanity/mass_events_dashboard/test_screen2_sanity.py -m sanity -v`
- Marker `sanity`.
- `tests/ui/mass_events_dashboard/test_dashboard_smoke.py` is not part of
  this gate and is not edited.
- Fleet smoke is not a gate. The planned path does not change `core/`.

**Target Platform**: Windows workstation (PowerShell), Chromium against
the organizational portal through the existing sanity fixture.
ArcGIS secondary auth uses `pages/secondary_auth.py`.

**Project Type**: Internal validation framework. Domain page
`pages/mass_events/page.py`. Configuration YAML `data/mass_events/`.
Sanity tests `tests/sanity/mass_events_dashboard/`.

**Performance Goals**: One catalog open, two screen opens, one
unfiltered read, one Eilat apply, one filtered read, and one optional
earlier-date read per screen. Spinner wait after navigation and after
each selection. No new fixed delays.

**Constraints**:

- Do not add a DB connection, mock the live test, or modify dashboard
  UI code.
- Default date is the dashboard's current start date. Do not force
  `23.12.2026 ומעלה` on the daily run.
- A specific day is selected only through the calendar, including month
  navigation, and only when a check names that day.
- After date selection and after Eilat, wait until idle, then confirm
  the painted date and `guidance_area`.
- Keep YAML keys the reader indexes: screen `title`, `date`, `filters`,
  `summary` keys, status `label` / `description`, and
  `visible_rows_count` when the reader should return that count.
- Live numbers become `null` or leave the compared set. `null` is
  skipped by exact compare.
- Snapshot activity and event rows are not expected identities.
- `yaml_screen.py` is in scope even though the request named the two
  test files: it is the comparer that still reads those YAML numbers.
- Do not edit `core/`, other dashboards, the smoke suite, or spec 082.
- Leave the known gaps untouched: title `תמ"ץ`/`תמ"צ`, `אלי"ן`/`איל"ן`,
  missing space in `"פעילות מלאה /שגרה"`, reversed start/end times, map
  legend colors, and the smoke test.
- `/speckit-plan` does not run the live suite.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/mass_events/page.py` | EDIT | Calendar date select; default current date; split date / Eilat apply; idle wait. |
| `data/mass_events/dashboard_mass_events.yaml` | EDIT | Keep static keys. Null or drop live counts and snapshot rows. |
| `tests/sanity/mass_events_dashboard/yaml_screen.py` | EDIT | Skip null live leaves. Add consistency and filter-effect rules. |
| `tests/sanity/mass_events_dashboard/test_screen1_sanity.py` | EDIT | Unfiltered read, Eilat apply, live assertions. |
| `tests/sanity/mass_events_dashboard/test_screen2_sanity.py` | EDIT | Same flow for events. |
| `docs/COVERAGE_CATALOG.md` | EDIT | Mass Events section describes live checks. |
| `tests/ui/mass_events_dashboard/` | NONE | Freshness smoke stays. |
| `core/` | NONE | |
| `db/` | NONE | No SQL client. |
| `specs/082-mass-events-yaml-sanity/` | NONE | Snapshot slice stays. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `MassEventsPage` already subclasses
  `ReportShell`. Calendar locators stay on the domain page. Login,
  catalog search, iframe wait, and ArcGIS bypass stay on the existing
  surface.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. Hebrew calendar
  month names and the date-control accessible name stay on
  `pages/mass_events/page.py`. `core/` does not load the YAML. Root
  `conftest.py` does not import `MassEventsPage`.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS.
  `navigate` and `verify_freshness` keep their contracts. The smoke
  module is not edited. Mass Events sanity tests are updated in the
  same change as the page and YAML. Fleet smoke is required only if
  Layer 2 changes. The planned path does not change Layer 2.
- **Page object discipline (IV)**: PASS. Tests call page methods.
  Locators stay on `MassEventsPage`. The helper compares and does not
  locate.
- **Warehouse as source of truth (V)**: PASS for this slice. The user
  required YAML/UI-only tests with no DB. Principle V still holds:
  Layer 0 gains no business SQL, and no unused warehouse client is
  added. Live truth is the painted UI plus static YAML configuration.
- **Observability (VI)**: PASS. Tests stay normal pytest sanity tests.
  `validation_step` wraps open, date, unfiltered read, Eilat apply,
  filtered read, and compare. CSV, screenshot, and trace hooks stay.
- **Extract shared behavior only (VII)**: PASS. The ArcGIS calendar is
  this report's control. It does not move into `core/` or
  `tests/helpers/`.

**Post-design re-check**: PASS. The design edits the Mass Events page,
YAML, helper, two screen tests, and the catalog section. It does not
edit `core/`, the smoke test, spec 082, or any other dashboard.

## Project Structure

### Documentation (this feature)

```text
specs/083-mass-events-live-filters/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── mass-events-live-filters.md
│   └── test-matrix.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
data/mass_events/dashboard_mass_events.yaml
  # EDIT: static configuration; live counts null or removed
pages/mass_events/page.py
  # EDIT: calendar date, default current date, Eilat apply + idle
tests/sanity/mass_events_dashboard/yaml_screen.py
  # EDIT: skip null live leaves; consistency and filter-effect rules
tests/sanity/mass_events_dashboard/test_screen1_sanity.py
  # EDIT: unfiltered / filtered Screen 1 flow
tests/sanity/mass_events_dashboard/test_screen2_sanity.py
  # EDIT: unfiltered / filtered Screen 2 flow
docs/COVERAGE_CATALOG.md
  # EDIT: Mass Events section, existing rows stay
tests/ui/mass_events_dashboard/          # NOT touched
core/                                    # NOT touched
db/                                      # NOT touched
specs/082-mass-events-yaml-sanity/       # NOT touched
```

**Structure Decision**: Keep the existing Mass Events suite package.
Change the page date path, the YAML contract, the helper rules, and
the two screen tests. Do not add a helper under `tests/helpers/`.

## Complexity Tracking

No constitution violations require justification.

The calendar mapper stays on `MassEventsPage` because the control is
this ArcGIS dashboard, not a shared Power BI slicer.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — why this slice is 083, calendar
  mapping, YAML key retention, live assertion rules, and dispatch.
- [data-model.md](./data-model.md) — remaining YAML shape and the
  unfiltered / filtered readings.
- [contracts/mass-events-live-filters.md](./contracts/mass-events-live-filters.md)
  — page methods, YAML edit rule, and assertion contract.
- [contracts/test-matrix.md](./contracts/test-matrix.md) — derived test
  IDs. Live Actual/Status stay unexecuted in this phase.
- [quickstart.md](./quickstart.md) — files to touch and the pytest
  command.

# Quickstart: Mass Events Live Filter Sanity

**Date**: 2026-12-27 | **Branch**: `test/mass-events` (checkout stays)

## What this slice changes

The Mass Events sanity tests keep the dashboard's current start date,
select a named day through the ArcGIS calendar when needed, prove that
`אילת` is applied, and assert live consistency. They no longer compare
the UI to hardcoded counts such as `90`, `7`, or one Eilat event.

## Files

Touch:

- `pages/mass_events/page.py` — calendar date selection; default
  current date; Eilat apply and idle wait.
- `data/mass_events/dashboard_mass_events.yaml` — keep required keys
  and static configuration; null or drop live counts and snapshot
  rows.
- `tests/sanity/mass_events_dashboard/yaml_screen.py` — skip `null`
  live leaves; add consistency and filter-effect rules.
- `tests/sanity/mass_events_dashboard/test_screen1_sanity.py`
- `tests/sanity/mass_events_dashboard/test_screen2_sanity.py`
- `docs/COVERAGE_CATALOG.md` — Mass Events section. Existing rows
  stay.

Leave:

- `tests/ui/mass_events_dashboard/`
- `core/`
- `db/`
- `specs/082-mass-events-yaml-sanity/`
- every other dashboard
- known gaps: title letter, `אלי"ן`/`איל"ן`, Screen 2 label space,
  reversed times, legend colors, smoke test

## Preconditions

- Windows workstation; Chromium driven by `bind_dashboard`.
- Portal credentials already used by the Mass Events smoke suite.
- ArcGIS secondary-auth helper already used by that suite.
- Repo venv Python with pytest, PyYAML, and Playwright.
- Do not switch git branches.

## Check the YAML keys

```powershell
.\.venv\Scripts\python.exe -c "import yaml, pathlib; d=yaml.safe_load(pathlib.Path('data/mass_events/dashboard_mass_events.yaml').read_text(encoding='utf-8'))['dashboard']; s1=d['screen_1_nature_center_activities']; s2=d['screen_2_mass_events']; assert set(d)>={'title','notice','screen_1_nature_center_activities','screen_2_mass_events','map_legend'}; assert 'title' in s1 and 'date' in s1 and 'filters' in s1 and 'total_planned_activities' in s1['summary'] and 'visible_rows_count' in s1['activities_status']['full_activity']; assert 'planned_events' in s2['summary']; print('keys ok')"
```

This confirms the reader keys survived. Live numbers must not be the
pass condition.

## Check the page import

```powershell
.\.venv\Scripts\python.exe -c "from pages.mass_events.page import MassEventsPage; print(MassEventsPage.DASHBOARD_SEARCH_TERM)"
```

## Run

From the repo root, after implement:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/mass_events_dashboard/test_screen1_sanity.py tests/sanity/mass_events_dashboard/test_screen2_sanity.py -m sanity -v
```

Pass means both screens opened, the current start date was kept or an
explicit calendar day was selected, `אילת` was applied, the screen
idled, and the live consistency rules held.

The implement report includes:

1. Changes in the page, YAML, and tests.
2. The displayed date, plus unfiltered and filtered counts and the
   visible row count.
3. Which checks passed, and which known gaps remain open.

## Smoke

Do not run the smoke file as a substitute for the gate:

`tests/ui/mass_events_dashboard/test_dashboard_smoke.py`

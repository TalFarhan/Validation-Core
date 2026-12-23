# Quickstart: Mass Events Dashboard YAML Sanity

**Date**: 2026-12-23 | **Branch**: `main` (checkout stays)

## What this slice adds

Sanity tests that open תמ"צ אירועים המוניים, open each YAML screen,
apply that screen's date and filters, and compare the reading to
`data/mass_events/dashboard_mass_events.yaml`. The freshness smoke test
is not part of the slice.

## Files

Touch:

- `pages/mass_events/page.py` — restore `__init__` indent; add screen
  open, filters, idle, readers.
- `tests/sanity/mass_events_dashboard/conftest.py` —
  `bind_dashboard(MassEventsPage)`.
- `tests/sanity/mass_events_dashboard/yaml_screen.py` — load and compare.
- `tests/sanity/mass_events_dashboard/test_screen1_sanity.py`
- `tests/sanity/mass_events_dashboard/test_screen2_sanity.py`
- `tests/sanity/mass_events_dashboard/__init__.py`
- `docs/COVERAGE_CATALOG.md` — one new section. Existing rows stay.

Leave:

- `data/mass_events/dashboard_mass_events.yaml`
- `tests/ui/mass_events_dashboard/`
- `core/`
- every other dashboard and `specs/081-marsal-row-pair-read/`

## Preconditions

- Windows workstation; Chromium driven by `bind_dashboard`.
- Portal credentials already used by the Mass Events smoke suite.
- ArcGIS secondary-auth helper already used by that suite.
- Repo venv Python with pytest, PyYAML, and Playwright.
- Do not switch git branches.

## Check the golden file

```powershell
.\.venv\Scripts\python.exe -c "import yaml, pathlib; d=yaml.safe_load(pathlib.Path('data/mass_events/dashboard_mass_events.yaml').read_text(encoding='utf-8')); print(sorted(d['dashboard']))"
```

This prints the five dashboard keys. The file is not edited.

## Check the page import

Before the indent repair:

```powershell
.\.venv\Scripts\python.exe -c "import ast, pathlib; ast.parse(pathlib.Path('pages/mass_events/page.py').read_text(encoding='utf-8'))"
```

This raises `IndentationError`. After the repair, the same command
succeeds.

## Run

From the repo root, after implement:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/mass_events_dashboard/ -m sanity -v
```

Pass means both screens opened, YAML date and filters were applied,
spinners cleared, and every compared leaf matched. Hidden Screen 1
rows stay a coverage gap. The Screen 2 time inversion is recorded as a
derived finding if the painted times still match the YAML.

A mismatch raises `<yaml path>: ui=... golden=...` and does not change
the YAML.

## Smoke

Do not run the smoke file as a substitute for the gate:

`tests/ui/mass_events_dashboard/test_dashboard_smoke.py`

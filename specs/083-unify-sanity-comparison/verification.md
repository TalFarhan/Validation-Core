# Verification: Unify Text Normalization and YAML Sanity Comparison

## T001–T002: Setup and Collection

- Branch: `083-unify-sanity-comparison`.
- Pre-existing uncommitted paths are recorded in `result/083-baseline/initial-status.txt`. The indentation changes in `pages/mass_events/page.py` and `pages/maya_system/page.py` are unrelated and preserved.
- `.\venv\Scripts\python.exe -m pytest --collect-only -q` exited with code 2. `tests/sanity/rescue_capabilities_dashboard/conftest.py` defines `pytest_plugins`, which pytest rejects in a non-top-level conftest when the directory is collected as part of the full suite.
- Collection succeeded in two separate runs:
  - `.\venv\Scripts\python.exe -m pytest --ignore=tests/sanity/rescue_capabilities_dashboard --collect-only -o addopts= -q`: 336 tests.
  - `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard --collect-only -o addopts= -q`: 6 tests.
- The 342 collected node IDs are saved in `result/083-baseline/collected.txt`. No code or test was changed to collect them.

## T003–T005: Baseline and Original Source

- `result/runs/20261226_232520`: `.\venv\Scripts\python.exe -m pytest --ignore=tests/sanity/rescue_capabilities_dashboard`
- `result/runs/20261227_081534`: `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard`
- Saved to `baseline.json`. All 342 collected node IDs have exactly one result: 266 passed, 13 failed, 7 skipped, and 56 errors.
- All four Hosen sanity tests errored during setup because the portal hostname could not be resolved (`net::ERR_NAME_NOT_RESOLVED`).
- Concurrent work for `specs/084-fail-page-reader-errors` began changing the workspace around 07:47 on 2026-12-27. Later results, including the separate rescue run, may reflect those changes.
- The original Python source from `core/`, `pages/`, `tests/`, `db/`, and `reports/` (161 files), including uncommitted changes, is preserved in `result/083-original/`.

## Pilot Review

Pending.

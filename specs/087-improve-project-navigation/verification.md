# Verification: Improve Project Navigation

## Initial state

- Date: 2026-12-28
- Branch: `087-improve-project-navigation`
- Commit: `967239e`
- Git status after the Stage 4 commit: clean.
- Root `conftest.py`: 660 lines. The final limit is 330 lines.

## Test baseline

The combined Stage 4 results for commit `967239e` are the baseline for this feature. Individual results are in [baseline.json](baseline.json), and the aggregate JUnit report is in `result/087-navigation/baseline.xml`.

| Result | Count |
| --- | ---: |
| Passed | 726 |
| Failed | 9 |
| Error | 4 |
| Skipped | 4 |
| Total | 743 |

The baseline covers all offline and live suites. Suites ran sequentially. Alerts Analysis sanity and UI tests ran in separate browser sessions, and `tests/sanity/rescue_capabilities_dashboard/` ran separately. Five findings remain open in [findings.md](findings.md).

## Mapping review

The proposed mapping was compared with commit `967239e` before approval:

- Every source path exists, and every `git mv` and `git rm` source is tracked.
- No two sources share a destination. The only occupied destination is `pages/credit_consumption/page.py`, which is the documented re-export removal.
- `pages/status_picture/__init__.py` and `tests/sanity/status_picture_dashboard/__init__.py` are empty.
- All 12 split test functions exist.
- Files added since planning remain in place and were added to the unchanged list.
- `db/clients/alerts.py` was proposed as `db/clients/alerts_analysis.py` to satisfy FR-001.

No project files have been renamed or moved.

## Acceptance criterion

No new failures compared with the 087 baseline. `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_appears_on_hover[unit]` fails in the baseline and moves to `tests/ui/fleet/test_chart_tooltips_ui.py`. Three other transferred fleet tests are skipped in the baseline.

## Setup

- The unmodified collection (`result/087-navigation/initial.log`) exited with code 2 after collecting 737 tests, because `tests/sanity/rescue_capabilities_dashboard/conftest.py` defined `pytest_plugins`.
- After moving that registration to root `conftest.py`, the full collection succeeded with 743 tests (`result/087-navigation/before.json`). These match the 743 tests in `baseline.json`.
- `--sanity-tag screen_1` selected the five rescue screen tests, and an unknown tag selected none of them.
- Constitution 1.5.0 and the three templates use the approved locations and naming convention. Behavioral principles are unchanged. The constitution's general fleet smoke gate remains in place for future navigation changes; this feature uses the approved acceptance criterion above.

## File moves

Each group was moved with `git mv`, its references were updated, and the full suite was collected in one run that included `rescue_capabilities`. Every check collected 743 tests with matching markers and fixtures:

fleet, alerts_analysis, credit_consumption, authorities_status, hosen_status, marsal, public_inquiries, rescue_capabilities, power_outages, life_saving_guidelines, mass_events, maya_system, public_shelters, portal, helper tests, and scripts.

- `tests/e2e/__init__.py` was added so that `tests/e2e/alerts_analysis/conftest.py` and `tests/ui/alerts_analysis/conftest.py` load as distinct modules.
- Two parametrized tests in `tests/unit/test_shared_powerbi_actions.py` keep their original parameter identifiers through explicit `ids`.
- The module references in `tests/unit/data/sanity_comparison_cases.json` point to the new locations.
- All 15 files under `data/` are byte-for-byte unchanged. A comment in `data/alerts_analysis/alerts_contract.yaml` still names `db/clients/alerts.py` and was left unchanged to preserve that file.
- All 27 module-level paths derived from `__file__` exist.
- Offline tests: 556 passed and 3 failed, identical to the baseline (`result/087-navigation/moves-offline.xml`).
- `scripts/import_excel_to_sql.py` resolves `data/raw/` in both direct and module execution with the database mocked. The local probe remains ignored and writes to `result/_probe_credit_titles.json`.
- `docs/diagrams/hasbara-sanity-flow.png` is an unreferenced image that still shows two old paths.

## Split tests

The 12 approved test functions were transferred unchanged, including decorators, markers, and docstrings. Collection after each transfer found 743 tests, and the final check placed every test at its approved destination. Offline tests: 560 passed and 3 failed, with no changes from the baseline (`result/087-navigation/split-offline.xml`).

## Pytest plugins

Root `conftest.py` was split into `tests/plugins/reporting.py`, `diagnostics.py`, and `browser.py`. Collection after each extraction found the same 743 tests. Root `conftest.py` now has 14 lines. Each plugin loads once, `--video` and `--sanity-tag` remain available, and the reporting configuration hook runs first. A run produces one run directory with `manifest.json`, `report.html`, `junit.xml`, and `run.csv`. Collecting `tests/ui/marsal` loads only the Marsal page. Offline tests: 560 passed and 3 failed, with no changes from the baseline (`result/087-navigation/plugins-offline.xml`).

Reporting attributes portal tests to `portal` and fleet end-to-end tests to `fleet`. Status Picture tests are attributed to `alerts_analysis`. Mixed runs use `dashboard:all`.

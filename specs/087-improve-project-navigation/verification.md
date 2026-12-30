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

## Final collection

After the plugin commit, and again on the current working tree, full collection including `rescue_capabilities` found 743 tests. `result/087-navigation/compare_collection.py --final` matched `result/087-navigation/before.json` one-to-one, with the same markers and fixtures.

## Full suite

Suites ran sequentially. Results are in `result/087-navigation/full/`. The first pass collected every baseline test.

| Pass | Passed | Failed | Error | Skipped |
| --- | ---: | ---: | ---: | ---: |
| 087 baseline | 726 | 9 | 4 | 4 |
| First full run | 706 | 18 | 13 | 6 |
| After targeted reruns | 724 | 9 | 4 | 6 |

The first run had 19 new failures. Each was rerun. After the reruns, every baseline failure and error still failed or errored, and there were no new failures compared with the baseline.

### First-run differences that recovered

- Alerts Analysis sanity: 8 setup errors, `net::ERR_NAME_NOT_RESOLVED`. Rerun: 14 passed.
- Public Inquiries sanity: 5 failures while a table or report control was not visible. Rerun: 10 passed.
- Authorities Status screen 4: `TargetClosedError`. Rerun: passed.
- Fleet UI load SLA: 67033 ms against a 30000 ms limit. Fleet UI rerun: passed. The baseline failure `test_chart_tooltip_appears_on_hover[unit]` failed again on that rerun.
- Fleet end-to-end: `test_unit_drilldown_sub_units_match_db`, `test_chart_tooltip_segment_matches_db[source]`, and `test_clear_filters_restores_db_baseline` failed on the first run and passed on the suite rerun. The two baseline drilldown failures failed again on the suite rerun.
- Hosen Status screen 1: first run `LoadTimeoutError` while reading missing grid rows; second run `KeyError` for the date slicer. `pages/hosen_status/page.py` is byte-identical to the pre-move snapshot. Third run: passed.
- Combined filter north / truck / transport center: passed on the first end-to-end run, failed on the suite rerun because `VehicleSource` did not show `מרכז הובלה`, then passed on a single-test rerun. `pages/fleet/page.py` is byte-identical to the pre-move snapshot.

### Remaining result changes

These two tests passed in the baseline and were skipped on both fleet UI runs. The skip treated a premature 0 as an empty FACT grid. Inspection showed the reader had selected a KPI card because it used the first `[role="grid"]`.

- `tests/ui/fleet/test_table_ui.py::test_tab_table_row_count_matches_kpi[allocated]` — KPI=1, grid rows=0
- `tests/ui/fleet/test_table_ui.py::test_tab_table_row_count_matches_kpi[withdrawn]` — KPI=6, grid rows=0

After the approved reader fix, both FACT tests passed in `result/087-navigation/full/fleet-table-fact-fix.xml`. Offline unit tests after that fix: 564 passed and the same 3 baseline failures, including the new `tests/unit/test_fleet_table_read.py` cases.

The `[all]` and `[in_use]` skips remain the pagination skip for KPI above 50. The row-click skip in Stage 5 was `No table rows available to click under dan+truck`, which matches the same premature table read. That test was not rerun in the FACT verification.

## FACT table reader fix

`pages/fleet/page.py` now locates the vehicle grid by `בחירת שורה` and waits until that table and its header are visible. A positive KPI with an unread table fails instead of skipping.

## Remaining old paths

Active scripts, Docker, Compose, `pytest.ini`, `.env.example`, and current docs use the new paths. These old strings remain on purpose or outside the active command set:

- `data/alerts_analysis/alerts_contract.yaml` still names `db/clients/alerts.py` in a comment. The file was kept byte-identical.
- Three parametrize ids in `tests/unit/test_shared_powerbi_actions.py` keep the old module strings so those cases keep their previous node ids.
- Historical files under `specs/` and archived results were left unchanged.
- `docs/diagrams/hasbara-sanity-flow.png` is unreferenced and still shows two old paths.
- `README.md` and `tests/README.md` describe the 087 layout. `docs/presentation_manager.html` lists `tests/sanity` separately from `tests/ui`.

## ReportPortal history

pytest-reportportal 5.6.11 builds the default test case id from the test file path, method, and parameters. When the first `parametrize` marker sets `ids`, the test case id is only that parameter id.

- 549 tests did not change node id. Their ReportPortal history is unchanged.
- 194 tests have a new node id.
- 32 of those 194 keep the same ReportPortal id, because `ids` does not include the file path: the fleet chart cases with ids such as `source`, and the filter-matrix cases whose ids are `str(filter_combo)`.
- 162 moved tests get a new ReportPortal id and start a new history. The previous history stays attached to the old path.
- Launch names and attributes also change, because they are derived from `tests/<ui|sanity|e2e>/<id>/`. Examples: fleet UI becomes `Fleet Dashboard - UI` with `dashboard:fleet`; portal becomes `Portal Dashboard - UI`; Status Picture is grouped under `alerts_analysis`; fleet end-to-end becomes `Fleet Dashboard - E2e`. A mixed run still uses `dashboard:all`. The ReportPortal logger name remains `conftest`.

## Working tree

The FACT reader fix and the pending documentation files are ready to commit on `087-improve-project-navigation`. No push or merge was made.

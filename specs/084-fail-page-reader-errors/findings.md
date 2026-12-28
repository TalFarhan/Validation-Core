# Findings: Explicit Failures in Page Object Readers

Each finding records the test ID, delivery step, previous and current result, reader, target, original error, classification, evidence, and status.

## Pre-existing issues

- `tests/sanity/rescue_capabilities_dashboard/conftest.py` defines `pytest_plugins`, which prevents collection of the full suite in one run.
- Three offline tests failed before implementation: two in `tests/unit/test_failure_screenshot.py` and `tests/unit/test_report_descriptions.py::test_every_test_docstring_has_four_sections`.

## Changes after implementation

The final offline run (`result/084-final-offline.xml`) had 289 passed and 3 failed. All three failures existed before implementation, and no previously recorded offline test changed its result. All newly added reader tests passed.

The final audit found and fixed five public inquiries parsing handlers that referenced an undefined exception variable. Regression tests cover those handlers.

The fleet smoke suite and the rescue capabilities suite passed after the fixes below. The remaining live dashboard suites were later run in the combined live verification described at the end of this file.

## Live findings

### Fleet freshness caption

- Test: `tests/ui/fleet_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours`
- Step: 19
- Previous and current result: baseline not run; initial live run failed; rerun passed.
- Reader and target: `ReportShell._last_refresh_caption_text`, freshness caption.
- Original error: `Locator.inner_text: Error: Node is not an HTMLElement`.
- Classification: regression introduced by the change. SVG captions are now read with `text_content()`.
- Evidence: `result/runs/20261227_081737/report.html`; rerun `result/runs/20261227_082117/report.html`.
- Status: resolved.

### Rescue tab

- Test: `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-tabs-saar]`
- Step: 14
- Previous and current result: baseline not run; the concurrent process ran this suite after migration and the test failed; rerun passed.
- Reader and target: `RescueCapabilitiesPage._click_text`, tab `סע"ר`.
- Original error: click timed out because another element intercepted pointer events.
- Classification: regression introduced by the change. Alternative targets for the same tab are tried after a click timeout; if all fail, the reader raises.
- Evidence: `result/runs/20261227_081534/report.html`; `result/runs/20261227_081534/rescue_capabilities/screen_sanity/test_rescue_screen_matches_golden_screen_1_national_status-tabs-saar/screenshot.png`; rerun `result/runs/20261227_082626/report.html`.
- Status: resolved.

### Rescue graph label

- Test: `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-graph_1_2026]`
- Step: 14
- Previous and current result: baseline not run; the concurrent process ran this suite after migration and the test failed; rerun passed.
- Reader and target: `RescueCapabilitiesPage._read_graph`, event `אימון רענון חטיבה/גדוד`.
- Original error: `actual graph label is missing`.
- Classification: regression introduced by the change. The reader now uses the actual label captured in the graph snapshot when the label spans multiple lines, and still fails if the label is absent.
- Evidence: `result/runs/20261227_081534/report.html`; `result/runs/20261227_081534/rescue_capabilities/screen_sanity/test_rescue_screen_matches_golden_screen_1_national_status-graph_1_2026/screenshot.png`; rerun `result/runs/20261227_082626/report.html`.
- Status: resolved.

### Authorities status Screen 1 district dropdown

- Test: `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py::test_authorities_screen1_matches_golden`
- Step: 2
- Previous and current result: baseline error during setup; current result failed.
- Reader and target: `AuthoritiesStatusPage._open_sandbox_dropdown`, district dropdown `בחירת מחוז`, while restoring Screen 1 filters.
- Original error: `Locator.wait_for: Timeout 5000ms exceeded` waiting for `ul.Dropdown li`; retries exhausted after 30 seconds.
- Classification: regression introduced by the change. The original code returned to the caller, which verifies the selected chip and fails if the district is missing. The failure screenshot shows district selections on the report.
- Evidence: `result/runs/20261227_082837/report.html`; `result/runs/20261227_082837/authorities_status/screen1/test_authorities_screen1_matches_golden/screenshot.png`.
- Status: resolved. See the Authorities Status comparison below.

### Hosen status Screen 1 detached frame

- Test: `tests/sanity/hosen_status_dashboard/test_screen1_sanity.py::test_hosen_screen1_matches_golden`
- Step: 6
- Previous and current result: baseline error during setup; initial live run failed; rerun passed.
- Reader and target: `HosenStatusPage._visible_listbox`, date listbox.
- Original error: `Locator.count: Frame was detached`.
- Classification: regression introduced by the change. Only confirmed detached frames are skipped.
- Evidence: `result/runs/20261227_083202/report.html`; rerun `result/runs/20261227_083823/report.html`.
- Status: resolved.

### Hosen status Screen 2 filter and table scrolling

- Test: `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py::test_hosen_screen2_matches_golden`
- Step: 6
- Previous and current result: baseline error during setup; initial live run failed; rerun passed.
- Reader and target: `HosenStatusPage._select_smart_filter`, district filter; subsequently `VisualTable._click_scroll_down`, trend table.
- Original error: `AttributeError: 'FrameLocator' object has no attribute 'wait_for_function'`; subsequently a timeout clicking a covered Scroll down button.
- Classification: regression introduced by the change. The filter wait now checks sandbox frames directly. A covered scroll button no longer stops the bounded polling loop, which still fails if no table appears.
- Evidence: `result/runs/20261227_083202/report.html`; `result/runs/20261227_083823/report.html`; rerun `result/runs/20261227_084652/report.html`.
- Status: resolved.

## Authorities Status comparison with the original code

The original snapshot `result/083-original/` was run in an isolated copy (`result/stage2/original/original.xml`). Screens 1–6 passed. Screen 7 read all data and failed on a data mismatch: `alerts.table_data`, מטה יהודה, מתחילת_המלחמה, UI `4,700`, golden `4770`.

The current code before the fixes failed all seven tests (`result/stage2/current-before.xml`):

| Screen | Regression | Fix |
| --- | --- | --- |
| 1 | A dropdown visibility timeout stopped the caller from verifying and retrying the district selection. | Return to the caller only on that timeout; the caller still fails if the selection is missing. |
| 2 | Reaching the end of the date list raised an error instead of trying the opposite scroll direction. | Reread the dates on timeout; fail if no dates are readable or the requested date is missing. |
| 3 | A timeout in the report frame prevented searching other frames and trying other menu gestures. | Continue those searches on timeout; callers still fail if the table cannot be opened. |
| 4–7 | SVG navigation controls raised `Node is not an HTMLElement`. | Read SVG text with `text_content()`; other read errors still fail. |
| 7 | A summary field whose label differs by quote marks no longer used the parent text. | Use the parent text only when it contains the normalized label. |

After the fixes, screens 1–6 passed (`result/stage2/current-after.xml`; screen 4 passed on rerun in `result/stage2/current-rerun.xml` after the browser closed during the first run). Screen 7 (`result/stage2/current-screen7.xml`) now fails with exactly the same data mismatch as the original code. That mismatch remains open.

## Combined live verification findings

### Resolved regressions

| Test | Step | Previous and current result | Reader and target | Original error | Classification and fix | Evidence | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_kpi_metrics_match_golden` and credit UI smoke | 10 | Baseline error; error; rerun passed | `CreditConsumptionPage` overlay dismissal, report iframe | `AttributeError: 'FrameLocator' object has no attribute 'evaluate'` | Regression. Evaluate the iframe's document frame and give overlay marker geometry a longer probe. | `result/stage4/credit.xml`; `result/stage4/credit-rerun2.xml` | resolved |
| `tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden` | 11 | Baseline error; failed; rerun passed | `MarsalPage._needle_scope`, SVG group | `Node is not an HTMLElement` | Regression. Read SVG text with `text_content()`; missing text still fails. | `result/stage4/marsal.xml`; `result/stage4/marsal-rerun.xml` | resolved |
| `tests/sanity/test_portal_navigation.py::test_portal_login_and_shell_navigation` | 12 | Baseline failed; failed; rerun passed | `PortalPage.operational_environment_options`, environment combobox | Click timeout because the selection label intercepts pointer events | Regression. Open the combobox through its visible selection label. | `result/stage4/portal.xml`; `result/stage4/portal-rerun2.xml` | resolved |
| Alerts hierarchy tests in `tests/sanity/alerts_analysis_dashboard/test_data_validation.py` | 17 | Baseline error; failed; rerun passed | `AlertsPopulationPage.before_report_ready_check`, `_hover_mark_values`, `_tooltip_text` | Navigation click timeout, intercepted hover, SVG tooltip, and a tooltip that closed before it was read | Regression. Retry navigation within its loop, force hover, skip unavailable marks, and treat a closed tooltip as absent. Other read failures still fail. | `result/stage4/alerts.xml`; `result/stage4/alerts-sanity-rerun4.xml` | resolved |
| `tests/e2e/test_chart_drilldown.py` and `tests/e2e/test_chart_tooltips.py` | 8–9 | Baseline passed; failed; rerun passed | `MainDashboardPage._count_interactive_bars`, `_hover_chart_shapes`, `hover_chart_segment` | Short geometry-probe timeouts and `Hover target has no bounding box` | Regression. Skip unmeasurable glyphs during a scan; the scan still fails if nothing is found. | `result/stage4/e2e.xml`; `result/stage4/e2e-rerun2.xml` | resolved |
| `tests/e2e/test_chart_drilldown.py::test_drill_up_returns_to_unit_level` | 9 | Baseline passed; failed; rerun passed | `MainDashboardPage.probe_expand_hierarchy`, `expand_chart_hierarchy`, unit chart segment | `chart tooltip for segment 'מחוז דן' on 'unit'` | Regression. The optional focus hover no longer blocks the hierarchy control probe. | `result/runs/20261228_101607/`; `result/stage4/e2e-rerun2.xml` | resolved |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_segment_matches_db[withdrawal]` and `test_chart_tooltip_matches_db_after_filter` | 8 | Baseline passed; failed; rerun passed | `dashboard_validation` tooltip sample and withdrawal scan | `chart tooltip` timeout and a tooltip that closed before parsing | Regression. Continue the scan after a missed hover and use the tooltip text captured while hovering. Value mismatches and a fully failed scan still fail. | `result/stage4/e2e-rerun2.xml`; `result/stage4/e2e-tooltips-rerun.xml` | resolved |

### Open failures

| Test | Step | Previous and current result | Reader and target | Original error | Classification | Evidence | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `tests/e2e/test_chart_drilldown.py::test_tooltip_expand_shows_sub_unit_children` | 9 | skipped; failed | `MainDashboardPage.expand_via_tooltip_drilldown`, unit chart tooltip הסתעפות | `tooltip הסתעפות click had no effect (labels still ['מחוז דן'])` | Exposed failure. The original test skipped when the click had no effect. | `result/runs/20261228_105658/_other/chart_drilldown/test_tooltip_expand_shows_sub_unit_children/` | open |
| `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py::test_authorities_screen7_matches_golden` | 4 | error; failed | Screen 7 alerts table, מטה יהודה | UI `4,700`, golden `4770` | Pre-existing data mismatch, reproduced with the original code. | `result/runs/20261227_204852/` | open |
| `tests/sanity/status_picture_dashboard/test_status_picture_validation.py::test_screen_1_top_settlements` | 16 | error; failed | Status picture top settlements ranking | Tied names differ from golden data | Pre-existing data mismatch; the same test failed before the refactor in `result/runs/20261224_092449/`. | `result/runs/20261228_085218/` | open |
| `tests/ui/life_saving_guidelines_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | 15 | not run; error | `ReportShell.navigate`, report ready | `report ready` timeout with the ArcGIS dialog open | Pre-existing; the 083 baseline had the same error. | `result/runs/20261228_083617/` | open |
| `tests/ui/mass_events_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | 15 | not run; error | `ReportShell.navigate`, catalog search | Catalog shows `אין מוצרים להצגה` | Pre-existing; the 083 baseline had the same error. | `result/runs/20261228_083617/` | open |
| `tests/ui/maya_system_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | 15 | not run; error | `ReportShell.navigate`, catalog search | Catalog shows `אין מוצרים להצגה` | Pre-existing; the 083 baseline had the same error. | `result/runs/20261228_083617/` | open |
| `tests/ui/public_shelters_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | 15 | not run; error | `ReportShell.navigate`, report ready | `report ready` timeout while the report is loading | Pre-existing; the 083 baseline had the same error. | `result/runs/20261228_083617/` | open |

The remaining failures match the baseline: `test_clear_restores_population_snapshot`, `test_unit_drilldown_respects_active_filters`, `test_chart_tooltip_appears_on_hover[unit]`, and the three offline unit tests.

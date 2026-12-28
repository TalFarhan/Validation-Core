# Findings: Improve Project Navigation

These findings were recorded on 2026-12-28 from the Stage 4 results saved as the [feature 087 baseline](baseline.json). They predate any rename or move in this feature.

## Open findings

### Fleet tooltip הסתעפות

- Test: `tests/e2e/test_chart_drilldown.py::test_tooltip_expand_shows_sub_unit_children`
- Result: failed. The 083 baseline skipped this test.
- Reader and target: `MainDashboardPage.expand_via_tooltip_drilldown`, הסתעפות action in the unit chart tooltip.
- Error: `ExpandHierarchyUnavailable: הסתעפות unavailable on chart 'unit': tooltip הסתעפות click had no effect (labels still ['מחוז דן'])`
- Classification: newly exposed failure. The original test skipped when the click had no effect.
- Evidence: `result/runs/20261228_105658/_other/chart_drilldown/test_tooltip_expand_shows_sub_unit_children/`; `result/stage4/e2e-rerun2.xml`
- Status: open.

### Life Saving Guidelines does not open

- Test: `tests/ui/life_saving_guidelines_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours`
- Result: setup error.
- Reader and target: `ReportShell.navigate`, report ready.
- Error: `LoadTimeoutError` for `report ready` after 120000ms. The ArcGIS dialog was open.
- Classification: pre-existing; the 083 baseline had the same error.
- Evidence: `result/runs/20261228_083617/life_saving_guidelines/dashboard_smoke/test_dashboard_updated_within_24_hours/screenshot.png`
- Status: open.

### Mass Events does not open

- Test: `tests/ui/mass_events_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours`
- Result: setup error.
- Reader and target: `ReportShell.navigate`, catalog search.
- Error: `LoadTimeoutError` for `catalog` after 120000ms. The catalog shows `אין מוצרים להצגה`.
- Classification: pre-existing; the 083 baseline had the same error.
- Evidence: `result/runs/20261228_083617/mass_events/dashboard_smoke/test_dashboard_updated_within_24_hours/screenshot.png`
- Status: open.

### Maya System does not open

- Test: `tests/ui/maya_system_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours`
- Result: setup error.
- Reader and target: `ReportShell.navigate`, catalog search.
- Error: `LoadTimeoutError` for `catalog` after 120000ms. The catalog shows `אין מוצרים להצגה`.
- Classification: pre-existing; the 083 baseline had the same error.
- Evidence: `result/runs/20261228_083617/maya_system/dashboard_smoke/test_dashboard_updated_within_24_hours/screenshot.png`
- Status: open.

### Public Shelters does not open

- Test: `tests/ui/public_shelters_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours`
- Result: setup error.
- Reader and target: `ReportShell.navigate`, report ready.
- Error: `LoadTimeoutError` for `report ready` after 120000ms while the report was loading.
- Classification: pre-existing; the 083 baseline had the same error.
- Evidence: `result/runs/20261228_083617/public_shelters/dashboard_smoke/test_dashboard_updated_within_24_hours/screenshot.png`
- Status: open.

## Stage 5 flaky results

These results changed between the first full run, a targeted rerun, or the 087 baseline. They remain open.

### Hosen Status screen 1

- Test: `tests/sanity/hosen_status/test_screen1_sanity.py::test_hosen_screen1_matches_golden`
- Baseline: passed.
- First run: failed. `LoadTimeoutError` in `HosenStatusPage._visible_missing_rows`.
- First rerun: failed. `KeyError: Slicer 'date' has no dropdown. Tried ('SlicerDate', 'תאריך').`
- Second rerun: passed.
- Classification: flaky live read. `pages/hosen_status/page.py` is unchanged from the pre-move snapshot.
- Evidence: `result/087-navigation/full/hosen.xml`, `hosen-rerun.xml`, `hosen-rerun2.xml`
- Status: open.

### Authorities Status screen 4

- Test: `tests/sanity/authorities_status/test_screen4_sanity.py::test_authorities_screen4_matches_golden`
- Baseline: passed.
- First run: failed. `ReadError` / `TargetClosedError: Target page, context or browser has been closed`.
- Rerun: passed.
- Classification: flaky browser session.
- Evidence: `result/087-navigation/full/authorities.xml`, `authorities-rerun.xml`
- Status: open.

### Public Inquiries sanity

- Tests:
  - `tests/sanity/public_inquiries/test_data_validation.py::test_hasbara_screen1_charts_match_golden`
  - `tests/sanity/public_inquiries/test_data_validation.py::test_hasbara_screen2_investigation_rows_match_golden`
  - `tests/sanity/public_inquiries/test_data_validation.py::test_hasbara_screen3_surveys_match_golden`
  - `tests/sanity/public_inquiries/test_data_validation.py::test_hasbara_screen3_distributions_match_golden`
  - `tests/sanity/public_inquiries/test_data_validation.py::test_hasbara_screen4_feedback_rows_match_golden`
- Baseline: passed.
- First run: failed. Screen 1: `'פילוח שפות' data table has no back button`. Screens 2–4: `Locator expected to be visible`.
- Rerun: 10 passed.
- Classification: flaky live UI.
- Evidence: `result/087-navigation/full/public-inquiries.xml`, `public-inquiries-rerun.xml`
- Status: open.

### Alerts Analysis sanity DNS

- Tests: the eight `tests/sanity/alerts_analysis/test_data_validation.py` cases that errored on setup.
- Baseline: passed.
- First run: setup error. `Page.goto: net::ERR_NAME_NOT_RESOLVED` for `portal-agamim.orangepeak.net`.
- Rerun: 14 passed.
- Classification: environmental DNS failure.
- Evidence: `result/087-navigation/full/alerts-sanity.xml`, `alerts-sanity-rerun.xml`
- Status: open.

### Fleet UI load SLA

- Test: `tests/ui/fleet/test_dashboard_smoke.py::test_dashboard_loads_within_sla`
- Baseline: passed.
- First run: failed. Load took 67033ms; SLA is 30000ms.
- Rerun: passed.
- Classification: flaky load time.
- Evidence: `result/087-navigation/full/fleet-ui.xml`, `fleet-ui-rerun.xml`
- Status: open.

### Fleet UI unit tooltip

- Test: `tests/ui/fleet/test_chart_tooltips_ui.py::test_chart_tooltip_appears_on_hover[unit]`
- Baseline: failed.
- First run: passed.
- Rerun: failed. `LoadTimeoutError: chart tooltip`.
- Classification: flaky baseline failure. The merged result matches the baseline failure.
- Evidence: `result/087-navigation/full/fleet-ui.xml`, `fleet-ui-rerun.xml`
- Status: open.

### Fleet end-to-end drilldown, tooltip, and clear filters

- Tests:
  - `tests/e2e/fleet/test_chart_drilldown.py::test_unit_drilldown_sub_units_match_db`
  - `tests/e2e/fleet/test_chart_tooltips.py::test_chart_tooltip_segment_matches_db[source]`
  - `tests/e2e/fleet/test_edge_cases.py::test_clear_filters_restores_db_baseline`
- Baseline: passed.
- First run: failed. Drilldown labels did not match the DB sample. Source tooltip UI=18, DB=263. Clear filters UI total=38, DB=363.
- Suite rerun: those three passed.
- Classification: flaky live UI or data read. `pages/fleet/page.py` is unchanged from the pre-move snapshot.
- Evidence: `result/087-navigation/full/e2e.xml`, `e2e-rerun.xml`
- Status: open.

### Fleet combined filter north / truck / transport center

- Test: `tests/e2e/fleet/test_filter_matrix.py::test_combined_filter_all_kpis_match_db[{'district': 'north', 'category': 'truck', 'source': 'transport_center'}]`
- Baseline: passed.
- First run: passed.
- Suite rerun: failed. `VehicleSource` did not show `מרכז הובלה`.
- Single-test rerun: passed.
- Classification: flaky slicer option load.
- Evidence: `result/087-navigation/full/e2e.xml`, `e2e-rerun.xml`, `combined-filter-rerun.xml`
- Status: open.

### Fleet FACT table row counts

- Tests:
  - `tests/ui/fleet/test_table_ui.py::test_tab_table_row_count_matches_kpi[allocated]`
  - `tests/ui/fleet/test_table_ui.py::test_tab_table_row_count_matches_kpi[withdrawn]`
- Baseline: passed. They were not skipped.
- First fleet UI run, fleet UI rerun, and the 2026-12-28 22:15 rerun: skipped. Messages: allocated KPI=1 and withdrawn KPI=6, grid rows=0.
- Later inspection: immediately after `select_tab`, `[role="grid"]` count was 8 and `.first` was a KPI card, so `get_table_row_count()` returned 0. After 2 seconds the vehicle table was present with 1 allocated row and 6 withdrawn rows. Warehouse counts were allocated=1 and withdrawn=6.
- Classification: loading/settle read, not an empty FACT table. The skip treated a premature 0 as missing FACT rows.
- Fix: the reader now locates the vehicle grid by `בחירת שורה`, waits until that table is visible, and a positive KPI with an unread table fails.
- Verification: both FACT tests passed in `result/087-navigation/full/fleet-table-fact-fix.xml` and `result/runs/20261228_223724`.
- Evidence: `result/087-navigation/full/fleet-table-fact-rerun.xml`, `result/087-navigation/full/fact-tabs/inspect.json`, `allocated.png`, `withdrawn.png`
- Status: closed after the approved reader fix.

### Fleet table row-click skip under dan+truck

- Test: `tests/ui/fleet/test_table_ui.py::test_table_row_click_cross_filters_dashboard`
- Baseline: skipped after a successful row click, because the click did not change KPIs.
- Stage 5 fleet UI run and rerun: skipped with `No table rows available to click under dan+truck`.
- Same-run e2e check `test_filtered_tab_count_matches_db` passed, so filtered rows existed after a wait.
- Classification: same premature vehicle-table read as the FACT skips. The reader fix applies. The row-click test was not rerun in this FACT verification.
- Evidence: `result/087-navigation/full/fleet-ui.xml`, `fleet-ui-rerun.xml`, `result/087-navigation/baseline.xml`
- Status: open pending a dedicated rerun.

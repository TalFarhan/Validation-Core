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

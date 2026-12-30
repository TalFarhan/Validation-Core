# Old-to-New Name Mapping

**Status**: Approved  
**Approved by user**: 2026-12-28  
**Approved mapping revision**: `42413d6`

This is the complete proposed mapping for the current working tree. No project files have been renamed. The user must explicitly approve this mapping before the first rename or file move. If the working tree changes before implementation, refresh the mapping and obtain approval for any changed entries.

## Approval Record

| Field | Value |
| --- | --- |
| Decision | Approved |
| Date | 2026-12-28 |
| User response | "name-mapping.md is approved, with these conditions" |
| Approved changes | The complete mapping in revision `42413d6`, including the three removals and the constitution amendment. |

Conditions of approval:

1. Commit `baseline.json`, `findings.md`, and the mapping updates first.
2. Change the acceptance criterion to "no new failures compared with the 087 baseline".
3. Do moves and import updates first and commit. Then split the 12 tests and `conftest.py` in separate commits.
4. After each step verify that pytest collects the same tests by the mapping, including `rescue_capabilities` in the same run.
5. Check scripts, configs, and docs for old paths, and report how the renames affect ReportPortal test history.

## Dashboard Identifiers

| Current page folder | Current data folder | Canonical identifier | Final main page |
| --- | --- | --- | --- |
| `pages/alerts_analysis/` and `pages/status_picture/` | `data/alerts/` | `alerts_analysis` | `pages/alerts_analysis/page.py` |
| `pages/authorities_status/` | `data/reshuyot/` | `authorities_status` | `pages/authorities_status/page.py` |
| `pages/credit_consumption/` | `data/credit/` | `credit_consumption` | `pages/credit_consumption/page.py` |
| `pages/fleet_dashboard/` | `data/fleet/` | `fleet` | `pages/fleet/page.py` |
| `pages/hosen_status/` | `data/hosen/` | `hosen_status` | `pages/hosen_status/page.py` |
| `pages/life_saving_guidelines/` | — | `life_saving_guidelines` | `pages/life_saving_guidelines/page.py` |
| `pages/marsal/` | `data/marsel/` | `marsal` | `pages/marsal/page.py` |
| `pages/mass_events/` | — | `mass_events` | `pages/mass_events/page.py` |
| `pages/maya_system/` | — | `maya_system` | `pages/maya_system/page.py` |
| `pages/power_outages/` | — | `power_outages` | `pages/power_outages/page.py` |
| `pages/public_inquiries/` | `data/hasbara/` | `public_inquiries` | `pages/public_inquiries/page.py` |
| `pages/public_shelters/` | — | `public_shelters` | `pages/public_shelters/page.py` |
| `pages/rescue_capabilities/` | `data/rescue/` | `rescue_capabilities` | `pages/rescue_capabilities/page.py` |
| `pages/portal/` | `data/portal/` | `portal` (shared portal) | `pages/portal/page.py` |

## Pages

| Old path | New path | Operation | Notes |
| --- | --- | --- | --- |
| `pages/credit_consumption/credit_consumption_page.py` | `pages/credit_consumption/page.py` | `git mv` |  |
| `pages/credit_consumption/page.py` | Removed | `git rm` | Remove redundant re-export only; implementation moves into this path. |
| `pages/fleet_dashboard/main_dashboard_page.py` | `pages/fleet/page.py` | `git mv` |  |
| `pages/portal/portal_page.py` | `pages/portal/page.py` | `git mv` |  |
| `pages/status_picture/__init__.py` | Removed | `git rm` | Empty package initializer; destination package already exists. |
| `pages/status_picture/status_picture_page.py` | `pages/alerts_analysis/status_picture_page.py` | `git mv` |  |

## Data

| Old path | New path | Operation | Notes |
| --- | --- | --- | --- |
| `data/alerts/alerts_contract.yaml` | `data/alerts_analysis/alerts_contract.yaml` | `git mv` |  |
| `data/alerts/db_sanity_am_kalavi.yaml` | `data/alerts_analysis/db_sanity_am_kalavi.yaml` | `git mv` |  |
| `data/credit/db_sanity_purim2026.yaml` | `data/credit_consumption/db_sanity_purim2026.yaml` | `git mv` |  |
| `data/hasbara/db_sanity.yaml` | `data/public_inquiries/db_sanity.yaml` | `git mv` |  |
| `data/hosen/db_sanity.yaml` | `data/hosen_status/db_sanity.yaml` | `git mv` |  |
| `data/marsel/db_sanity.yaml` | `data/marsal/db_sanity.yaml` | `git mv` |  |
| `data/rescue/db_sanity.yaml` | `data/rescue_capabilities/db_sanity.yaml` | `git mv` |  |
| `data/reshuyot/db_sanity.yaml` | `data/authorities_status/db_sanity.yaml` | `git mv` |  |

## Database Clients

| Old path | New path | Operation | Notes |
| --- | --- | --- | --- |
| `db/clients/alerts.py` | `db/clients/alerts_analysis.py` | `git mv` | Use the canonical dashboard identifier required by FR-001. |

## Tests

| Old path | New path | Operation | Notes |
| --- | --- | --- | --- |
| `tests/e2e/conftest.py` | `tests/e2e/fleet/conftest.py` | `git mv` |  |
| `tests/e2e/test_chart_drilldown.py` | `tests/e2e/fleet/test_chart_drilldown.py` | `git mv` |  |
| `tests/e2e/test_chart_tooltips.py` | `tests/e2e/fleet/test_chart_tooltips.py` | `git mv` |  |
| `tests/e2e/test_chart_validation.py` | `tests/e2e/fleet/test_chart_validation.py` | `git mv` |  |
| `tests/e2e/test_data_invariants.py` | `tests/e2e/fleet/test_data_invariants.py` | `git mv` |  |
| `tests/e2e/test_edge_cases.py` | `tests/e2e/fleet/test_edge_cases.py` | `git mv` |  |
| `tests/e2e/test_filter_matrix.py` | `tests/e2e/fleet/test_filter_matrix.py` | `git mv` |  |
| `tests/e2e/test_kpi_validation.py` | `tests/e2e/fleet/test_kpi_validation.py` | `git mv` |  |
| `tests/e2e/test_table_validation.py` | `tests/e2e/fleet/test_table_validation.py` | `git mv` |  |
| `tests/helpers/sanity_yaml/test_engine.py` | `tests/unit/test_sanity_yaml_engine.py` | `git mv` |  |
| `tests/sanity/alerts_analysis_dashboard/__init__.py` | `tests/sanity/alerts_analysis/__init__.py` | `git mv` |  |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py` | `tests/sanity/alerts_analysis/test_data_validation.py` | `git mv` |  |
| `tests/sanity/authorities_status_dashboard/__init__.py` | `tests/sanity/authorities_status/__init__.py` | `git mv` |  |
| `tests/sanity/authorities_status_dashboard/conftest.py` | `tests/sanity/authorities_status/conftest.py` | `git mv` |  |
| `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` | `tests/sanity/authorities_status/test_screen1_sanity.py` | `git mv` |  |
| `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` | `tests/sanity/authorities_status/test_screen2_sanity.py` | `git mv` |  |
| `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` | `tests/sanity/authorities_status/test_screen3_sanity.py` | `git mv` |  |
| `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py` | `tests/sanity/authorities_status/test_screen4_sanity.py` | `git mv` |  |
| `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py` | `tests/sanity/authorities_status/test_screen5_sanity.py` | `git mv` |  |
| `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py` | `tests/sanity/authorities_status/test_screen6_sanity.py` | `git mv` |  |
| `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` | `tests/sanity/authorities_status/test_screen7_sanity.py` | `git mv` |  |
| `tests/sanity/authorities_status_dashboard/yaml_screen.py` | `tests/sanity/authorities_status/yaml_screen.py` | `git mv` |  |
| `tests/sanity/credit_consumption_dashboard/__init__.py` | `tests/sanity/credit_consumption/__init__.py` | `git mv` |  |
| `tests/sanity/credit_consumption_dashboard/conftest.py` | `tests/sanity/credit_consumption/conftest.py` | `git mv` |  |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py` | `tests/sanity/credit_consumption/test_data_validation.py` | `git mv` |  |
| `tests/sanity/fleet_dashboard/__init__.py` | `tests/sanity/fleet/__init__.py` | `git mv` |  |
| `tests/sanity/fleet_dashboard/contract.py` | `tests/sanity/fleet/contract.py` | `git mv` |  |
| `tests/sanity/fleet_dashboard/test_db_sanity.py` | `tests/sanity/fleet/test_golden_validation.py` | `git mv` |  |
| `tests/sanity/hosen_status_dashboard/__init__.py` | `tests/sanity/hosen_status/__init__.py` | `git mv` |  |
| `tests/sanity/hosen_status_dashboard/conftest.py` | `tests/sanity/hosen_status/conftest.py` | `git mv` |  |
| `tests/sanity/hosen_status_dashboard/test_screen1_sanity.py` | `tests/sanity/hosen_status/test_screen1_sanity.py` | `git mv` |  |
| `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py` | `tests/sanity/hosen_status/test_screen2_sanity.py` | `git mv` |  |
| `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` | `tests/sanity/hosen_status/test_screen3_sanity.py` | `git mv` |  |
| `tests/sanity/hosen_status_dashboard/test_screen4_sanity.py` | `tests/sanity/hosen_status/test_screen4_sanity.py` | `git mv` |  |
| `tests/sanity/marsal_dashboard/__init__.py` | `tests/sanity/marsal/__init__.py` | `git mv` |  |
| `tests/sanity/marsal_dashboard/conftest.py` | `tests/sanity/marsal/conftest.py` | `git mv` |  |
| `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` | `tests/sanity/marsal/test_dashboard_sanity.py` | `git mv` |  |
| `tests/sanity/marsal_dashboard/yaml_screen.py` | `tests/sanity/marsal/yaml_screen.py` | `git mv` |  |
| `tests/sanity/public_inquiries_dashboard/__init__.py` | `tests/sanity/public_inquiries/__init__.py` | `git mv` |  |
| `tests/sanity/public_inquiries_dashboard/conftest.py` | `tests/sanity/public_inquiries/conftest.py` | `git mv` |  |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py` | `tests/sanity/public_inquiries/test_data_validation.py` | `git mv` |  |
| `tests/sanity/rescue_capabilities_dashboard/conftest.py` | `tests/sanity/rescue_capabilities/conftest.py` | `git mv` |  |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` | `tests/sanity/rescue_capabilities/test_screen_sanity.py` | `git mv` |  |
| `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py` | `tests/unit/test_rescue_capabilities_yaml_schema.py` | `git mv` |  |
| `tests/sanity/status_picture_dashboard/__init__.py` | Removed | `git rm` | Empty duplicate initializer; alerts_analysis initializer remains. |
| `tests/sanity/status_picture_dashboard/conftest.py` | `tests/sanity/alerts_analysis/conftest.py` | `git mv` |  |
| `tests/sanity/status_picture_dashboard/test_status_picture_validation.py` | `tests/sanity/alerts_analysis/test_status_picture_validation.py` | `git mv` |  |
| `tests/sanity/test_portal_navigation.py` | `tests/ui/portal/test_portal_navigation.py` | `git mv` |  |
| `tests/ui/alerts_analysis_dashboard/__init__.py` | `tests/ui/alerts_analysis/__init__.py` | `git mv` |  |
| `tests/ui/alerts_analysis_dashboard/conftest.py` | `tests/ui/alerts_analysis/conftest.py` | `git mv` |  |
| `tests/ui/alerts_analysis_dashboard/population_snapshot.py` | `tests/ui/alerts_analysis/population_snapshot.py` | `git mv` |  |
| `tests/ui/alerts_analysis_dashboard/test_dashboard_smoke.py` | `tests/ui/alerts_analysis/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/alerts_analysis_dashboard/test_db_parity.py` | `tests/e2e/alerts_analysis/test_db_parity.py` | `git mv` |  |
| `tests/ui/alerts_analysis_dashboard/test_population_invariants.py` | `tests/ui/alerts_analysis/test_population_invariants.py` | `git mv` |  |
| `tests/ui/authorities_status_dashboard/__init__.py` | `tests/ui/authorities_status/__init__.py` | `git mv` |  |
| `tests/ui/authorities_status_dashboard/conftest.py` | `tests/ui/authorities_status/conftest.py` | `git mv` |  |
| `tests/ui/authorities_status_dashboard/test_dashboard_smoke.py` | `tests/ui/authorities_status/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/credit_consumption_dashboard/__init__.py` | `tests/ui/credit_consumption/__init__.py` | `git mv` |  |
| `tests/ui/credit_consumption_dashboard/conftest.py` | `tests/ui/credit_consumption/conftest.py` | `git mv` |  |
| `tests/ui/credit_consumption_dashboard/test_dashboard_smoke.py` | `tests/ui/credit_consumption/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/fleet_dashboard/conftest.py` | `tests/ui/fleet/conftest.py` | `git mv` |  |
| `tests/ui/fleet_dashboard/dashboard_validation.py` | `tests/ui/fleet/dashboard_validation.py` | `git mv` |  |
| `tests/ui/fleet_dashboard/test_dashboard_filters.py` | `tests/ui/fleet/test_dashboard_filters.py` | `git mv` |  |
| `tests/ui/fleet_dashboard/test_dashboard_smoke.py` | `tests/ui/fleet/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/hosen_status_dashboard/__init__.py` | `tests/ui/hosen_status/__init__.py` | `git mv` |  |
| `tests/ui/hosen_status_dashboard/conftest.py` | `tests/ui/hosen_status/conftest.py` | `git mv` |  |
| `tests/ui/hosen_status_dashboard/test_dashboard_smoke.py` | `tests/ui/hosen_status/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/life_saving_guidelines_dashboard/__init__.py` | `tests/ui/life_saving_guidelines/__init__.py` | `git mv` |  |
| `tests/ui/life_saving_guidelines_dashboard/conftest.py` | `tests/ui/life_saving_guidelines/conftest.py` | `git mv` |  |
| `tests/ui/life_saving_guidelines_dashboard/test_dashboard_smoke.py` | `tests/ui/life_saving_guidelines/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/marsal_dashboard/__init__.py` | `tests/ui/marsal/__init__.py` | `git mv` |  |
| `tests/ui/marsal_dashboard/conftest.py` | `tests/ui/marsal/conftest.py` | `git mv` |  |
| `tests/ui/marsal_dashboard/test_dashboard_smoke.py` | `tests/ui/marsal/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/mass_events_dashboard/__init__.py` | `tests/ui/mass_events/__init__.py` | `git mv` |  |
| `tests/ui/mass_events_dashboard/conftest.py` | `tests/ui/mass_events/conftest.py` | `git mv` |  |
| `tests/ui/mass_events_dashboard/test_dashboard_smoke.py` | `tests/ui/mass_events/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/maya_system_dashboard/__init__.py` | `tests/ui/maya_system/__init__.py` | `git mv` |  |
| `tests/ui/maya_system_dashboard/conftest.py` | `tests/ui/maya_system/conftest.py` | `git mv` |  |
| `tests/ui/maya_system_dashboard/test_dashboard_smoke.py` | `tests/ui/maya_system/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/power_outages_dashboard/__init__.py` | `tests/ui/power_outages/__init__.py` | `git mv` |  |
| `tests/ui/power_outages_dashboard/conftest.py` | `tests/ui/power_outages/conftest.py` | `git mv` |  |
| `tests/ui/power_outages_dashboard/test_dashboard_smoke.py` | `tests/ui/power_outages/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/public_inquiries_dashboard/__init__.py` | `tests/ui/public_inquiries/__init__.py` | `git mv` |  |
| `tests/ui/public_inquiries_dashboard/conftest.py` | `tests/ui/public_inquiries/conftest.py` | `git mv` |  |
| `tests/ui/public_inquiries_dashboard/test_dashboard_smoke.py` | `tests/ui/public_inquiries/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/public_shelters_dashboard/__init__.py` | `tests/ui/public_shelters/__init__.py` | `git mv` |  |
| `tests/ui/public_shelters_dashboard/conftest.py` | `tests/ui/public_shelters/conftest.py` | `git mv` |  |
| `tests/ui/public_shelters_dashboard/test_dashboard_smoke.py` | `tests/ui/public_shelters/test_dashboard_smoke.py` | `git mv` |  |
| `tests/ui/rescue_capabilities_dashboard/__init__.py` | `tests/ui/rescue_capabilities/__init__.py` | `git mv` |  |
| `tests/ui/rescue_capabilities_dashboard/conftest.py` | `tests/ui/rescue_capabilities/conftest.py` | `git mv` |  |
| `tests/ui/rescue_capabilities_dashboard/test_dashboard_smoke.py` | `tests/ui/rescue_capabilities/test_dashboard_smoke.py` | `git mv` |  |

## Scripts and Probes

| Old path | New path | Operation | Notes |
| --- | --- | --- | --- |
| `db.py` | `scripts/import_excel_to_sql.py` | `git mv` | Adjust repository-root calculation. |
| `result/_probe_credit_titles.py` | `scripts/probes/_probe_credit_titles.py` | `local move` | Ignored local file; remains ignored. Do not git add. |

## Tests Split Out of Mixed Files

Move the original file with `git mv` to the destination listed above. Then transfer only the listed test functions, with their decorators and docstrings, into the new file and remove them from the original. Each test exists once. Preserve all markers.

| Original test | Final test |
| --- | --- |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_appears_on_hover` | `tests/ui/fleet/test_chart_tooltips_ui.py::test_chart_tooltip_appears_on_hover` |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_dismisses_on_leave` | `tests/ui/fleet/test_chart_tooltips_ui.py::test_chart_tooltip_dismisses_on_leave` |
| `tests/e2e/test_chart_validation.py::test_chart_is_visible` | `tests/ui/fleet/test_chart_ui.py::test_chart_is_visible` |
| `tests/e2e/test_chart_validation.py::test_charts_remain_visible_after_filter` | `tests/ui/fleet/test_chart_ui.py::test_charts_remain_visible_after_filter` |
| `tests/e2e/test_data_invariants.py::test_ui_in_use_not_exceeds_total` | `tests/ui/fleet/test_data_invariants_ui.py::test_ui_in_use_not_exceeds_total` |
| `tests/e2e/test_table_validation.py::test_tab_table_row_count_matches_kpi` | `tests/ui/fleet/test_table_ui.py::test_tab_table_row_count_matches_kpi` |
| `tests/e2e/test_table_validation.py::test_table_row_click_cross_filters_dashboard` | `tests/ui/fleet/test_table_ui.py::test_table_row_click_cross_filters_dashboard` |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_summary_balances` | `tests/unit/test_fleet_golden_integrity.py::test_summary_balances` |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_breakdowns_integrity` | `tests/unit/test_fleet_golden_integrity.py::test_breakdowns_integrity` |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_vehicle_category_rates` | `tests/unit/test_fleet_golden_integrity.py::test_vehicle_category_rates` |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_credited_vehicles_ledger` | `tests/unit/test_fleet_golden_integrity.py::test_credited_vehicles_ledger` |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_export_page_opens` | `tests/ui/credit_consumption/test_export_navigation.py::test_export_page_opens` |

All other tests retain their function names and parameter identifiers. The fleet drilldown tests remain together in `tests/e2e/fleet/test_chart_drilldown.py` because every one uses database-backed setup or compares against database results. Database-only invariant tests remain in `tests/e2e/fleet/test_data_invariants.py` because they validate the live database.

## Root Test Configuration

| Current location | Final location | Content |
| --- | --- | --- |
| `conftest.py` | `conftest.py` | Plugin registration; no duplicated fixtures or hooks |
| `conftest.py` | `tests/plugins/reporting.py` | Run initialization, launch metadata, CSV and ReportPortal reporting |
| `conftest.py` | `tests/plugins/browser.py` | Browser, authentication, session page, video, and `--video` |
| `conftest.py` | `tests/plugins/diagnostics.py` | Failure screenshots, traces, and test report hook |
| `pytest_plugins` in `tests/sanity/rescue_capabilities_dashboard/conftest.py` | `pytest_plugins` in root `conftest.py` | Register existing `tests.helpers.sanity_yaml.plugin` at the root |

## Unchanged Locations

The following existing files remain at their current paths:

- `data/fleet/db_sanity_all.yaml`
- `data/fleet/filter_matrix.json`
- `data/fleet/filters.json`
- `data/portal/catalog.yaml`
- `data/raw/[DIM].[Vehicle].xlsx`
- `data/raw/[FACT].[SigningReturnVehicle].xlsx`
- `data/raw/[FACT].[VehicleFlow].xlsx`
- `db/__init__.py`
- `db/clients/__init__.py`
- `db/clients/fleet.py`
- `db/connection.py`
- `db/queries/__init__.py`
- `pages/alerts_analysis/page.py`
- `pages/alerts_analysis/population_page.py`
- `pages/authorities_status/common.py`
- `pages/authorities_status/js/` (all 72 JavaScript assets, listed individually in `name-mapping.json`)
- `pages/authorities_status/page.py`
- `pages/authorities_status/screen1.py`
- `pages/authorities_status/screen2.py`
- `pages/authorities_status/screen3.py`
- `pages/authorities_status/screen4.py`
- `pages/authorities_status/screen5.py`
- `pages/authorities_status/screen6.py`
- `pages/authorities_status/screen7.py`
- `pages/hosen_status/page.py`
- `pages/life_saving_guidelines/page.py`
- `pages/marsal/page.py`
- `pages/mass_events/page.py`
- `pages/maya_system/page.py`
- `pages/portal/__init__.py`
- `pages/power_outages/page.py`
- `pages/public_inquiries/page.py`
- `pages/public_shelters/page.py`
- `pages/rescue_capabilities/page.py`
- `pages/secondary_auth.py`
- `tests/helpers/__init__.py`
- `tests/helpers/dashboard_fixture.py`
- `tests/helpers/db_parity_engine.py`
- `tests/helpers/sanity_yaml/__init__.py`
- `tests/helpers/sanity_yaml/compare.py`
- `tests/helpers/sanity_yaml/loader.py`
- `tests/helpers/sanity_yaml/normalize.py`
- `tests/helpers/sanity_yaml/plugin.py`
- `tests/helpers/sanity_yaml/schema.py`
- `tests/sanity/__init__.py`
- `tests/unit/data/sanity_comparison_cases.json`
- `tests/unit/test_authorities_fallback_readers.py`
- `tests/unit/test_chart_shape.py`
- `tests/unit/test_core_public_imports.py`
- `tests/unit/test_db_parity_engine.py`
- `tests/unit/test_failure_screenshot.py`
- `tests/unit/test_gauge_scale.py`
- `tests/unit/test_kpi_normalize.py`
- `tests/unit/test_load_budget.py`
- `tests/unit/test_page_reader_errors.py`
- `tests/unit/test_population_page.py`
- `tests/unit/test_public_inquiries_chart_host.py`
- `tests/unit/test_public_inquiries_grid_binding.py`
- `tests/unit/test_public_inquiries_grid_wait.py`
- `tests/unit/test_report_descriptions.py`
- `tests/unit/test_run_report_timing.py`
- `tests/unit/test_sanity_comparison_unification.py`
- `tests/unit/test_scope_host.py`
- `tests/unit/test_shared_powerbi_actions.py`
- `tests/unit/test_validation_step.py`
- `tests/unit/test_verify_freshness_stdout.py`
- `tests/unit/test_virtual_grid_public_api.py`
- `tests/unit/test_visual_state.py`
- `tests/unit/test_visual_table_bounds.py`
- `tests/unit/test_visual_table_hit.py`
- `tests/unit/test_visual_table_rows.py`

`browser_session.py`, `core/`, `reports/`, `config/`, shared secondary authentication, raw data, generated results, historical specifications, and specification-tooling scripts also remain in place. Class names, fixture names, test function names, environment variables, portal search terms, and YAML keys and values are preserved.

This mapping was refreshed against commit `967239e`. The Authorities Status files added by feature 086 already conform to the proposed convention and remain in place. The proposed rename of `db/clients/alerts.py` to `db/clients/alerts_analysis.py` was added to satisfy FR-001.

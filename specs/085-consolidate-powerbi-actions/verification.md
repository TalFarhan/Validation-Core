# Verification: Consolidate Generic Power BI Actions

## Initial state

Branch `085-consolidate-powerbi-actions`, base commit `4f3c4d6`. The working tree contained uncommitted changes before this implementation. Those changes are preserved.

## Delivery step 1: Inventory and baseline

Inventory reconciled in [comparison.md](comparison.md). Baseline saved in [baseline.json](baseline.json): 291 passed, 3 failed, and 183 live tests not run. A previous full live run took nearly nine hours.

Offline results (`result/085-baseline-offline.xml`): 290 passed, 3 failed, 0 errors, 0 skipped. 293 existing tests match the baseline; 0 new tests.

| Test identifier | Baseline result | Current result | Explanation | Resolution |
| --- | --- | --- | --- | --- |
| None | — | — | No changes from the baseline. The three existing unit failures were present before implementation. | — |

Live dashboard suites and fleet smoke tests were not run for this step; live verification remains outstanding.

## Delivery step 2: Public virtual grid API

Exposed `scroll_grid` and `wait_for_grid_paint`, migrated authorities status, and added the private-import check.

Offline results (`result/085-step2-offline.xml`): 305 passed, 3 failed, 0 errors, 0 skipped. 283 existing tests match the baseline; 25 new tests.

| Test identifier | Baseline result | Current result | Explanation | Resolution |
| --- | --- | --- | --- | --- |
| None | — | — | No changes from the baseline. The three existing unit failures were present before implementation. | — |

Live dashboard suites and fleet smoke tests were not run for this step; live verification remains outstanding.

## Delivery step 3: Overlay dismissal

Consolidated overlay dismissal in ReportShell. Retained dashboard wrappers delegate to the shared method.

Offline results (`result/085-step3-offline.xml`): 328 passed, 3 failed, 0 errors, 0 skipped. 283 existing tests match the baseline; 48 new tests.

| Test identifier | Baseline result | Current result | Explanation | Resolution |
| --- | --- | --- | --- | --- |
| None | — | — | No changes from the baseline. The three existing unit failures were present before implementation. | — |

Live dashboard suites and fleet smoke tests were not run for this step; live verification remains outstanding.

## Delivery step 4: Input filling

Consolidated input lookup and filling in core/components/input.py.

Offline results (`result/085-step4-offline.xml`): 356 passed, 3 failed, 0 errors, 0 skipped. 283 existing tests match the baseline; 76 new tests.

| Test identifier | Baseline result | Current result | Explanation | Resolution |
| --- | --- | --- | --- | --- |
| None | — | — | No changes from the baseline. The three existing unit failures were present before implementation. | — |

Live dashboard suites and fleet smoke tests were not run for this step; live verification remains outstanding.

## Delivery step 5: Visual containers

Consolidated visual container lookup in core/components/visual.py. A local browser check also confirmed ancestor lookup and browser-side marking.

Offline results (`result/085-step5-offline.xml`): 408 passed, 3 failed, 0 errors, 0 skipped. 283 existing tests match the baseline; 128 new tests.

| Test identifier | Baseline result | Current result | Explanation | Resolution |
| --- | --- | --- | --- | --- |
| None | — | — | No changes from the baseline. The three existing unit failures were present before implementation. | — |

Live dashboard suites and fleet smoke tests were not run for this step; live verification remains outstanding.

## Delivery step 6: KPI reading

Consolidated KPI reading in core/components/kpi.py. The existing gauge test now patches the shared module and retains its assertions.

Offline results (`result/085-step6-offline.xml`): 449 passed, 3 failed, 0 errors, 0 skipped. 283 existing tests match the baseline; 169 new tests.

| Test identifier | Baseline result | Current result | Explanation | Resolution |
| --- | --- | --- | --- | --- |
| None | — | — | No changes from the baseline. The three existing unit failures were present before implementation. | — |

Live dashboard suites and fleet smoke tests were not run for this step; live verification remains outstanding.

## Delivery step 7: Secondary authentication

Consolidated secondary authentication dispatch in ReportShell; the existing sign-in flow remains in pages/secondary_auth.py.

Offline results (`result/085-step7-offline.xml`): 461 passed, 3 failed, 0 errors, 0 skipped. 283 existing tests match the baseline; 181 new tests.

| Test identifier | Baseline result | Current result | Explanation | Resolution |
| --- | --- | --- | --- | --- |
| None | — | — | No changes from the baseline. The three existing unit failures were present before implementation. | — |

Live dashboard suites and fleet smoke tests were not run for this step; live verification remains outstanding.

## Delivery step 8: Final audit

Final offline runs: `result/085-final-offline.xml` (470 passed, 3 failed) and `result/085-final-rescue-offline.xml` (1 passed). Final live fleet run: `result/085-final-fleet-smoke.xml` (11 passed, 0 failed), covering five filter tests and six smoke tests.

| Test identifier | Baseline result | Current result | Explanation | Resolution |
| --- | --- | --- | --- | --- |
| None | — | — | No differences among tests executed both before and after implementation. | — |

294 previously executed tests have the same result, including the three pre-existing unit failures: two in `tests/unit/test_failure_screenshot.py` and one in `tests/unit/test_report_descriptions.py`. 181 new offline tests were added and passed. Ten live fleet tests ran for the first time in this implementation and passed.

The full live suite was not run before or after implementation. The previous full live run took nearly nine hours. Each delivery step was verified offline before the next step; the fleet suite was run once at the end. Therefore the full baseline and per-step live verification tasks remain unchecked.

**Tests and artifacts.** The only change to an existing test moves the `extract_gauge_scale` patch in `tests/unit/test_page_reader_errors.py` to `core/components/kpi.py`, where the gauge is now read. Its assertions and expected data are unchanged. No reporting code changed. The final live fleet run produced `report.html`, `run.csv`, per-test `steps.csv` files, and logs in `result/runs/20261227_092126/`. Screenshots and traces are failure artifacts; no live fleet test failed, so their generation was not observed in this run.

**Architecture.** Each of the five generic actions has one shared implementation. Retained dashboard methods delegate to it. Portal login, authentication inputs, specialized popup controls, and dashboard-specific chart, grid, and chip selection remain with their original owners, as recorded in [comparison.md](comparison.md). `core/` does not import `pages/`, the changed modules import successfully, and `tests/unit/test_core_public_imports.py` passes. The final review restored the original early return in authorities `_section` and the original missing result of Marsal `_metric_card_number`.

## Combined live verification

All suites ran sequentially on branch `087-improve-project-navigation` after features 083–086 were combined. The delivery steps had already been implemented together, so this combined verification covers each step's suites.

| Suite | Result | Evidence |
| --- | --- | --- |
| Unit and sanity YAML helpers | 555 passed, 3 failed | `result/stage4/unit-final.xml`, `result/runs/20261228_120031/` |
| Hosen status | 5 passed | `result/stage4/hosen.xml` (`result/runs/20261227_140933/`) for screens 1–3; `result/stage4/hosen-remaining.xml` (`result/runs/20261227_203910/`) for screen 4 and UI |
| Authorities status | 7 passed, 1 failed | `result/stage4/authorities.xml`, `result/runs/20261227_204852/` |
| Rescue capabilities sanity | 6 passed | `result/stage4/rescue-sanity-rerun.xml`, `result/runs/20261228_075647/` |
| Rescue capabilities UI | 1 passed | `result/stage4/rescue-ui.xml`, `result/runs/20261227_211706/` |
| Credit consumption | 7 passed | `result/stage4/credit-rerun2.xml`, `result/runs/20261228_100520/` |
| Marsal | 2 passed | `result/stage4/marsal-rerun.xml`, `result/runs/20261228_080700/` |
| Portal navigation | 2 passed | `result/stage4/portal-rerun2.xml`, `result/runs/20261228_085921/` |
| Public inquiries | 11 passed | `result/stage4/public-inquiries.xml`, `result/runs/20261227_213650/` |
| Secondary-auth dashboards and power outages | 1 passed, 4 errors | `result/stage4/secondary-auth-rerun.xml`, `result/runs/20261228_083617/` |
| Status picture | 3 passed, 1 failed | `result/stage4/status-picture-rerun.xml`, `result/runs/20261228_085218/` |
| Alerts analysis sanity | 14 passed | `result/stage4/alerts-sanity-rerun4.xml`, `result/runs/20261228_094552/` |
| Alerts analysis UI | 6 passed, 1 failed, 1 skipped | `result/stage4/alerts-ui-rerun.xml`, `result/runs/20261228_100131/` |
| Fleet UI | 11 passed | `result/stage4/fleet-ui-rerun.xml`, `result/runs/20261228_082658/` |
| Fleet sanity | 10 passed | `result/stage4/fleet-sanity-rerun.xml`, `result/runs/20261228_083116/` |
| End-to-end | 82 passed, 6 failed, 3 skipped | `result/stage4/e2e-rerun2.xml`, `result/runs/20261228_105658/` |
| End-to-end tooltip rerun | 13 passed, 1 failed | `result/stage4/e2e-tooltips-rerun.xml`, `result/runs/20261228_114928/` |

The combined result contains 743 tests: 726 passed, 9 failed, 4 errors, and 4 skipped. Every collected test has a result (737 in the main collection and 6 in the separate rescue sanity suite). The per-test source of each result is in `result/stage4/final-results.json`.

Alerts sanity and UI ran in separate sessions. Running them in one session leaves the district chart on the יישוב hierarchy level from the sanity tests, so the UI tests cannot find התרעות לפי מחוז. The same reuse behavior exists in the original code. The first end-to-end run (`result/stage4/e2e.xml`) was invalidated by an overnight DNS outage and is superseded.

Aggregate JUnit files: `result/085-final-main.xml` and `result/085-final-rescue.xml`. `baseline.json` remains incomplete because the pre-change code is no longer the working tree; `specs/083-unify-sanity-comparison/baseline.json` is the reference for live tests that had no baseline result.

### Changes from the baseline

294 existing tests have the same result. 266 tests added after the baseline all passed.

| Test identifier | Baseline result | Current result | Explanation | Resolution |
| --- | --- | --- | --- | --- |
| `tests/e2e/test_chart_drilldown.py::test_drill_up_returns_to_unit_level` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_drilldown.py::test_expand_hierarchy_changes_unit_chart_labels` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_drilldown.py::test_tooltip_expand_shows_sub_unit_children` | not run | failed | An ineffective tooltip drilldown click is no longer skipped. | Left failing; exposed by 084. |
| `tests/e2e/test_chart_drilldown.py::test_unit_drilldown_children_sum_to_parent` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_drilldown.py::test_unit_drilldown_respects_active_filters` | not run | failed | Same SubUnit label mismatch as the 083 baseline. | Pre-existing; left failing. |
| `tests/e2e/test_chart_drilldown.py::test_unit_drilldown_sub_units_match_db` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_drilldown.py::test_unit_expand_control_enabled_or_skip` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_appears_on_hover[category]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_appears_on_hover[source]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_appears_on_hover[unit]` | not run | failed | Same tooltip timeout as the 083 baseline. | Pre-existing; left failing. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_appears_on_hover[withdrawal]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_dismisses_on_leave[category]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_dismisses_on_leave[source]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_dismisses_on_leave[unit]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_dismisses_on_leave[withdrawal]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_matches_db_after_filter[source]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_matches_db_after_filter[unit]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_matches_db_after_filter[withdrawal]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_segment_matches_db[source]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_segment_matches_db[unit]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_tooltips.py::test_chart_tooltip_segment_matches_db[withdrawal]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_category_chart_db_distinct_count` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_chart_is_visible[category]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_chart_is_visible[source]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_chart_is_visible[unit]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_chart_is_visible[withdrawal]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_chart_labels_match_db[source]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_chart_labels_match_db[unit]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_chart_labels_match_db_after_filter[source]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_chart_labels_match_db_after_filter[unit]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_charts_remain_visible_after_filter` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_source_chart_db_distinct_count` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_unit_chart_db_distinct_count` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_chart_validation.py::test_withdrawal_chart_db_distinct_count` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_data_invariants.py::test_db_allocated_comes_from_fact_table` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_data_invariants.py::test_db_category_breakdown_sums_to_total` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_data_invariants.py::test_db_in_use_not_exceeds_total` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_data_invariants.py::test_db_source_breakdown_sums_to_in_use` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_data_invariants.py::test_db_unit_breakdown_sums_to_in_use` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_data_invariants.py::test_db_withdrawal_reason_breakdown_sums_to_withdrawn` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_data_invariants.py::test_db_withdrawn_comes_from_fact_table` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_data_invariants.py::test_ui_in_use_not_exceeds_total` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_edge_cases.py::test_allocated_kpi_matches_fact_vehicle_flow` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_edge_cases.py::test_clear_filters_restores_db_baseline` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_edge_cases.py::test_extreme_filter_narrows_all_kpis` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_edge_cases.py::test_page_refresh_restores_baseline_kpis` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_edge_cases.py::test_withdrawn_kpi_matches_fact_signing_return` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_edge_cases.py::test_zero_count_filter_shows_zero_kpi` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_combined_filter_all_kpis_match_db[{'district': 'dan', 'category': 'truck'}]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_combined_filter_all_kpis_match_db[{'district': 'dan', 'source': 'organic'}]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_combined_filter_all_kpis_match_db[{'district': 'north', 'category': 'truck', 'source': 'transport_center'}]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_combined_filter_all_kpis_match_db[{'district': 'south', 'sub_unit': 'south'}]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_north_truck_transport_center_matches_db[allocated]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_north_truck_transport_center_matches_db[in_use]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_north_truck_transport_center_matches_db[total]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_north_truck_transport_center_matches_db[withdrawn]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_single_filter_all_kpis_match_db[{'category': 'truck'}]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_single_filter_all_kpis_match_db[{'district': 'dan'}]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_single_filter_all_kpis_match_db[{'district': 'north'}]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_single_filter_all_kpis_match_db[{'district': 'south'}]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_single_filter_all_kpis_match_db[{'source': 'organic'}]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_single_filter_all_kpis_match_db[{'source': 'transport_center'}]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_filter_matrix.py::test_south_sub_unit_matches_db` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_dashboard_kpi_baseline_matches_db` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[allocated-dan]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[allocated-north]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[allocated-south]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[in_use-dan]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[in_use-north]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[in_use-south]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[total-dan]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[total-north]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[total-south]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[withdrawn-dan]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[withdrawn-north]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_district_kpi_matches_db[withdrawn-south]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_filtered_kpis_match_db_get_dashboard_kpis[allocated]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_filtered_kpis_match_db_get_dashboard_kpis[in_use]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_filtered_kpis_match_db_get_dashboard_kpis[total]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_kpi_validation.py::test_filtered_kpis_match_db_get_dashboard_kpis[withdrawn]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_table_validation.py::test_filtered_tab_count_matches_db` | not run | passed | No baseline result; 083 baseline: failed. | None needed. |
| `tests/e2e/test_table_validation.py::test_tab_kpi_matches_db[all]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_table_validation.py::test_tab_kpi_matches_db[allocated]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_table_validation.py::test_tab_kpi_matches_db[in_use]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_table_validation.py::test_tab_kpi_matches_db[withdrawn]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/e2e/test_table_validation.py::test_tab_table_row_count_matches_kpi[all]` | not run | skipped | Existing skip condition. | Unchanged. |
| `tests/e2e/test_table_validation.py::test_tab_table_row_count_matches_kpi[allocated]` | not run | passed | No baseline result; 083 baseline: skipped. | None needed. |
| `tests/e2e/test_table_validation.py::test_tab_table_row_count_matches_kpi[in_use]` | not run | skipped | Existing skip condition. | Unchanged. |
| `tests/e2e/test_table_validation.py::test_tab_table_row_count_matches_kpi[withdrawn]` | not run | passed | No baseline result; 083 baseline: skipped. | None needed. |
| `tests/e2e/test_table_validation.py::test_table_row_click_cross_filters_dashboard` | not run | skipped | Existing skip condition. | Unchanged. |
| `tests/e2e/test_table_validation.py::test_vehicle_search_matches_db` | not run | passed | No baseline result; 083 baseline: failed. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_alerted_population_by_settlement_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_alerts_by_date_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_alerts_by_hour_daily_avg_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_alerts_by_hour_sum_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_filtered_population_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_global_metrics_match_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_mahoz_daily_avg_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_mahoz_sum_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_nafa_daily_avg_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_nafa_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_rashut_daily_avg_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_rashut_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_yeshuv_daily_avg_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_yeshuv_matches_db` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py::test_authorities_screen1_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py::test_authorities_screen2_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py::test_authorities_screen3_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py::test_authorities_screen4_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py::test_authorities_screen5_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py::test_authorities_screen6_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py::test_authorities_screen7_matches_golden` | not run | failed | Same 4,700 vs 4770 data mismatch as the original code. | Pre-existing; left failing. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_daily_alerts_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_daily_trends_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_expenses_by_authority_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_export_page_opens` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_export_table_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_kpi_metrics_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_breakdowns_integrity` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_credited_vehicles_ledger` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_summary_balances` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_category_actuals_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_credit_reasons_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_credited_ledger_rows` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_pull_source_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_summary_kpis_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_unit_breakdown_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_vehicle_category_rates` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/hosen_status_dashboard/test_screen1_sanity.py::test_hosen_screen1_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py::test_hosen_screen2_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py::test_hosen_screen3_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/hosen_status_dashboard/test_screen4_sanity.py::test_hosen_screen4_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen1_charts_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen1_filters_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen1_kpi_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen2_filters_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen2_investigation_rows_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen3_distributions_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen3_filters_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen3_surveys_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen4_feedback_rows_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen4_filters_match_golden` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-graph_1_2026]` | not run | passed | No baseline result; 083 baseline: failed. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-graph_2_2027]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-summary_cards]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-tabs-mihaletz_02]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-tabs-saar]` | not run | passed | No baseline result; 083 baseline: failed. | None needed. |
| `tests/sanity/status_picture_dashboard/test_status_picture_validation.py::test_screen_1_alerts_by_category` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/status_picture_dashboard/test_status_picture_validation.py::test_screen_1_filtered_metrics` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/status_picture_dashboard/test_status_picture_validation.py::test_screen_1_global_metrics` | not run | passed | No baseline result; 083 baseline: error. | None needed. |
| `tests/sanity/status_picture_dashboard/test_status_picture_validation.py::test_screen_1_top_settlements` | not run | failed | Tied settlement names differ from golden data; also failed before the refactor. | Pre-existing; left failing. |
| `tests/sanity/test_portal_navigation.py::test_all_dashboards_load_from_catalog` | not run | passed | No baseline result; 083 baseline: failed. | None needed. |
| `tests/sanity/test_portal_navigation.py::test_portal_login_and_shell_navigation` | not run | passed | No baseline result; 083 baseline: failed. | None needed. |
| `tests/ui/alerts_analysis_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/alerts_analysis_dashboard/test_db_parity.py::test_alerts_db_parity_last_30_days` | not run | skipped | Existing skip condition. | Unchanged. |
| `tests/ui/alerts_analysis_dashboard/test_population_invariants.py::test_clear_restores_population_snapshot` | not run | failed | Same invalid range-input selector as the 083 baseline. | Pre-existing; left failing. |
| `tests/ui/alerts_analysis_dashboard/test_population_invariants.py::test_day_plus_night_equals_untoggled_sum` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/alerts_analysis_dashboard/test_population_invariants.py::test_hour_date_and_district_sums_match` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/alerts_analysis_dashboard/test_population_invariants.py::test_population_cards_within_total` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/alerts_analysis_dashboard/test_population_invariants.py::test_population_suite_opens_second_page` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/alerts_analysis_dashboard/test_population_invariants.py::test_settlement_series_match_legend` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/authorities_status_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/credit_consumption_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/fleet_dashboard/test_dashboard_filters.py::test_basic_district_and_category_filtering` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/fleet_dashboard/test_dashboard_filters.py::test_cascading_dropdown_dependency` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/fleet_dashboard/test_dashboard_filters.py::test_clear_filter_functionality_restoration` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/fleet_dashboard/test_dashboard_filters.py::test_cross_category_filter_aggregation` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/fleet_dashboard/test_dashboard_filters.py::test_tab_navigation_functionality` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/fleet_dashboard/test_dashboard_smoke.py::test_all_charts_visible_on_load` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/fleet_dashboard/test_dashboard_smoke.py::test_dashboard_loads_all_kpi_cards` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/fleet_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/fleet_dashboard/test_dashboard_smoke.py::test_iframe_and_filters_visible` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/fleet_dashboard/test_dashboard_smoke.py::test_vehicle_table_visible_on_load` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/hosen_status_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/life_saving_guidelines_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | error | Same setup error as the 083 baseline. | Pre-existing; left failing. |
| `tests/ui/marsal_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/mass_events_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | error | Same setup error as the 083 baseline. | Pre-existing; left failing. |
| `tests/ui/maya_system_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | error | Same setup error as the 083 baseline. | Pre-existing; left failing. |
| `tests/ui/power_outages_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/public_inquiries_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/public_shelters_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | error | Same setup error as the 083 baseline. | Pre-existing; left failing. |
| `tests/ui/rescue_capabilities_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |

### Private imports

Remaining cross-module private imports were replaced with public names. A scan of the repository found no remaining private cross-module imports.

### Step coverage

| Step | Verification |
| --- | --- |
| 2 Public virtual grid API | Unit, authorities status, and fleet UI suites above. |
| 3 Overlay dismissal | Unit, fleet UI, and all affected sanity, UI, and end-to-end suites above. |
| 4 Input filling | Unit, fleet UI, and affected sanity and UI suites above. |
| 5 Visual containers | Unit, fleet UI, and all affected sanity, UI, and end-to-end suites above. |
| 6 KPI reading | Unit, fleet UI, and all affected sanity, UI, and end-to-end suites above. |
| 7 Secondary authentication | Unit, portal, power outages, the four gated dashboards, and fleet UI suites above. |

Fleet UI passed 11 of 11. The steps were verified together after implementation, so per-step live verification before each following step cannot be shown.

---
description: "Task list for ReportPortal test descriptions and step logs"
---

# Tasks: ReportPortal Test Descriptions and Step Logs

**Input**: Design documents from `specs/057-rp-test-descriptions/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/, quickstart.md

**Tests**: The spec requests two checks, so they are tasks. `tests/unit/test_validation_step.py` covers the step wrapper (FR-011, contract §4). `tests/unit/test_report_descriptions.py` is the offline four-label audit (FR-015, SC-001) and is written in Polish after every `test_*` docstring exists, so the audit passes when it is added. Fleet smoke is mandatory because `tests/ui/fleet_dashboard/` is edited (Constitution III), even though `core/portal` and page objects are not.

**Organization**: US1 fills Description (docstrings only). US2 wraps real phases for multi-step files. US3 adds exactly one step on single-action unit and smoke tests. Same-file US2/US3 tasks run only after that file's US1 task, and they must not rewrite the docstring or the assertions.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no unfinished dependency)
- **[Story]**: US1 (Description), US2 (ALL LOGS phases), US3 (one honest step)
- Exact file paths are included in each description

## Path conventions

- Step storage: `reports/test_run_report.py` (`validation_step`, no ReportPortal import)
- ReportPortal bridge: repository-root `conftest.py` only
- Tests: `tests/e2e/`, `tests/sanity/`, `tests/ui/`, `tests/unit/`
- Do not edit `core/`, `pages/`, `db/`, `data/`, `pytest.ini`, or suite `conftest.py` files

## Scope rules (every story task)

- Section labels, in order: `Objective:`, `Preconditions / Active Filters:`, `Test Steps:`, `Expected Result:`. Contract: `specs/057-rp-test-descriptions/contracts/test-description-and-steps.md`.
- The existing one-line docstring, when present, stays the Objective claim.
- Hebrew only as a quoted UI, YAML, or warehouse token the test already uses.
- Helpers not named `test_*` keep their current docstrings.
- `validation_step` comes from `reports.test_run_report`. Phase sentences follow `specs/057-rp-test-descriptions/data-model.md`. Do not import `reportportal_client` or call `rp_logger` from a test.
- Do not change assertion expressions, expected values, locators, call arguments, or statement order. Wrapping an existing block is the only control-flow change.
- Do not add `sleep`, `wait_for_timeout`, or `networkidle`.
- A test with one logical action gets exactly one step. Do not invent navigate/filter/query phases the body does not perform.

---

## Phase 1: Setup (Shared Context)

**Purpose**: Confirm the description and log paths before editing.

- [X] T001 Read `_get_item_description` and `trim_docstring` in the installed `pytest_reportportal/service.py` and the `rp_*` block in `pytest.ini`. Confirm the item Description is the trimmed `test_*` docstring and that `pytest.ini` needs no new key (read-only).
- [X] T002 [P] Read `log_ui`, `log_filter`, `log_kpi_read`, `log_assertion`, `log_db_query`, `to_csv_text`, and `TEST_CSV_COLUMNS` in `reports/test_run_report.py`, and `_push_logs_to_reportportal` plus the `test_run_report` fixture teardown in `conftest.py`. Confirm teardown sends one timing INFO line and one `validation-steps.csv` attachment, and that those calls must stay (read-only).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The step wrapper and the ReportPortal listener that US2 and US3 call.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 Add `log_step(name)`, a listener registry, and `validation_step(name)` to `reports/test_run_report.py` per `specs/057-rp-test-descriptions/contracts/test-description-and-steps.md` §2 and `specs/057-rp-test-descriptions/data-model.md`. On enter, append a `ReportRow` with `action=name`, empty query and output, and status `-`, then notify listeners and swallow listener errors. Re-raise every exception. Set that row's status to `נכשל` on `AssertionError`, `pytest.fail.Exception`, or any other `Exception`. Leave status `-` on `pytest.skip.Exception`. Do not mark `KeyboardInterrupt` or `SystemExit`. Match the row by identity. If `get_current_report()` is `None`, yield and do not raise. Do not import `reportportal_client`, `pytest_reportportal`, `pages`, or `db`. Leave the existing `log_*` methods, `to_csv_text`, and `TEST_CSV_COLUMNS` unchanged.
- [X] T004 In `conftest.py`, remember the `config` from the existing `pytest_configure` and register one listener that calls `rp_logger.info(name)` only when `_reportportal_enabled(config)` is true. Swallow log errors. Do not attach a file from the listener. Keep `_push_logs_to_reportportal(request.config, timing, csv_text=csv_text)` in the `test_run_report` teardown, and do not loop `report.rows` to emit extra INFO lines. Do not import a page or a SQL client.
- [X] T005 Add `tests/unit/test_validation_step.py` with four-section docstrings on its own `test_*` functions. Assert a returned block records status `-` and the given sentence, an `AssertionError` sets `נכשל` and re-raises the same message, `pytest.skip.Exception` leaves `-` and re-raises, and a missing current report yields cleanly. Call `validation_step` directly. Do not wrap these tests in another step. No browser and no ReportPortal.

**Checkpoint**: `pytest tests/unit/test_validation_step.py tests/unit/test_run_report_timing.py -q` passes. Disabled runs still only grow the CSV. Existing timing rows are unchanged.

---

## Phase 3: User Story 1 - Description explains the test (Priority: P1) 🎯 MVP

**Goal**: Every existing `test_*` docstring contains the four sections, so ReportPortal Description can show them without a new API.

**Independent Test**: Parse `tests/**/test_*.py` and confirm each `test_*` docstring contains the four labels in order. No step wrappers are required for this story.

- [X] T006 [P] [US1] Replace the `test_*` docstrings in `tests/e2e/test_chart_drilldown.py` (`test_unit_expand_control_enabled_or_skip`, `test_expand_hierarchy_changes_unit_chart_labels`, `test_tooltip_expand_shows_sub_unit_children`, `test_unit_drilldown_sub_units_match_db`, `test_unit_drilldown_children_sum_to_parent`, `test_unit_drilldown_respects_active_filters`, `test_drill_up_returns_to_unit_level`). State the existing skip when הסתעפות is absent. Do not edit `unit_chart_ready` or assertions.
- [X] T007 [P] [US1] Replace the `test_*` docstrings in `tests/e2e/test_chart_tooltips.py` (`test_chart_tooltip_appears_on_hover`, `test_chart_tooltip_dismisses_on_leave`, `test_chart_tooltip_segment_matches_db`, `test_chart_tooltip_matches_db_after_filter`).
- [X] T008 [P] [US1] Replace the `test_*` docstrings in `tests/e2e/test_chart_validation.py` (`test_chart_is_visible`, `test_chart_labels_match_db`, `test_source_chart_db_distinct_count`, `test_unit_chart_db_distinct_count`, `test_category_chart_db_distinct_count`, `test_withdrawal_chart_db_distinct_count`, `test_charts_remain_visible_after_filter`, `test_chart_labels_match_db_after_filter`).
- [X] T009 [P] [US1] Replace the `test_*` docstrings in `tests/e2e/test_data_invariants.py` (`test_db_in_use_not_exceeds_total`, `test_ui_in_use_not_exceeds_total`, `test_db_withdrawn_comes_from_fact_table`, `test_db_allocated_comes_from_fact_table`, `test_db_source_breakdown_sums_to_in_use`, `test_db_unit_breakdown_sums_to_in_use`, `test_db_category_breakdown_sums_to_total`, `test_db_withdrawal_reason_breakdown_sums_to_withdrawn`).
- [X] T010 [P] [US1] Replace the `test_*` docstrings in `tests/e2e/test_edge_cases.py` (`test_zero_count_filter_shows_zero_kpi`, `test_clear_filters_restores_db_baseline`, `test_allocated_kpi_matches_fact_vehicle_flow`, `test_withdrawn_kpi_matches_fact_signing_return`, `test_page_refresh_restores_baseline_kpis`, `test_extreme_filter_narrows_all_kpis`).
- [X] T011 [P] [US1] Replace the `test_*` docstrings in `tests/e2e/test_filter_matrix.py` (`test_single_filter_all_kpis_match_db`, `test_combined_filter_all_kpis_match_db`, `test_north_truck_transport_center_matches_db`, `test_south_sub_unit_matches_db`). Leave the existing `get_current_report` / `log_assertion` calls in place.
- [X] T012 [P] [US1] Replace the `test_*` docstrings in `tests/e2e/test_kpi_validation.py` (`test_dashboard_kpi_baseline_matches_db`, `test_district_kpi_matches_db`, `test_filtered_kpis_match_db_get_dashboard_kpis`). Leave the existing `log_assertion` call in place.
- [X] T013 [P] [US1] Replace the `test_*` docstrings in `tests/e2e/test_table_validation.py` (`test_tab_kpi_matches_db`, `test_tab_table_row_count_matches_kpi`, `test_vehicle_search_matches_db`, `test_filtered_tab_count_matches_db`, `test_table_row_click_cross_filters_dashboard`).
- [X] T014 [P] [US1] Replace the `test_*` docstrings in `tests/sanity/alerts_analysis_dashboard/test_data_validation.py` (`test_global_metrics_match_db`, `test_filtered_population_matches_db`, `test_alerted_population_by_settlement_matches_db`, `test_hierarchy_mahoz_sum_matches_db`, `test_hierarchy_mahoz_daily_avg_matches_db`, `test_alerts_by_date_matches_db`, `test_alerts_by_hour_sum_matches_db`, `test_alerts_by_hour_daily_avg_matches_db`, `test_hierarchy_nafa_matches_db`, `test_hierarchy_rashut_matches_db`, `test_hierarchy_yeshuv_matches_db`, `test_hierarchy_nafa_daily_avg_matches_db`, `test_hierarchy_rashut_daily_avg_matches_db`, `test_hierarchy_yeshuv_daily_avg_matches_db`).
- [X] T015 [P] [US1] Replace the docstring of `test_authorities_screen1_matches_golden` in `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`. Name the golden block `dashboard.screen_1_national_status` and the existing full-skip path.
- [X] T016 [P] [US1] Replace the docstring of `test_authorities_screen2_matches_golden` in `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`. Name the golden block `dashboard.screen_2_service_targets`.
- [X] T017 [P] [US1] Replace the `test_*` docstrings in `tests/sanity/credit_consumption_dashboard/test_data_validation.py` (`test_export_page_opens`, `test_kpi_metrics_match_golden`, `test_daily_trends_match_golden`, `test_expenses_by_authority_match_golden`, `test_daily_alerts_match_golden`, `test_export_table_match_golden`).
- [X] T018 [P] [US1] Replace the `test_*` docstrings in `tests/sanity/fleet_dashboard/test_db_sanity.py` (`test_summary_balances`, `test_breakdowns_integrity`, `test_vehicle_category_rates`, `test_credited_vehicles_ledger`, `test_ui_summary_kpis_match_golden`, `test_ui_unit_breakdown_matches_golden`, `test_ui_pull_source_matches_golden`, `test_ui_credit_reasons_match_golden`, `test_ui_category_actuals_match_golden`, `test_ui_credited_ledger_rows`).
- [X] T019 [P] [US1] Replace the docstring of `test_hosen_screen1_matches_golden` in `tests/sanity/hosen_status_dashboard/test_screen1_sanity.py`.
- [X] T020 [P] [US1] Replace the docstring of `test_hosen_screen2_matches_golden` in `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py`.
- [X] T021 [P] [US1] Replace the docstring of `test_hosen_screen3_matches_golden` in `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`.
- [X] T022 [P] [US1] Replace the docstring of `test_hosen_screen4_matches_golden` in `tests/sanity/hosen_status_dashboard/test_screen4_sanity.py`.
- [X] T023 [P] [US1] Replace the `test_*` docstrings in `tests/sanity/public_inquiries_dashboard/test_data_validation.py` (`test_hasbara_screen1_filters_match_golden`, `test_hasbara_screen2_filters_match_golden`, `test_hasbara_screen3_filters_match_golden`, `test_hasbara_screen4_filters_match_golden`, `test_hasbara_screen1_kpi_match_golden`, `test_hasbara_screen1_charts_match_golden`, `test_hasbara_screen2_investigation_rows_match_golden`, `test_hasbara_screen3_surveys_match_golden`, `test_hasbara_screen3_distributions_match_golden`, `test_hasbara_screen4_feedback_rows_match_golden`).
- [X] T024 [P] [US1] Replace the `test_*` docstrings in `tests/sanity/status_picture_dashboard/test_status_picture_validation.py` (`test_screen_1_global_metrics`, `test_screen_1_filtered_metrics`, `test_screen_1_alerts_by_category`, `test_screen_1_top_settlements`).
- [X] T025 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/alerts_analysis_dashboard/test_dashboard_smoke.py`.
- [X] T026 [P] [US1] Replace the docstring of `test_alerts_db_parity_last_30_days` in `tests/ui/alerts_analysis_dashboard/test_db_parity.py`.
- [X] T027 [P] [US1] Replace the `test_*` docstrings in `tests/ui/alerts_analysis_dashboard/test_population_invariants.py` (`test_population_suite_opens_second_page`, `test_clear_restores_population_snapshot`, `test_day_plus_night_equals_untoggled_sum`, `test_hour_date_and_district_sums_match`, `test_population_cards_within_total`, `test_settlement_series_match_legend`).
- [X] T028 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/authorities_status_dashboard/test_dashboard_smoke.py`.
- [X] T029 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/credit_consumption_dashboard/test_dashboard_smoke.py`.
- [X] T030 [P] [US1] Replace the `test_*` docstrings in `tests/ui/fleet_dashboard/test_dashboard_filters.py` (`test_basic_district_and_category_filtering`, `test_cross_category_filter_aggregation`, `test_cascading_dropdown_dependency`, `test_clear_filter_functionality_restoration`, `test_tab_navigation_functionality`).
- [X] T031 [P] [US1] Replace the `test_*` docstrings in `tests/ui/fleet_dashboard/test_dashboard_smoke.py` (`test_dashboard_loads_within_sla`, `test_dashboard_loads_all_kpi_cards`, `test_iframe_and_filters_visible`, `test_all_charts_visible_on_load`, `test_vehicle_table_visible_on_load`, `test_dashboard_updated_within_24_hours`).
- [X] T032 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/hosen_status_dashboard/test_dashboard_smoke.py`.
- [X] T033 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/life_saving_guidelines_dashboard/test_dashboard_smoke.py`.
- [X] T034 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/marsal_dashboard/test_dashboard_smoke.py`.
- [X] T035 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/mass_events_dashboard/test_dashboard_smoke.py`.
- [X] T036 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/maya_system_dashboard/test_dashboard_smoke.py`.
- [X] T037 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/power_outages_dashboard/test_dashboard_smoke.py`.
- [X] T038 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/public_inquiries_dashboard/test_dashboard_smoke.py`.
- [X] T039 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/public_shelters_dashboard/test_dashboard_smoke.py`.
- [X] T040 [P] [US1] Replace the docstring of `test_dashboard_updated_within_24_hours` in `tests/ui/rescue_capabilities_dashboard/test_dashboard_smoke.py`.
- [X] T041 [P] [US1] Replace the `test_*` docstrings in `tests/unit/test_chart_shape.py` (`test_descending_ties_pass_and_count_is_categories`, `test_descending_fails_when_a_later_value_is_larger`, `test_single_zero_category_passes`, `test_none_series_cell_fails_descending_and_stays_absent`, `test_two_series_keep_legend_order_and_count_categories_not_bars`, `test_empty_chart_is_not_a_sorted_zero`). Preconditions may be `None`.
- [X] T042 [P] [US1] Replace the `test_*` docstrings in `tests/unit/test_db_parity_engine.py` (all 39 functions: `test_unknown_visual_fails_before_query`, `test_gauge_requires_maximum_sql`, `test_kpi_rejects_maximum_sql`, `test_metric_requires_name_and_sql`, `test_negative_series_index_rejected`, `test_plain_kpi_still_loads`, `test_scope_is_forwarded_to_kpi_number`, `test_blank_scope_is_none`, `test_gauge_maximum_mismatch_records_passing_value`, `test_gauge_reports_both_mismatches`, `test_gauge_zero_matches_zero`, `test_empty_gauge_fails`, `test_category_id_is_stringified_and_optional`, `test_chart_labels_match_and_scope_is_forwarded`, `test_chart_one_sided_label_fails`, `test_chart_duplicate_label_fails`, `test_chart_null_cell_matches_none`, `test_empty_chart_matches_no_rows`, `test_empty_chart_fails_when_rows_exist`, `test_chart_with_categories_fails_on_empty_rows`, `test_series_index_past_the_row_fails`, `test_alerts_contract_names_and_category_ids`, `test_text_compare_only_on_kpi`, `test_unknown_compare_rejected`, `test_map_rejects_maximum_sql`, `test_map_zero_is_present`, `test_map_with_nothing_is_empty`, `test_map_placeholder_is_reported_raw`, `test_map_marks_without_a_number_are_present`, `test_text_kpi_compares_strings_and_skips_number`, `test_text_kpi_placeholder_fails`, `test_remaining_visuals_use_stub_sql`, `test_alerts_contract_threat_time_buckets`, `test_alerts_contract_general_time_buckets`, `test_alerts_contract_static_comparison_chart`, `test_alerts_stubs_do_not_hide_connection_errors`, `test_exclude_scopes_skips_matching_metrics`, `test_population_contract_scope`, `test_population_page_stubs`). Preconditions may be `None`.
- [X] T043 [P] [US1] Replace the `test_*` docstrings in `tests/unit/test_failure_screenshot.py` (`test_call_failure_attaches_html_and_screenshot`, `test_closed_page_does_not_raise`, `test_passing_call_does_not_screenshot`, `test_reportportal_error_does_not_fail_screenshot`). Keep the existing sentence that a ReportPortal outage must not prevent HTML screenshot capture as the Objective of the last test.
- [X] T044 [P] [US1] Replace the `test_*` docstrings in `tests/unit/test_gauge_scale.py` (`test_extract_gauge_scale_shapes`, `test_extract_kpi_value_text_unchanged_for_gauge_and_slash`).
- [X] T045 [P] [US1] Replace the `test_*` docstrings in `tests/unit/test_kpi_normalize.py` (`test_normalize_strips_marks_commas_and_whitespace`, `test_extract_pulls_numeric_token_from_group_label`, `test_extract_then_normalize_is_parseable`).
- [X] T046 [P] [US1] Replace the docstring of `test_population_page_module` in `tests/unit/test_population_page.py`.
- [X] T047 [P] [US1] Replace the `test_*` docstrings in `tests/unit/test_run_report_timing.py` (`test_csv_includes_start_end_and_duration`, `test_timing_summary_includes_duration`). Do not change the timestamp assertions.
- [X] T048 [P] [US1] Replace the `test_*` docstrings in `tests/unit/test_scope_host.py` (`test_blank_scope_returns_the_frame`, `test_named_group_wins_and_skips_the_canvas`, `test_unnamed_text_uses_the_visible_canvas`, `test_text_only_group_uses_the_visible_canvas`, `test_unresolved_scope_uses_the_visible_canvas`, `test_visual_module_has_no_hebrew`).
- [X] T049 [P] [US1] Replace the docstring of `test_verify_freshness_prints_extracted_date_to_stdout` in `tests/unit/test_verify_freshness_stdout.py`.
- [X] T050 [P] [US1] Replace the `test_*` docstrings in `tests/unit/test_visual_state.py` (`test_classify_presence`, `test_none_cell_is_not_rewritten_to_zero`).
- [X] T051 [P] [US1] Replace the `test_*` docstrings in `tests/unit/test_visual_table_rows.py` (`test_text_cell_and_integer_cell`, `test_zero_is_a_value`, `test_thousands_separators_and_bidi_marks_are_stripped`, `test_skip_label_drops_total_rows`, `test_pie_cell_keeps_the_name_and_the_leading_count`, `test_doubled_power_bi_label_collapses`, `test_first_value_wins_for_a_repeated_label`, `test_percent_only_cell_is_not_the_count`, `test_row_without_an_integer_is_omitted`, `test_empty_rows_return_an_empty_mapping`).

**Checkpoint**: Every `test_*` that existed before T005 has the four labels. Assertions are unchanged. `tests/unit/test_validation_step.py` already satisfies the labels from T005.

---

## Phase 4: User Story 2 - ALL LOGS lists each phase (Priority: P1)

**Goal**: Each real phase of a multi-step test is one `validation_step`, one CSV action, and, when `--reportportal` is on, one INFO line.

**Independent Test**: Run `tests/e2e/test_chart_drilldown.py::test_expand_hierarchy_changes_unit_chart_labels` and `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` with `--reportportal`. ALL LOGS shows one INFO line per step plus the timing line and the CSV attachment. The CSV action column repeats those sentences. A skip inside a step is not `נכשל`.

Each task below depends on T003, T004, and the US1 task for the same file. Keep that file's four-section docstring. Leave existing `log_assertion` / `log_ui` calls in place.

- [X] T052 [P] [US2] In `tests/e2e/test_chart_drilldown.py`, wrap phases with `validation_step`. Inside `unit_chart_ready`, step "clear filters", "apply the district filter", and "read the parent and child warehouse counts" around the calls already there. In each test body, step only the work after the fixture (probe, expand or drill-up, label read, warehouse compare). Do not repeat the fixture sentences. Keep `pytest.skip` paths inside the step that owns them so a missing הסתעפות control does not mark the row `נכשל`.
- [X] T053 [P] [US2] Wrap each real phase in `tests/e2e/test_chart_tooltips.py` with `validation_step` (hover or dismiss, read the tooltip, compare to the warehouse, apply the filter when that test already does). One step when the test does one action.
- [X] T054 [P] [US2] Wrap each real phase in `tests/e2e/test_chart_validation.py` with `validation_step` (visibility, label read, warehouse compare, apply filter only in the tests that already filter).
- [X] T055 [P] [US2] Wrap each real phase in `tests/e2e/test_data_invariants.py` with `validation_step`. A single warehouse or UI comparison is one step named for that comparison.
- [X] T056 [P] [US2] Wrap each real phase in `tests/e2e/test_edge_cases.py` with `validation_step` (apply the extreme or zero filter, clear or refresh, read KPIs, compare). Do not add a filter the test does not already apply.
- [X] T057 [P] [US2] Wrap each real phase in `tests/e2e/test_filter_matrix.py` with `validation_step`. Keep the existing `log_assertion` calls inside the compare step.
- [X] T058 [P] [US2] Wrap each real phase in `tests/e2e/test_kpi_validation.py` with `validation_step` (baseline read, district filter, filtered `get_dashboard_kpis` compare). Keep the existing `log_assertion` call inside the compare step of `test_filtered_kpis_match_db_get_dashboard_kpis`.
- [X] T059 [P] [US2] Wrap each real phase in `tests/e2e/test_table_validation.py` with `validation_step` (open tab, search, filter, row click, compare to the warehouse).
- [X] T060 [P] [US2] Wrap each real phase in `tests/sanity/alerts_analysis_dashboard/test_data_validation.py` with `validation_step` (date range or hierarchy selection the test already performs, UI read, golden compare). One step for a test that is only a compare.
- [X] T061 [P] [US2] Wrap the existing blocks in `test_authorities_screen1_matches_golden` in `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` with `validation_step`: apply the golden date, apply each golden slicer, wait for the existing idle call, read Screen 1 metrics, compare visible sections to the golden block. Do not add a wait.
- [X] T062 [P] [US2] Wrap the existing blocks in `test_authorities_screen2_matches_golden` in `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` with `validation_step` for the filter, idle, read, and golden-compare calls already in the body.
- [X] T063 [P] [US2] Wrap each real phase in `tests/sanity/credit_consumption_dashboard/test_data_validation.py` with `validation_step` (open Screen 2, apply golden filters, read KPIs or the table, compare). `test_export_page_opens` stays one step if it only opens the page.
- [X] T064 [P] [US2] Wrap each real phase in `tests/sanity/fleet_dashboard/test_db_sanity.py` with `validation_step`. Ledger and balance tests that are one comparison get one step. UI tests step the read and the golden compare only when those are separate calls already.
- [X] T065 [P] [US2] Wrap the existing blocks in `test_hosen_screen1_matches_golden` in `tests/sanity/hosen_status_dashboard/test_screen1_sanity.py` with `validation_step` (filters, read, golden compare).
- [X] T066 [P] [US2] Wrap the existing blocks in `test_hosen_screen2_matches_golden` in `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py` with `validation_step` (filters, read, golden compare).
- [X] T067 [P] [US2] Wrap the existing blocks in `test_hosen_screen3_matches_golden` in `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` with `validation_step` (filters, chart or table read, golden compare).
- [X] T068 [P] [US2] Wrap the existing blocks in `test_hosen_screen4_matches_golden` in `tests/sanity/hosen_status_dashboard/test_screen4_sanity.py` with `validation_step` (filters, authority-table read, golden compare).
- [X] T069 [P] [US2] Wrap each real phase in `tests/sanity/public_inquiries_dashboard/test_data_validation.py` with `validation_step` (select the tab the test already selects, apply golden filters, read, compare). A filter-only test does not gain a chart-read step.
- [X] T070 [P] [US2] Wrap each real phase in `tests/sanity/status_picture_dashboard/test_status_picture_validation.py` with `validation_step` (apply the golden range when the test already does, read the cards or chart, compare).
- [X] T071 [P] [US2] Wrap each real phase in `tests/ui/alerts_analysis_dashboard/test_db_parity.py` and `tests/ui/alerts_analysis_dashboard/test_population_invariants.py` with `validation_step`. `test_alerts_db_parity_last_30_days` steps only the calls it already makes. Each population invariant that is one comparison gets one step.
- [X] T072 [P] [US2] Wrap each real phase in `tests/ui/fleet_dashboard/test_dashboard_filters.py` and `tests/ui/fleet_dashboard/test_dashboard_smoke.py` with `validation_step`. Each smoke test that only checks load, visibility, or freshness gets one step. Filter tests step apply, and clear or tab change, only where those calls already exist.

**Checkpoint**: Drilldown and authorities Screen 1 produce one CSV row per step with the sentence in `מה נבדק / סונן`. Existing `log_*` rows are still present. Assertion text is unchanged.

---

## Phase 5: User Story 3 - Single-purpose tests stay honest (Priority: P2)

**Goal**: Unit tests and one-action smoke tests get exactly one step. They do not gain a fake multi-phase script.

**Independent Test**: A unit test body is still one assertion sequence, indented inside a single `validation_step`. The assertion line matches the pre-change text. The docstring still has the four labels from US1.

Depends on T003, T004, and the US1 task for the same file. Do not edit `tests/unit/test_validation_step.py` (T005). Do not add a second step.

- [X] T073 [P] [US3] Wrap each `test_*` body in `tests/unit/test_chart_shape.py` in exactly one `validation_step` whose sentence matches that test's Expected Result.
- [X] T074 [P] [US3] Wrap each of the 39 `test_*` bodies in `tests/unit/test_db_parity_engine.py` in exactly one `validation_step` whose sentence matches that test's Expected Result.
- [X] T075 [P] [US3] Wrap each `test_*` body in `tests/unit/test_failure_screenshot.py` in exactly one `validation_step`.
- [X] T076 [P] [US3] Wrap each `test_*` body in `tests/unit/test_gauge_scale.py` in exactly one `validation_step`.
- [X] T077 [P] [US3] Wrap each `test_*` body in `tests/unit/test_kpi_normalize.py` in exactly one `validation_step`.
- [X] T078 [P] [US3] Wrap `test_population_page_module` in `tests/unit/test_population_page.py` in exactly one `validation_step`.
- [X] T079 [P] [US3] Wrap each `test_*` body in `tests/unit/test_run_report_timing.py` in exactly one `validation_step`. Keep the timestamp assertions identical.
- [X] T080 [P] [US3] Wrap each `test_*` body in `tests/unit/test_scope_host.py` in exactly one `validation_step`.
- [X] T081 [P] [US3] Wrap `test_verify_freshness_prints_extracted_date_to_stdout` in `tests/unit/test_verify_freshness_stdout.py` in exactly one `validation_step`.
- [X] T082 [P] [US3] Wrap each `test_*` body in `tests/unit/test_visual_state.py` in exactly one `validation_step`.
- [X] T083 [P] [US3] Wrap each `test_*` body in `tests/unit/test_visual_table_rows.py` in exactly one `validation_step`.
- [X] T084 [P] [US3] Wrap `test_dashboard_updated_within_24_hours` in exactly one `validation_step` in each of these files: `tests/ui/alerts_analysis_dashboard/test_dashboard_smoke.py`, `tests/ui/authorities_status_dashboard/test_dashboard_smoke.py`, `tests/ui/credit_consumption_dashboard/test_dashboard_smoke.py`, `tests/ui/hosen_status_dashboard/test_dashboard_smoke.py`, `tests/ui/life_saving_guidelines_dashboard/test_dashboard_smoke.py`, `tests/ui/marsal_dashboard/test_dashboard_smoke.py`, `tests/ui/mass_events_dashboard/test_dashboard_smoke.py`, `tests/ui/maya_system_dashboard/test_dashboard_smoke.py`, `tests/ui/power_outages_dashboard/test_dashboard_smoke.py`, `tests/ui/public_inquiries_dashboard/test_dashboard_smoke.py`, `tests/ui/public_shelters_dashboard/test_dashboard_smoke.py`, `tests/ui/rescue_capabilities_dashboard/test_dashboard_smoke.py`. The sentence is the freshness check. Do not add navigation steps.

**Checkpoint**: Single-action tests record one step. `pytest tests/unit/test_validation_step.py tests/unit/test_run_report_timing.py tests/unit/test_kpi_normalize.py -q` passes without a browser.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Prove the full set, then run the constitution and quickstart gates.

- [X] T085 Add `tests/unit/test_report_descriptions.py` with a four-section docstring and a single `validation_step` around the audit. Walk `tests/**/test_*.py` with `ast`, collect every module-level and class-level `test_*`, and fail if `Objective:`, `Preconditions / Active Filters:`, `Test Steps:`, and `Expected Result:` are missing or out of order. Do not import page objects, open a browser, or contact ReportPortal. The new test must satisfy its own audit (FR-015, SC-001).
- [X] T086 Run `pytest tests/unit/test_validation_step.py tests/unit/test_report_descriptions.py tests/unit/test_run_report_timing.py -q` and confirm all pass (quickstart offline check).
- [ ] T087 Run `pytest tests/ui/fleet_dashboard/ -q` with no `--reportportal` and confirm 100% green. Confirm HTML and the Hebrew run CSV still appear under `result/runs/<stamp>/`, the CSV still has `TEST_CSV_COLUMNS`, and step sentences landed in `מה נבדק / סונן` (SC-005, SC-006). Collection of these 11 tests succeeds. The live portal run is still open.
- [X] T088 Review the diff for `core/`, `pages/`, `db/`, `data/`, `pytest.ini`, and suite `conftest.py` files and confirm it is empty. Confirm no test imports `reportportal_client`, no new wait was added, and assertion lines differ only by indentation inside `validation_step`. Confirm new comments in `reports/test_run_report.py` and `conftest.py` are English.
- [ ] T089 Run the enabled spot check in `specs/057-rp-test-descriptions/quickstart.md` against the feature 008 stack with `RP_API_KEY` set: `pytest tests/e2e/test_chart_drilldown.py::test_expand_hierarchy_changes_unit_chart_labels --reportportal` and `pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py --reportportal`. In the ReportPortal UI, Description shows the four sections, ALL LOGS shows one INFO line per step plus the timing line and `validation-steps.csv`, and launch name/attributes are still the feature 055 values (SC-002, SC-003, SC-004). Still open: needs the live ReportPortal stack.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 can run together.
- **Foundational (Phase 2)**: Depends on Setup. T003 → T004 → T005 (T005 needs the wrapper and the listener). Blocks US1, US2, and US3.
- **User Story 1 (Phase 3)**: Depends on Foundational. T006–T051 touch different files and can run together.
- **User Story 2 (Phase 4)**: Depends on Foundational and on the US1 task for the same file. T052–T072 can run together once those docstrings exist.
- **User Story 3 (Phase 5)**: Depends on Foundational and on the US1 task for the same file. T073–T084 can run together. They do not edit US2 files.
- **Polish (Phase 6)**: T085 after all story tasks. T086 after T085. T087 after T072 and T084 (fleet files). T088 after all edits. T089 after T086 and needs the live stack.

### User Story Dependencies

- **User Story 1 (P1)**: No dependency on US2 or US3. Descriptions are readable before any step exists.
- **User Story 2 (P1)**: Uses `validation_step` from Phase 2. Does not require US3. Must not restrip US1 docstrings.
- **User Story 3 (P2)**: Uses the same wrapper. Does not require US2. Must not restrip US1 docstrings. Skips `tests/unit/test_validation_step.py`.

### Parallel Opportunities

- T001 and T002 are both read-only.
- All 46 US1 file tasks (T006–T051) can run together.
- All 21 US2 tasks (T052–T072) can run together after US1.
- All 12 US3 tasks (T073–T084) can run together after US1, and in parallel with US2 because the file sets do not overlap.
- T087 (fleet smoke) can run as soon as T072 and T031 are done, without waiting for unit files.

---

## Parallel Example: User Story 1

```text
T006 tests/e2e/test_chart_drilldown.py
T015 tests/sanity/authorities_status_dashboard/test_screen1_sanity.py
T019 tests/sanity/hosen_status_dashboard/test_screen1_sanity.py
T031 tests/ui/fleet_dashboard/test_dashboard_smoke.py
T042 tests/unit/test_db_parity_engine.py
```

## Parallel Example: User Story 2

```text
T052 tests/e2e/test_chart_drilldown.py
T061 tests/sanity/authorities_status_dashboard/test_screen1_sanity.py
T065 tests/sanity/hosen_status_dashboard/test_screen1_sanity.py
T072 tests/ui/fleet_dashboard/test_dashboard_filters.py and test_dashboard_smoke.py
```

## Parallel Example: User Story 3

```text
T073 tests/unit/test_chart_shape.py
T074 tests/unit/test_db_parity_engine.py
T084 the twelve one-action dashboard smoke files
```

US2 and US3 can run at the same time: US2 does not edit `tests/unit/` (except the file created in T005, which neither story reopens), and US3 does not edit the US2 files.

---

## Implementation Strategy

### MVP First (User Story 1)

1. Finish Phase 1 and Phase 2.
2. Finish Phase 3 (T006–T051).
3. Stop and parse docstrings: every existing `test_*` has the four labels, and no assertion changed.
4. Description is then ready for ReportPortal even before step lines exist.

A thinner demo, if the full 46-file pass is too large for one sitting, is T006 plus T015 (drilldown and authorities Screen 1). The story is not done until T051 is done.

### Incremental Delivery

1. Setup + Foundational → wrapper unit tests green.
2. US1 → Description text is complete (MVP).
3. US2 → drilldown and sanity phases show up in the CSV and in ALL LOGS.
4. US3 → unit and freshness smokes have one honest step.
5. Polish → audit, fleet smoke, diff review, live spot check.

### Parallel Team Strategy

1. One person completes T003–T005.
2. Then split US1 by directory (`tests/e2e`, `tests/sanity`, `tests/ui`, `tests/unit`).
3. After a directory's docstrings land, a second person can wrap that directory (US2 or US3) while docstrings continue elsewhere.

---

## Notes

- [P] tasks are different files. Two tasks on the same file are sequential: US1, then US2 or US3.
- T071 and T072 each list two files that share one task because the edit rule is the same and they ship together. Do not split them across people.
- T084 lists twelve smoke files for the same reason.
- Commit after a directory finishes, not after every single-file task, unless the user asks for finer commits.
- T089 needs the ReportPortal stack and the Power BI portal. T085–T088 do not.

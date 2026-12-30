# Verification: Explicit Failures in Page Object Readers

## Initial state

- Branch: `084-fail-page-reader-errors`, base commit `4f3c4d6`.
- Pre-existing changes: project rules, Spec Kit configuration and templates, constitution, README, handover and project guide documentation, `pages/mass_events/page.py`, `pages/maya_system/page.py`, and `specs/083-unify-sanity-comparison/`. These changes are unrelated and are preserved.

## Inventory reconciliation

The syntax-tree scan found 833 `except Exception` handlers in `pages/` and `core/`. All 833 match `inventory.md`.

## Baseline

The baseline is saved in `baseline.json` and is incomplete.

- Offline run before changes: 154 passed, 3 failed.
- The full suite has a pre-existing collection error in `tests/sanity/rescue_capabilities_dashboard/conftest.py`, which defines `pytest_plugins`. That suite collects separately.
- A full live run was stopped because another baseline process was already running live tests in the same workspace. The partial results of that other pre-change run are included in the baseline.
- Tests without a baseline result are marked `not run`.

## Delivery step 2: Authorities status filters and Screen 1

Offline tests for the new reader behavior failed against the original implementation where errors were swallowed. After migration, `tests/unit/test_page_reader_errors.py`: 34 passed (`result/084-step2-offline.xml`).

The Screen 1 sanity caller retains its behavior for a successfully observed absent section. An unreadable section now raises before the caller can omit it or skip the test; this is covered by `test_authorities_screen1_caller_propagates_section_failure`.

Live verification was deferred because another process was still running live tests in the same workspace.

| ID | Function | Disposition |
| --- | --- | --- |
| E001 | `wait_for_screen_1_idle` | Tolerate documented absence only |
| E002 | `_visible_slicer_control` | Retry via BasePage; fail with context |
| E003 | `_visible_slicer_control` | Retry via BasePage; fail with context |
| E004 | `_open_dropdown_away_from_clear` | Retry via BasePage; fail with context |
| E005 | `_open_dropdown_away_from_clear` | Retry via BasePage; fail with context |
| E006 | `_open_dropdown_away_from_clear` | Fail explicitly with context |
| E007 | `_open_dropdown_away_from_clear` | Retry via BasePage; fail with context |
| E008 | `_pick_open_filter_choice` | Retry via BasePage; fail with context |
| E009 | `_pick_open_filter_choice` | Fail explicitly with context |
| E010 | `_select_dropdown_label` | Keep cleanup; preserve primary error |
| E011 | `_current_filter_labels` | Retry via BasePage; fail with context |
| E012 | `_select_date` | Keep cleanup; preserve primary error |
| E013 | `_visible_date_choice_row` | Retry via BasePage; fail with context |
| E014 | `_visible_date_choice_row` | Retry via BasePage; fail with context |
| E015 | `_date_listbox` | Retry via BasePage; fail with context |
| E016 | `_date_listbox` | Retry via BasePage; fail with context |
| E017 | `_visible_date_choice` | Retry via BasePage; fail with context |
| E018 | `_visible_date_choice` | Retry via BasePage; fail with context |
| E019 | `_date_scroll_container` | Retry via BasePage; fail with context |
| E020 | `_date_scroll_container` | Retry via BasePage; fail with context |
| E021 | `_wait_for_date_rows` | Retry via BasePage; fail with context |
| E022 | `_visible_date_texts` | Retry via BasePage; fail with context |
| E023 | `_visible_date_texts` | Retry via BasePage; fail with context |
| E024 | `_first_visible_date_text` | Retry via BasePage; fail with context |
| E025 | `_scroll_date_list` | Retry via BasePage; fail with context |
| E026 | `_scroll_date_list` | Retry via BasePage; fail with context |
| E027 | `_scroll_date_list` | Fail explicitly with context |
| E028 | `_bump_scroll_top` | Fail explicitly with context |
| E029 | `_visible_date_row` | Retry via BasePage; fail with context |
| E030 | `_visible_date_row` | Retry via BasePage; fail with context |
| E031 | `_raise_date_not_visible` | Keep cleanup; preserve primary error |
| E032 | `_raise_date_not_visible` | Keep cleanup; preserve primary error |
| E033 | `_sandbox_input` | Retry via BasePage; fail with context |
| E034 | `_sandbox_input` | Retry via BasePage; fail with context |
| E035 | `_sandbox_combo_for_placeholder` | Retry via BasePage; fail with context |
| E036 | `_sandbox_combo_for_placeholder` | Retry via BasePage; fail with context |
| E037 | `_sandbox_option_count` | Retry via BasePage; fail with context |
| E038 | `_sandbox_option_count` | Fail explicitly with context |
| E039 | `_sandbox_arrow` | Retry via BasePage; fail with context |
| E040 | `_sandbox_arrow` | Retry via BasePage; fail with context |
| E041 | `_sandbox_arrow` | Retry via BasePage; fail with context |
| E042 | `_sandbox_dropdown_visible` | Retry via BasePage; fail with context |
| E043 | `_open_sandbox_dropdown` | Fail explicitly with context |
| E044 | `_open_sandbox_dropdown` | Fail explicitly with context |
| E045 | `_open_sandbox_dropdown` | Retry via BasePage; fail with context |
| E046 | `_pick_sandbox_choice` | Retry via BasePage; fail with context |
| E047 | `_pick_sandbox_choice` | Retry via BasePage; fail with context |
| E048 | `_pick_sandbox_choice` | Retry via BasePage; fail with context |
| E049 | `_pick_sandbox_choice` | Fail explicitly with context |
| E050 | `_pick_sandbox_choice` | Fail explicitly with context |
| E051 | `_pick_sandbox_choice` | Fail explicitly with context |
| E052 | `_sandbox_pick_now` | Fail explicitly with context |
| E053 | `_chips` | Retry via BasePage; fail with context |
| E054 | `_sandbox_selected_tokens` | Retry via BasePage; fail with context |
| E055 | `_sandbox_combo_visible` | Retry via BasePage; fail with context |
| E056 | `_sandbox_combo_visible` | Retry via BasePage; fail with context |
| E057 | `_tokens_near_label` | Retry via BasePage; fail with context |
| E058 | `_sandbox_tokens` | Retry via BasePage; fail with context |
| E059 | `section_anchor_visible` | Retry via BasePage; fail with context |
| E060 | `_section` | Retry via BasePage; fail with context |
| E061 | `_section` | Retry via BasePage; fail with context |
| E062 | `_section` | Retry via BasePage; fail with context |
| E063 | `_svg_text` | Retry via BasePage; fail with context |
| E064 | `_digit_text` | Retry via BasePage; fail with context |
| E065 | `_digit_text` | Retry via BasePage; fail with context |
| E066 | `_digit_text` | Retry via BasePage; fail with context |
| E067 | `_digit_text` | Retry via BasePage; fail with context |
| E068 | `_read_date` | Retry via BasePage; fail with context |
| E069 | `_count_for_heading` | Retry via BasePage; fail with context |
| E070 | `_count_for_heading` | Keep cleanup; preserve primary error |
| E071 | `_grid_near_heading` | Retry via BasePage; fail with context |
| E072 | `_painted_svg_digit` | Retry via BasePage; fail with context |
| E073 | `_painted_svg_digit` | Retry via BasePage; fail with context |
| E074 | `_painted_svg_digit` | Retry via BasePage; fail with context |
| E075 | `_painted_svg_digit` | Retry via BasePage; fail with context |
| E076 | `_survey_filled_digit` | Retry via BasePage; fail with context |
| E077 | `_survey_filled_digit` | Retry via BasePage; fail with context |
| E078 | `_survey_filled_digit` | Retry via BasePage; fail with context |
| E079 | `_read_authorities_status` | Retry via BasePage; fail with context |
| E080 | `_header_index` | Retry via BasePage; fail with context |
| E081 | `_row_trend` | Retry via BasePage; fail with context |
| E082 | `_status_rows.read_visible` | Retry via BasePage; fail with context |
| E083 | `_status_rows.read_visible` | Retry via BasePage; fail with context |
| E084 | `_names_under` | Retry via BasePage; fail with context |
| E085 | `_facility_near` | Retry via BasePage; fail with context |
| E086 | `_facility_near` | Retry via BasePage; fail with context |
| E087 | `_facility_sides` | Retry via BasePage; fail with context |
| E088 | `_facility_sides` | Retry via BasePage; fail with context |
| E089 | `_facility_sides` | Retry via BasePage; fail with context |
| E090 | `_name_rows.read_visible` | Retry via BasePage; fail with context |
| E091 | `_name_rows.read_visible` | Retry via BasePage; fail with context |
| E092 | `_read_missing_daily_report` | Retry via BasePage; fail with context |

## Delivery step 3: Authorities status Screen 2

Offline results (`result/084-step3-offline.xml`): 42 passed, 2 failed, 0 skipped.

VisualTable failures and final-grade trend failures propagate. Extraction restores the report and preserves the primary error.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E093 | `wait_for_screen_2_idle` | Documented optional UI; fail if present and unreadable |
| E094 | `wait_for_screen_3_idle` | Documented optional UI; fail if present and unreadable |
| E095 | `_click_page_nav` | Retry through BasePage.retry_with_backoff; fail with context |
| E096 | `_click_page_nav` | Retry through BasePage.retry_with_backoff; fail with context |
| E097 | `_visible_nav_names` | Narrowed and documented cleanup |
| E098 | `_visible_nav_names` | Narrowed and documented cleanup |
| E099 | `_locator_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E100 | `_locator_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E101 | `select_screen_2_filter` | Retry through BasePage.retry_with_backoff; fail with context |
| E102 | `select_screen_3_filter` | Retry through BasePage.retry_with_backoff; fail with context |
| E103 | `_first_visible_phrase` | Retry through BasePage.retry_with_backoff; fail with context |
| E104 | `screen_2_section_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E105 | `screen_3_section_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E106 | `_selected_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E107 | `_visual_for_phrase` | Retry through BasePage.retry_with_backoff; fail with context |
| E108 | `_nearest_metric` | Retry through BasePage.retry_with_backoff; fail with context |
| E109 | `_nearest_metric` | Retry through BasePage.retry_with_backoff; fail with context |
| E110 | `_metric_from_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E111 | `_protection_blob` | Retry through BasePage.retry_with_backoff; fail with context |
| E112 | `_protection_blob` | Retry through BasePage.retry_with_backoff; fail with context |
| E113 | `_service_targets_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E114 | `_service_targets_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E115 | `_service_targets_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E116 | `_painted_chart_groups` | Raise contextual failure |
| E117 | `_painted_chart_groups` | Retry through BasePage.retry_with_backoff; fail with context |
| E118 | `_service_visual_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E119 | `_visible_text_nodes` | Retry through BasePage.retry_with_backoff; fail with context |
| E120 | `_visible_text_nodes` | Retry through BasePage.retry_with_backoff; fail with context |
| E121 | `_read_service_targets.read_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E122 | `_read_service_targets.read_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E123 | `_read_service_targets` | Raise contextual failure |
| E124 | `_read_service_targets` | Narrowed and documented cleanup |
| E125 | `_service_targets_from_locators.absorb` | Retry through BasePage.retry_with_backoff; fail with context |
| E126 | `_service_targets_from_locators.absorb` | Retry through BasePage.retry_with_backoff; fail with context |
| E127 | `_service_targets_from_locators` | Retry through BasePage.retry_with_backoff; fail with context |
| E128 | `_aria_blob` | Retry through BasePage.retry_with_backoff; fail with context |
| E129 | `_service_targets_from_aria` | Retry through BasePage.retry_with_backoff; fail with context |
| E130 | `_service_chart_heading` | Retry through BasePage.retry_with_backoff; fail with context |
| E131 | `_service_chart_heading` | Retry through BasePage.retry_with_backoff; fail with context |
| E132 | `_nested_frame_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E133 | `_nested_frame_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E134 | `_trends_heading` | Retry through BasePage.retry_with_backoff; fail with context |
| E135 | `_trends_heading` | Narrowed and documented cleanup |
| E136 | `_chart_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E137 | `_largest_plot` | Retry through BasePage.retry_with_backoff; fail with context |
| E138 | `_chart_candidates` | Retry through BasePage.retry_with_backoff; fail with context |
| E139 | `_chart_candidates` | Retry through BasePage.retry_with_backoff; fail with context |
| E140 | `_open_tab_chart` | Retry through BasePage.retry_with_backoff; fail with context |
| E141 | `_open_tab_chart` | Retry through BasePage.retry_with_backoff; fail with context |
| E142 | `_open_tab_chart` | Retry through BasePage.retry_with_backoff; fail with context |
| E143 | `_open_tab_chart` | Retry through BasePage.retry_with_backoff; fail with context |
| E144 | `_read_grade_trends` | Narrowed and documented cleanup |
| E145 | `_view_label_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E146 | `_view_label_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E147 | `_open_screen_2_view` | Retry through BasePage.retry_with_backoff; fail with context |
| E148 | `_open_screen_2_view` | Retry through BasePage.retry_with_backoff; fail with context |
| E149 | `_open_screen_2_view` | Raise contextual failure |
| E150 | `_district_score_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E151 | `_district_score_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E152 | `_selection_facts` | Retry through BasePage.retry_with_backoff; fail with context |
| E153 | `_clear_marked` | Narrowed and documented cleanup |
| E154 | `_mark_table_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E155 | `_read_marked_table` | Retry through BasePage.retry_with_backoff; fail with context |
| E156 | `_read_marked_table` | Raise contextual failure |
| E157 | `_read_district_grid.read_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E158 | `_read_district_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E159 | `_read_district_grid` | Raise contextual failure |
| E160 | `_read_district_grid` | Raise contextual failure |
| E161 | `_read_district_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E162 | `_final_grade_ready` | Retry through BasePage.retry_with_backoff; fail with context |
| E163 | `_final_grade_ready` | Retry through BasePage.retry_with_backoff; fail with context |
| E164 | `select_sub_tab` | Narrowed and documented cleanup |
| E165 | `select_sub_tab` | Retry through BasePage.retry_with_backoff; fail with context |
| E166 | `select_sub_tab` | Retry through BasePage.retry_with_backoff; fail with context |
| E167 | `_wait_sub_tab_ready` | Preserved explicit failure with specific exceptions |
| E168 | `_wait_sub_tab_ready` | Preserved explicit failure with specific exceptions |
| E169 | `_mark_sub_tab` | Retry through BasePage.retry_with_backoff; fail with context |
| E170 | `_clear_sub_tab_mark` | Narrowed and documented cleanup |
| E171 | `_mark_screen2_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E172 | `_plot_target` | Retry through BasePage.retry_with_backoff; fail with context |
| E173 | `_plot_target` | Retry through BasePage.retry_with_backoff; fail with context |
| E174 | `_native_score_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E175 | `_native_score_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E176 | `_native_score_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E177 | `_read_plain_grid.read_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E178 | `_read_plain_grid.read_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E179 | `_read_plain_grid.read_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E180 | `_read_plain_grid.read_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E181 | `_read_plain_grid.read_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E182 | `_export_search_roots` | Retry through BasePage.retry_with_backoff; fail with context |
| E183 | `_compact_back_box` | Retry through BasePage.retry_with_backoff; fail with context |
| E184 | `_compact_back_box` | Retry through BasePage.retry_with_backoff; fail with context |
| E185 | `_click_back_via_pointer` | Narrowed and documented cleanup |
| E186 | `_click_back_to_report` | Narrowed and documented cleanup |
| E187 | `_click_back_to_report` | Narrowed and documented cleanup |
| E188 | `_click_back_to_report` | Narrowed and documented cleanup |
| E189 | `_click_back_to_report` | Narrowed and documented cleanup |
| E190 | `_click_back_to_report` | Narrowed and documented cleanup |
| E191 | `_back_button_gone` | Narrowed and documented cleanup |
| E192 | `_back_button_gone` | Narrowed and documented cleanup |
| E193 | `_leave_show_as_table` | Narrowed and documented cleanup |
| E194 | `_menu_blocks_back` | Narrowed and documented cleanup |
| E195 | `_dismiss_context_menu` | Narrowed and documented cleanup |
| E196 | `_back_to_report` | Narrowed and documented cleanup |
| E197 | `_click_show_table_in_any_frame` | Retry through BasePage.retry_with_backoff; fail with context |
| E198 | `_click_show_table_in_any_frame` | Raise contextual failure |
| E199 | `_open_menu_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E200 | `_open_menu_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E201 | `_open_show_as_table` | Retry through BasePage.retry_with_backoff; fail with context |
| E202 | `_open_show_as_table` | Narrowed and documented cleanup |
| E203 | `_open_show_as_table` | Raise contextual failure |
| E204 | `_open_show_as_table` | Raise contextual failure |
| E205 | `_open_show_as_table` | Raise contextual failure |
| E206 | `_open_show_as_table` | Raise contextual failure |
| E207 | `extract_visual_as_table` | Preserved explicit failure with specific exceptions |
| E208 | `extract_visual_as_table` | Raise contextual failure |
| E209 | `extract_visual_as_table` | Narrowed and documented cleanup |
| E210 | `extract_visual_as_table` | Narrowed and documented cleanup |
| E211 | `_visible_export_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E212 | `_visible_export_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E213 | `_selected_option_date` | Retry through BasePage.retry_with_backoff; fail with context |
| E214 | `_report_content_frame` | Preserved explicit failure with specific exceptions |
| E215 | `_chart_score_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E216 | `_scores_for_axis_dates` | Retry through BasePage.retry_with_backoff; fail with context |
| E217 | `_scores_for_axis_dates` | Retry through BasePage.retry_with_backoff; fail with context |
| E218 | `_scores_for_axis_dates` | Raise contextual failure |
| E219 | `_scores_for_axis_dates` | Raise contextual failure |
| E220 | `_scores_for_axis_dates` | Retry through BasePage.retry_with_backoff; fail with context |
| E221 | `_scores_for_axis_dates` | Narrowed and documented cleanup |
| E222 | `_walk_chart_scores` | Retry through BasePage.retry_with_backoff; fail with context |
| E223 | `_walk_chart_scores` | Raise contextual failure |
| E224 | `_walk_chart_scores` | Raise contextual failure |
| E225 | `_walk_chart_scores` | Raise contextual failure |
| E226 | `_final_grade_grid_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E227 | `_final_grade_plot_rows` | Preserved explicit failure with specific exceptions |
| E228 | `_read_final_grade_trend` | Retry through BasePage.retry_with_backoff; fail with context |
| E229 | `_largest_chart_plot` | Retry through BasePage.retry_with_backoff; fail with context |
| E230 | `_largest_chart_plot` | Retry through BasePage.retry_with_backoff; fail with context |
| E231 | `_final_grade_from_chart_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E232 | `_final_grade_from_chart_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E233 | `_read_plot_table` | Retry through BasePage.retry_with_backoff; fail with context |
| E234 | `_read_plot_table` | Raise contextual failure |
| E235 | `_read_table_data` | Retry through BasePage.retry_with_backoff; fail with context |

## Delivery step 4: Authorities status Screen 3 and block filters

Offline results (`result/084-step4-offline.xml`): 47 passed, 0 failed, 0 skipped.

The Screen 3 and YAML callers do not catch reader errors; missing sections in the YAML caller fail the test.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E236 | `_screen3_authority_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E237 | `_screen3_authority_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E238 | `_mark_screen3_summary_hosts` | Retry through BasePage.retry_with_backoff; fail with context |
| E239 | `_clear_screen3_summary_hosts` | Narrowed and documented cleanup |
| E240 | `_cell_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E241 | `_read_screen3_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E242 | `_read_screen3_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E243 | `_read_screen3_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E244 | `_read_screen3_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E245 | `_read_screen3_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E246 | `_read_screen3_table` | Retry through BasePage.retry_with_backoff; fail with context |
| E247 | `_screen3_map_plot` | Retry through BasePage.retry_with_backoff; fail with context |
| E248 | `_screen3_map_plot` | Retry through BasePage.retry_with_backoff; fail with context |
| E249 | `_click_show_table_menuitem` | Retry through BasePage.retry_with_backoff; fail with context |
| E250 | `_click_show_table_menuitem` | Retry through BasePage.retry_with_backoff; fail with context |
| E251 | `_click_show_table_menuitem` | Raise contextual failure |
| E252 | `_click_show_table_menuitem` | Narrowed and documented cleanup |
| E253 | `_report_export_roots` | Retry through BasePage.retry_with_backoff; fail with context |
| E254 | `_non_authority_export_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E255 | `_non_authority_export_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E256 | `_non_authority_export_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E257 | `_compact_back_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E258 | `_read_open_export_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E259 | `_read_open_export_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E260 | `_probe_show_table` | Narrowed and documented cleanup |
| E261 | `_probe_show_table` | Narrowed and documented cleanup |
| E262 | `_read_show_as_table_summary` | Raise contextual failure |
| E263 | `_active_page_caption` | Retry through BasePage.retry_with_backoff; fail with context |
| E264 | `_click_targets_button` | Narrowed and documented cleanup |
| E265 | `_click_targets_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E266 | `_click_targets_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E267 | `_click_targets_button` | Raise contextual failure |
| E268 | `_task_slicer_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E269 | `_caption_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E270 | `_caption_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E271 | `wait_for_block_idle` | Documented optional UI; fail if present and unreadable |
| E272 | `_select_block_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E273 | `_select_block_label` | Raise contextual failure |
| E274 | `_select_block_label` | Narrowed and documented cleanup |
| E275 | `_filter_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E276 | `_select_titled_checkbox` | Retry through BasePage.retry_with_backoff; fail with context |
| E277 | `_select_titled_checkbox` | Raise contextual failure |
| E278 | `_select_titled_checkbox` | Retry through BasePage.retry_with_backoff; fail with context |
| E279 | `_select_titled_checkbox` | Narrowed and documented cleanup |
| E280 | `_click_filter_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E281 | `_click_filter_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E282 | `_header_dates` | Retry through BasePage.retry_with_backoff; fail with context |
| E283 | `_clear_block_filter` | Raise contextual failure |
| E284 | `_checked_slicer_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E285 | `_sandbox_chip` | Retry through BasePage.retry_with_backoff; fail with context |
| E286 | `_value_for_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E287 | `_value_for_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E288 | `_value_for_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E289 | `_value_for_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E290 | `_value_for_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E291 | `_value_for_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E292 | `_value_for_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E293 | `_value_for_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E294 | `_value_for_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E295 | `_read_block_filter` | Retry through BasePage.retry_with_backoff; fail with context |
| E296 | `_read_block_filter` | Retry through BasePage.retry_with_backoff; fail with context |
| E297 | `_click_named` | Raise contextual failure |
| E298 | `_click_named` | Raise contextual failure |

## Delivery step 5: Authorities status remaining screens

Offline results (`result/084-step5-offline.xml`): 204 passed, 3 failed, 0 skipped.

The three failures are the pre-existing baseline failures in tests/unit/test_failure_screenshot.py and tests/unit/test_report_descriptions.py. Narrow chart-coordinate parsing handlers now raise contextual failures.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E299 | `_visible_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E300 | `_first_visible_node` | Retry through BasePage.retry_with_backoff; fail with context |
| E301 | `_first_visible_node` | Retry through BasePage.retry_with_backoff; fail with context |
| E302 | `_visual_blob` | Retry through BasePage.retry_with_backoff; fail with context |
| E303 | `_visual_blob` | Narrowed and documented cleanup |
| E304 | `_visual_blob` | Retry through BasePage.retry_with_backoff; fail with context |
| E305 | `_visual_blob` | Preserved explicit failure with specific exceptions |
| E306 | `_donut_measure_blob` | Retry through BasePage.retry_with_backoff; fail with context |
| E307 | `_donut_measure_blob` | Retry through BasePage.retry_with_backoff; fail with context |
| E308 | `_donut_measure_blob` | Narrowed and documented cleanup |
| E309 | `_caption_column_measure` | Retry through BasePage.retry_with_backoff; fail with context |
| E310 | `_read_typed_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E311 | `_read_typed_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E312 | `_read_typed_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E313 | `_read_typed_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E314 | `_numbers_after_title` | Retry through BasePage.retry_with_backoff; fail with context |
| E315 | `_read_name_list` | Retry through BasePage.retry_with_backoff; fail with context |
| E316 | `_read_name_list` | Retry through BasePage.retry_with_backoff; fail with context |
| E317 | `_read_name_list` | Preserved explicit failure with specific exceptions |
| E318 | `_read_summary` | Preserved explicit failure with specific exceptions |
| E319 | `_summary_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E320 | `_holiday_authority_count` | Retry through BasePage.retry_with_backoff; fail with context |
| E321 | `_survey_filled_count` | Retry through BasePage.retry_with_backoff; fail with context |
| E322 | `_survey_filled_count` | Retry through BasePage.retry_with_backoff; fail with context |
| E323 | `_survey_filled_count` | Retry through BasePage.retry_with_backoff; fail with context |
| E324 | `_survey_filled_count` | Retry through BasePage.retry_with_backoff; fail with context |
| E325 | `_survey_filled_count` | Retry through BasePage.retry_with_backoff; fail with context |
| E326 | `_survey_filled_count` | Retry through BasePage.retry_with_backoff; fail with context |
| E327 | `_survey_out_of_count` | Retry through BasePage.retry_with_backoff; fail with context |
| E328 | `_survey_out_of_count` | Retry through BasePage.retry_with_backoff; fail with context |
| E329 | `_bracket_near_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E330 | `_named_control` | Retry through BasePage.retry_with_backoff; fail with context |
| E331 | `_named_control` | Retry through BasePage.retry_with_backoff; fail with context |
| E332 | `_visible_header_folds` | Retry through BasePage.retry_with_backoff; fail with context |
| E333 | `_visible_header_folds` | Retry through BasePage.retry_with_backoff; fail with context |
| E334 | `_visible_data_grids` | Retry through BasePage.retry_with_backoff; fail with context |
| E335 | `_visible_data_grids` | Retry through BasePage.retry_with_backoff; fail with context |
| E336 | `_tab_box_and_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E337 | `_tab_box_and_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E338 | `_tab_box_and_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E339 | `_await_tab_measure_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E340 | `_await_tab_measure_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E341 | `_visuals_under_tab` | Retry through BasePage.retry_with_backoff; fail with context |
| E342 | `_visuals_under_tab` | Retry through BasePage.retry_with_backoff; fail with context |
| E343 | `_read_target_for_headers` | Retry through BasePage.retry_with_backoff; fail with context |
| E344 | `_active_tab_root` | Retry through BasePage.retry_with_backoff; fail with context |
| E345 | `_covering_grid_below_tab` | Retry through BasePage.retry_with_backoff; fail with context |
| E346 | `_mark_tab_visuals` | Retry through BasePage.retry_with_backoff; fail with context |
| E347 | `_mark_tab_visuals` | Retry through BasePage.retry_with_backoff; fail with context |
| E348 | `_await_active_tab_root` | Retry through BasePage.retry_with_backoff; fail with context |
| E349 | `_grid_containing_header` | Retry through BasePage.retry_with_backoff; fail with context |
| E350 | `_grid_containing_header` | Retry through BasePage.retry_with_backoff; fail with context |
| E351 | `_grid_containing_header` | Retry through BasePage.retry_with_backoff; fail with context |
| E352 | `_header_candidate_texts` | Retry through BasePage.retry_with_backoff; fail with context |
| E353 | `_mark_header_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E354 | `_mark_header_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E355 | `_mark_header_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E356 | `_mark_header_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E357 | `_mark_header_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E358 | `_visual_for_headers` | Retry through BasePage.retry_with_backoff; fail with context |
| E359 | `_visual_for_headers` | Retry through BasePage.retry_with_backoff; fail with context |
| E360 | `_read_header_viewport` | Retry through BasePage.retry_with_backoff; fail with context |
| E361 | `_read_header_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E362 | `_grid_for_headers` | Retry through BasePage.retry_with_backoff; fail with context |
| E363 | `_grid_for_headers` | Retry through BasePage.retry_with_backoff; fail with context |
| E364 | `_grid_for_headers` | Retry through BasePage.retry_with_backoff; fail with context |
| E365 | `_grid_for_headers` | Retry through BasePage.retry_with_backoff; fail with context |
| E366 | `_menu_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E367 | `_menu_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E368 | `_read_pivot_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E369 | `_read_pivot_rows.read_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E370 | `_read_pivot_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E371 | `_read_table_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E372 | `_pivot_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E373 | `_pivot_matrix` | Retry through BasePage.retry_with_backoff; fail with context |
| E374 | `_visible_export_grids` | Retry through BasePage.retry_with_backoff; fail with context |
| E375 | `_visible_export_grids` | Retry through BasePage.retry_with_backoff; fail with context |
| E376 | `_absorb_export_bucket` | Retry through BasePage.retry_with_backoff; fail with context |
| E377 | `_indicator_bool` | Preserved explicit failure with specific exceptions |
| E378 | `_mark_role_card` | Retry through BasePage.retry_with_backoff; fail with context |
| E379 | `_clear_role_card` | Narrowed and documented cleanup |
| E380 | `_municipality_node` | Preserved explicit failure with specific exceptions |
| E381 | `_read_labeled_bars` | Retry through BasePage.retry_with_backoff; fail with context |
| E382 | `_describe_tab_visuals` | Narrowed and documented cleanup |
| E383 | `_describe_tab_visuals` | Narrowed and documented cleanup |
| E384 | `_describe_tab_visuals` | Narrowed and documented cleanup |
| E385 | `_describe_tab_visuals` | Narrowed and documented cleanup |
| E386 | `_column_header_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E387 | `_column_header_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E388 | `_split_grid_for_distinctive` | Retry through BasePage.retry_with_backoff; fail with context |
| E389 | `_split_grid_for_distinctive` | Retry through BasePage.retry_with_backoff; fail with context |
| E390 | `_await_split_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E391 | `_frame_grid_covering_headers` | Retry through BasePage.retry_with_backoff; fail with context |
| E392 | `_nearest_grid_under_tab` | Retry through BasePage.retry_with_backoff; fail with context |
| E393 | `_visuals_opening_below_tab` | Retry through BasePage.retry_with_backoff; fail with context |
| E394 | `_visuals_opening_below_tab` | Retry through BasePage.retry_with_backoff; fail with context |
| E395 | `_column_band_below_tab` | Retry through BasePage.retry_with_backoff; fail with context |
| E396 | `_column_pairs_in_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E397 | `_describe_gap_chart` | Narrowed and documented cleanup |
| E398 | `_describe_gap_chart` | Narrowed and documented cleanup |
| E399 | `_describe_gap_chart` | Narrowed and documented cleanup |

## Delivery step 6: Hosen status initial screens and filters

Offline results (`result/084-step6-offline.xml`): 54 passed, 0 failed, 0 skipped.

Hosen sanity callers skip only when a successful visibility check reports an absent section.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E400 | `section_anchor_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E401 | `_hide_visible_spinner` | Documented optional UI; fail if present and unreadable |
| E402 | `_select_smart_filter` | Retry through BasePage.retry_with_backoff; fail with context |
| E403 | `_select_smart_filter` | Retry through BasePage.retry_with_backoff; fail with context |
| E404 | `_select_smart_filter` | Retry through BasePage.retry_with_backoff; fail with context |
| E405 | `_select_smart_filter` | Raise contextual failure |
| E406 | `_click_open_choice` | Retry through BasePage.retry_with_backoff; fail with context |
| E407 | `_click_open_choice` | Raise contextual failure |
| E408 | `_filter_value_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E409 | `_smart_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E410 | `_smart_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E411 | `_smart_filter_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E412 | `_report_frames` | Retry through BasePage.retry_with_backoff; fail with context |
| E413 | `_unnamed_comboboxes` | Retry through BasePage.retry_with_backoff; fail with context |
| E414 | `_unnamed_comboboxes` | Retry through BasePage.retry_with_backoff; fail with context |
| E415 | `_select_unnamed_combobox` | Raise contextual failure |
| E416 | `_frames_under` | Retry through BasePage.retry_with_backoff; fail with context |
| E417 | `_visible_listbox` | Retry through BasePage.retry_with_backoff; fail with context |
| E418 | `_visible_listbox` | Retry through BasePage.retry_with_backoff; fail with context |
| E419 | `_frame_has_slicer_date_combobox` | Retry through BasePage.retry_with_backoff; fail with context |
| E420 | `_visible_named_option` | Retry through BasePage.retry_with_backoff; fail with context |
| E421 | `_visible_named_option` | Retry through BasePage.retry_with_backoff; fail with context |
| E422 | `_read_screen_1_date` | Retry through BasePage.retry_with_backoff; fail with context |
| E423 | `_read_screen_1_date` | Retry through BasePage.retry_with_backoff; fail with context |
| E424 | `_mark_titled_dropdown` | Retry through BasePage.retry_with_backoff; fail with context |
| E425 | `_mark_card` | Retry through BasePage.retry_with_backoff; fail with context |
| E426 | `_clear_card_mark` | Narrowed and documented cleanup |
| E427 | `_read_card` | Retry through BasePage.retry_with_backoff; fail with context |
| E428 | `_read_card` | Retry through BasePage.retry_with_backoff; fail with context |
| E429 | `_read_card` | Retry through BasePage.retry_with_backoff; fail with context |
| E430 | `_read_card` | Retry through BasePage.retry_with_backoff; fail with context |
| E431 | `_read_card` | Retry through BasePage.retry_with_backoff; fail with context |
| E432 | `_visible_missing_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E433 | `_visible_resilience_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E434 | `_node_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E435 | `_node_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E436 | `_click_named_control` | Retry through BasePage.retry_with_backoff; fail with context |
| E437 | `_click_named_control` | Retry through BasePage.retry_with_backoff; fail with context |
| E438 | `_navigation_scopes` | Retry through BasePage.retry_with_backoff; fail with context |
| E439 | `_smart_filter_shell_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E440 | `_smart_filter_shell_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E441 | `screen_2_section_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E442 | `_read_screen_2_title` | Retry through BasePage.retry_with_backoff; fail with context |
| E443 | `_read_screen_2_title` | Retry through BasePage.retry_with_backoff; fail with context |
| E444 | `_header_fields` | Retry through BasePage.retry_with_backoff; fail with context |
| E445 | `_header_fields` | Retry through BasePage.retry_with_backoff; fail with context |
| E446 | `_breakdown_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E447 | `_breakdown_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E448 | `_breakdown_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E449 | `_visible_breakdown_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E450 | `_visible_breakdown_rows` | Retry through BasePage.retry_with_backoff; fail with context |

## Delivery step 7: Hosen status charts and export tables

Offline results (`result/084-step7-offline.xml`): 59 passed, 0 failed, 0 skipped.

The main frame is skipped explicitly in _sandbox_text. Nested cleanup failures propagate unless a primary error is active.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E451 | `_mark_visual_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E452 | `_mark_visual_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E453 | `_clear_mark` | Narrowed and documented cleanup |
| E454 | `_read_totals_sibling` | Retry through BasePage.retry_with_backoff; fail with context |
| E455 | `_read_totals_sibling` | Retry through BasePage.retry_with_backoff; fail with context |
| E456 | `_read_totals_sibling` | Retry through BasePage.retry_with_backoff; fail with context |
| E457 | `_trends_container` | Retry through BasePage.retry_with_backoff; fail with context |
| E458 | `_trends_container` | Retry through BasePage.retry_with_backoff; fail with context |
| E459 | `_date_textbox` | Retry through BasePage.retry_with_backoff; fail with context |
| E460 | `_date_textbox` | Retry through BasePage.retry_with_backoff; fail with context |
| E461 | `_read_textbox_date` | Retry through BasePage.retry_with_backoff; fail with context |
| E462 | `_fill_date_textbox` | Retry through BasePage.retry_with_backoff; fail with context |
| E463 | `_filter_shell_texts` | Retry through BasePage.retry_with_backoff; fail with context |
| E464 | `_filter_shell_texts` | Retry through BasePage.retry_with_backoff; fail with context |
| E465 | `_chip_for_role_names` | Retry through BasePage.retry_with_backoff; fail with context |
| E466 | `_chip_for_role_names` | Retry through BasePage.retry_with_backoff; fail with context |
| E467 | `_chip_for_role_names` | Retry through BasePage.retry_with_backoff; fail with context |
| E468 | `_pressed_level` | Retry through BasePage.retry_with_backoff; fail with context |
| E469 | `_press_level_button` | Raise contextual failure |
| E470 | `_read_split_title` | Retry through BasePage.retry_with_backoff; fail with context |
| E471 | `_read_split_title` | Retry through BasePage.retry_with_backoff; fail with context |
| E472 | `screen_3_section_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E473 | `screen_4_section_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E474 | `_host_has_plot` | Retry through BasePage.retry_with_backoff; fail with context |
| E475 | `_host_has_plot` | Retry through BasePage.retry_with_backoff; fail with context |
| E476 | `_host_has_plot` | Retry through BasePage.retry_with_backoff; fail with context |
| E477 | `_ranked_chart_nodes` | Retry through BasePage.retry_with_backoff; fail with context |
| E478 | `_ranked_chart_nodes` | Retry through BasePage.retry_with_backoff; fail with context |
| E479 | `_ranked_chart_nodes` | Retry through BasePage.retry_with_backoff; fail with context |
| E480 | `_ranked_chart_nodes` | Retry through BasePage.retry_with_backoff; fail with context |
| E481 | `_title_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E482 | `_title_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E483 | `_chart_host` | Narrowed and documented cleanup |
| E484 | `_chart_title_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E485 | `_sandbox_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E486 | `_sandbox_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E487 | `_legend_near` | Retry through BasePage.retry_with_backoff; fail with context |
| E488 | `_legend_from_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E489 | `_legend_from_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E490 | `_read_chart` | Retry through BasePage.retry_with_backoff; fail with context |
| E491 | `_export_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E492 | `_export_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E493 | `_export_grid` | Retry through BasePage.retry_with_backoff; fail with context |
| E494 | `_plot_click_target` | Preserved explicit failure with specific exceptions |
| E495 | `_plot_click_target` | Retry through BasePage.retry_with_backoff; fail with context |
| E496 | `_plot_click_target` | Preserved explicit failure with specific exceptions |
| E497 | `_plot_click_target` | Retry through BasePage.retry_with_backoff; fail with context |
| E498 | `_plot_click_target` | Retry through BasePage.retry_with_backoff; fail with context |
| E499 | `_clear_plot_mark` | Narrowed and documented cleanup |
| E500 | `_export_header_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E501 | `_export_header_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E502 | `_visible_export_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E503 | `_visible_export_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E504 | `_visible_export_rows` | Retry through BasePage.retry_with_backoff; fail with context |

## Delivery step 8: Fleet charts and tooltips

Offline results (`result/084-step8-offline.xml`): 63 passed, 0 failed, 0 skipped.

Fleet tooltip validation now propagates title and tooltip read errors.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E505 | `reset_dashboard_filters` | Narrowed and documented cleanup |
| E506 | `click_table_row` | Raise contextual failure |
| E507 | `_node_contains_any_title` | Retry through BasePage.retry_with_backoff; fail with context |
| E508 | `_count_interactive_bars` | Retry through BasePage.retry_with_backoff; fail with context |
| E509 | `_count_interactive_bars` | Retry through BasePage.retry_with_backoff; fail with context |
| E510 | `chart_section` | Retry through BasePage.retry_with_backoff; fail with context |
| E511 | `chart_section` | Retry through BasePage.retry_with_backoff; fail with context |
| E512 | `chart_section` | Retry through BasePage.retry_with_backoff; fail with context |
| E513 | `tooltip` | Retry through BasePage.retry_with_backoff; fail with context |
| E514 | `tooltip` | Retry through BasePage.retry_with_backoff; fail with context |
| E515 | `_is_chart_tooltip` | Retry through BasePage.retry_with_backoff; fail with context |
| E516 | `_tooltip_is_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E517 | `_tooltip_is_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E518 | `_read_visible_tooltip_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E519 | `_iter_chart_shapes` | Retry through BasePage.retry_with_backoff; fail with context |
| E520 | `_iter_chart_shapes` | Retry through BasePage.retry_with_backoff; fail with context |
| E521 | `_shapes_for_segment_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E522 | `_shapes_for_segment_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E523 | `_shapes_for_segment_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E524 | `_shapes_for_segment_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E525 | `_shapes_for_segment_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E526 | `_hover_chart_shapes` | Retry through BasePage.retry_with_backoff; fail with context |
| E527 | `_segment_label_target` | Retry through BasePage.retry_with_backoff; fail with context |
| E528 | `_pin_segment_tooltip` | Retry through BasePage.retry_with_backoff; fail with context |
| E529 | `_pin_segment_tooltip` | Raise contextual failure |
| E530 | `_pin_segment_tooltip` | Narrowed and documented cleanup |
| E531 | `hover_chart_segment._hover_until_match` | Retry through BasePage.retry_with_backoff; fail with context |
| E532 | `hover_chart_segment._hover_until_match` | Retry through BasePage.retry_with_backoff; fail with context |
| E533 | `hover_chart_segment._hover_until_match` | Retry through BasePage.retry_with_backoff; fail with context |
| E534 | `hover_chart_segment._hover_until_match` | Raise contextual failure |
| E535 | `hover_chart_segment` | Retry through BasePage.retry_with_backoff; fail with context |
| E536 | `hover_chart_segment` | Retry through BasePage.retry_with_backoff; fail with context |
| E537 | `hover_chart_segment` | Raise contextual failure |
| E538 | `hover_chart_segment` | Retry through BasePage.retry_with_backoff; fail with context |
| E539 | `hover_chart` | Raise contextual failure |
| E540 | `hover_chart` | Retry through BasePage.retry_with_backoff; fail with context |
| E541 | `hover_chart` | Retry through BasePage.retry_with_backoff; fail with context |

## Delivery step 9: Fleet hierarchy and drilldown

Offline results (`result/084-step9-offline.xml`): 67 passed, 0 failed, 0 skipped.

Drilldown tests skip only for confirmed unavailable controls. Tooltip dismissal tries its alternative actions and fails if errors leave the tooltip visible.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E542 | `dismiss_tooltip` | Narrowed and documented cleanup |
| E543 | `dismiss_tooltip` | Narrowed and documented cleanup |
| E544 | `dismiss_tooltip` | Narrowed and documented cleanup |
| E545 | `dismiss_tooltip` | Narrowed and documented cleanup |
| E546 | `dismiss_tooltip` | Narrowed and documented cleanup |
| E547 | `_chart_visual_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E548 | `_chart_visual_host` | Retry through BasePage.retry_with_backoff; fail with context |
| E549 | `_reveal_chart_header` | Retry through BasePage.retry_with_backoff; fail with context |
| E550 | `_reveal_chart_header` | Raise contextual failure |
| E551 | `_reveal_chart_header` | Retry through BasePage.retry_with_backoff; fail with context |
| E552 | `_reveal_chart_header` | Raise contextual failure |
| E553 | `_control_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E554 | `_header_action_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E555 | `_header_action_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E556 | `_header_action_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E557 | `_header_action_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E558 | `_header_action_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E559 | `_header_action_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E560 | `_find_expand_hierarchy_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E561 | `_find_expand_hierarchy_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E562 | `_find_expand_hierarchy_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E563 | `_find_expand_hierarchy_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E564 | `_find_expand_hierarchy_button` | Retry through BasePage.retry_with_backoff; fail with context |
| E565 | `_is_header_button_enabled` | Retry through BasePage.retry_with_backoff; fail with context |
| E566 | `_is_header_button_enabled` | Retry through BasePage.retry_with_backoff; fail with context |
| E567 | `_is_header_button_enabled` | Retry through BasePage.retry_with_backoff; fail with context |
| E568 | `_is_header_button_enabled` | Retry through BasePage.retry_with_backoff; fail with context |
| E569 | `_find_visible_drilldown_action` | Retry through BasePage.retry_with_backoff; fail with context |
| E570 | `_find_visible_drilldown_action` | Retry through BasePage.retry_with_backoff; fail with context |
| E571 | `_find_visible_drilldown_action` | Retry through BasePage.retry_with_backoff; fail with context |
| E572 | `_click_tooltip_drilldown_action` | Raise contextual failure |
| E573 | `probe_expand_hierarchy` | Raise contextual failure |
| E574 | `probe_expand_hierarchy` | Raise contextual failure |
| E575 | `probe_expand_hierarchy` | Retry through BasePage.retry_with_backoff; fail with context |
| E576 | `_try_click_header_expand` | Raise contextual failure |
| E577 | `assert_expand_hierarchy_visible` | Raise contextual failure |
| E578 | `assert_expand_hierarchy_visible` | Narrowed and documented cleanup |
| E579 | `expand_chart_hierarchy` | Raise contextual failure |
| E580 | `expand_chart_hierarchy` | Raise contextual failure |
| E581 | `_find_visible_collapse_action` | Retry through BasePage.retry_with_backoff; fail with context |
| E582 | `_find_visible_collapse_action` | Retry through BasePage.retry_with_backoff; fail with context |
| E583 | `drill_up_chart` | Raise contextual failure |
| E584 | `drill_up_chart` | Raise contextual failure |
| E585 | `reset_chart_hierarchy` | Narrowed and documented cleanup |
| E586 | `reset_chart_hierarchy` | Narrowed and documented cleanup |
| E587 | `get_chart_segment_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E588 | `get_chart_segment_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E589 | `get_chart_segment_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E590 | `get_chart_segment_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E591 | `get_chart_segment_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E592 | `expand_via_tooltip_drilldown` | Raise contextual failure |
| E593 | `expand_via_tooltip_drilldown` | Raise contextual failure |

## Delivery step 10: Credit consumption overlay

Offline results (`result/084-step10-offline.xml`): 73 passed, 0 failed, 0 skipped.

Also migrated 70 narrower browser-error handlers in the credit consumption page. Alternative overlay-closing actions are retained, and the closing method fails if the overlay remains visible.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E594 | `_close_info_popup` | Narrowed and documented cleanup |
| E595 | `_info_popup_marker` | Documented optional UI; fail if present and unreadable |
| E596 | `_info_popup_marker` | Documented optional UI; fail if present and unreadable |
| E597 | `_iter_visual_boxes` | Narrowed and documented cleanup |
| E598 | `_iter_visual_boxes` | Narrowed and documented cleanup |
| E599 | `_click_overlay_close_visual` | Narrowed and documented cleanup |
| E600 | `_click_overlay_close_visual` | Narrowed and documented cleanup |
| E601 | `_overlay_box_from_marker` | Narrowed and documented cleanup |
| E602 | `_click_info_overlay_close_shape` | Narrowed and documented cleanup |
| E603 | `_click_topmost_at` | Narrowed and documented cleanup |
| E604 | `_click_topmost_at` | Narrowed and documented cleanup |

## Delivery step 11: Marsal readers

Offline results (`result/084-step11-offline.xml`): 77 passed, 0 failed, 0 skipped.

Date and filter reads now raise contextual failures.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E605 | `wait_for_dashboard_idle` | Documented optional UI; fail if present and unreadable |
| E606 | `_lookup_filter_dropdown_once` | Retry through BasePage.retry_with_backoff; fail with context |
| E607 | `_lookup_filter_dropdown_once` | Retry through BasePage.retry_with_backoff; fail with context |
| E608 | `_lookup_filter_dropdown_once` | Retry through BasePage.retry_with_backoff; fail with context |
| E609 | `_select_filter_value` | Raise contextual failure |
| E610 | `_combobox_name_for_caption` | Retry through BasePage.retry_with_backoff; fail with context |
| E611 | `_combobox_name_for_caption` | Retry through BasePage.retry_with_backoff; fail with context |
| E612 | `_role_frame` | Retry through BasePage.retry_with_backoff; fail with context |
| E613 | `_role_frame` | Retry through BasePage.retry_with_backoff; fail with context |
| E614 | `_caption_boxes` | Retry through BasePage.retry_with_backoff; fail with context |
| E615 | `_caption_boxes` | Retry through BasePage.retry_with_backoff; fail with context |
| E616 | `_row_combobox` | Retry through BasePage.retry_with_backoff; fail with context |
| E617 | `_matching_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E618 | `_matching_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E619 | `_title_node` | Retry through BasePage.retry_with_backoff; fail with context |
| E620 | `_title_node` | Retry through BasePage.retry_with_backoff; fail with context |
| E621 | `_title_node` | Retry through BasePage.retry_with_backoff; fail with context |
| E622 | `_items_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E623 | `_items_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E624 | `_needle_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E625 | `_needle_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E626 | `_paired_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E627 | `_paired_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E628 | `_percent_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E629 | `_percent_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E630 | `_percent_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E631 | `_visual_container` | Retry through BasePage.retry_with_backoff; fail with context |
| E632 | `_visual_container` | Retry through BasePage.retry_with_backoff; fail with context |
| E633 | `_date_fields` | Retry through BasePage.retry_with_backoff; fail with context |
| E634 | `_date_fields` | Retry through BasePage.retry_with_backoff; fail with context |
| E635 | `_title_box` | Retry through BasePage.retry_with_backoff; fail with context |
| E636 | `_title_box` | Retry through BasePage.retry_with_backoff; fail with context |
| E637 | `_displayed` | Retry through BasePage.retry_with_backoff; fail with context |
| E638 | `apply_dashboard_filters` | Retry through BasePage.retry_with_backoff; fail with context |
| E639 | `apply_dashboard_filters` | Retry through BasePage.retry_with_backoff; fail with context |
| E640 | `_control_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E641 | `_control_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E642 | `_report_surface_frames` | Retry through BasePage.retry_with_backoff; fail with context |
| E643 | `_image_inside_chart` | Retry through BasePage.retry_with_backoff; fail with context |
| E644 | `_combobox_boxes` | Retry through BasePage.retry_with_backoff; fail with context |
| E645 | `_combobox_boxes` | Retry through BasePage.retry_with_backoff; fail with context |
| E646 | `_horizontal_gap` | Retry through BasePage.retry_with_backoff; fail with context |
| E647 | `_sidebar_logo` | Retry through BasePage.retry_with_backoff; fail with context |
| E648 | `_sidebar_logo` | Retry through BasePage.retry_with_backoff; fail with context |
| E649 | `_logo_width` | Retry through BasePage.retry_with_backoff; fail with context |
| E650 | `_require_sidebar_logo` | Retry through BasePage.retry_with_backoff; fail with context |
| E651 | `_brand_visible_slice` | Retry through BasePage.retry_with_backoff; fail with context |
| E652 | `_visible_phrase` | Retry through BasePage.retry_with_backoff; fail with context |
| E653 | `_visible_phrase` | Retry through BasePage.retry_with_backoff; fail with context |
| E654 | `_read_filter_values` | Retry through BasePage.retry_with_backoff; fail with context |
| E655 | `_row_hosts` | Retry through BasePage.retry_with_backoff; fail with context |
| E656 | `_row_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E657 | `_row_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E658 | `_row_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E659 | `_row_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E660 | `_named_kpi_variant` | Retry through BasePage.retry_with_backoff; fail with context |
| E661 | `_card_value_under_title` | Retry through BasePage.retry_with_backoff; fail with context |
| E662 | `_metric_card_number` | Retry through BasePage.retry_with_backoff; fail with context |
| E663 | `_metric_card_number` | Retry through BasePage.retry_with_backoff; fail with context |
| E664 | `_metric_card_number` | Retry through BasePage.retry_with_backoff; fail with context |
| E665 | `_kpi_value` | Retry through BasePage.retry_with_backoff; fail with context |
| E666 | `_kpi_value` | Retry through BasePage.retry_with_backoff; fail with context |
| E667 | `_info_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E668 | `_info_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E669 | `_nonempty_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E670 | `_nonempty_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E671 | `_nonempty_visual` | Retry through BasePage.retry_with_backoff; fail with context |
| E672 | `_chart_rows` | Retry through BasePage.retry_with_backoff; fail with context |
| E673 | `_read_data_visual` | Raise contextual failure |
| E674 | `_read_data_visual` | Raise contextual failure |
| E675 | `_read_card` | Retry through BasePage.retry_with_backoff; fail with context |

## Delivery step 12: Portal page

Offline results (`result/084-step12-offline.xml`): 82 passed, 0 failed, 0 skipped.

Portal navigation caller tests/sanity/test_portal_navigation.py propagates reader errors. Archive navigation remains available when the default catalog times out. Configured external-auth behavior is retained.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E676 | `_first_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E677 | `_filter_locator` | Retry through BasePage.retry_with_backoff; fail with context |
| E678 | `_landing_control_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E679 | `login` | Raise contextual failure |
| E680 | `login` | Raise contextual failure |
| E681 | `login` | Raise contextual failure |
| E682 | `enter_catalog_from_landing` | Preserved explicit failure with specific exceptions |
| E683 | `_wait_section_rendered` | Retry through BasePage.retry_with_backoff; fail with context |
| E684 | `_wait_section_rendered` | Retry through BasePage.retry_with_backoff; fail with context |
| E685 | `_visible_snippets` | Retry through BasePage.retry_with_backoff; fail with context |
| E686 | `_menu_text_appeared` | Retry through BasePage.retry_with_backoff; fail with context |
| E687 | `operational_environment_options` | Retry through BasePage.retry_with_backoff; fail with context |
| E688 | `operational_environment_options` | Retry through BasePage.retry_with_backoff; fail with context |
| E689 | `operational_environment_options` | Raise contextual failure |
| E690 | `_exposes_option_list` | Retry through BasePage.retry_with_backoff; fail with context |
| E691 | `_visible_option_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E692 | `_visible_option_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E693 | `_dismiss_oauth_popup` | Narrowed and documented cleanup |
| E694 | `_dismiss_oauth_popup` | Narrowed and documented cleanup |
| E695 | `_dismiss_oauth_popup` | Narrowed and documented cleanup |
| E696 | `_dismiss_oauth_popup` | Narrowed and documented cleanup |
| E697 | `_sweep_oauth_popups` | Narrowed and documented cleanup |
| E698 | `_sweep_oauth_popups` | Narrowed and documented cleanup |
| E699 | `_oauth_settled_reason` | Retry through BasePage.retry_with_backoff; fail with context |
| E700 | `open_dashboard` | Preserved explicit failure with specific exceptions |
| E701 | `open_dashboard` | Narrowed and documented cleanup |
| E702 | `_open_catalog_card` | Raise contextual failure |
| E703 | `_select_archive_segment` | Retry through BasePage.retry_with_backoff; fail with context |
| E704 | `_select_archive_segment` | Raise contextual failure |
| E705 | `_select_archive_segment` | Retry through BasePage.retry_with_backoff; fail with context |
| E706 | `_banner_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E707 | `_banner_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E708 | `assert_dashboard_loaded` | Preserved explicit failure with specific exceptions |
| E709 | `assert_dashboard_loaded` | Preserved explicit failure with specific exceptions |
| E710 | `assert_dashboard_loaded` | Preserved explicit failure with specific exceptions |
| E711 | `_report_content_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E712 | `back_to_catalog` | Preserved explicit failure with specific exceptions |

## Delivery step 13: Public inquiries readers

Offline results (`result/084-step13-offline.xml`): 104 passed, 0 failed, 0 skipped.

_read_grid propagates failures from _read_via_show_as_table. Narrower browser and coordinate-parsing handlers were also migrated. The grid-wait test fixture now initializes BasePage.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E713 | `_read_via_show_as_table` | Preserved explicit failure with specific exceptions |
| E714 | `_read_via_show_as_table` | Narrowed and documented cleanup |
| E715 | `_chart_host_ok` | Retry through BasePage.retry_with_backoff; fail with context |
| E716 | `_displayed_title_is` | Retry through BasePage.retry_with_backoff; fail with context |

## Delivery step 14: Rescue capabilities readers

Offline results (`result/084-step14-offline.xml`): 92 passed, 0 failed, 0 skipped.

Filter errors retain their original causes. Graph labels must be read from the report. Missing filter values still lead to option selection; alternative frames and quote variants are checked only after a normal absence timeout.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E717 | `wait_for_dashboard_idle` | Documented optional UI; fail if present and unreadable |
| E718 | `_select_filter` | Preserved explicit failure with specific exceptions |
| E719 | `_select_filter` | Preserved explicit failure with specific exceptions |
| E720 | `_select_filter` | Preserved explicit failure with specific exceptions |
| E721 | `_select_filter` | Preserved explicit failure with specific exceptions |
| E722 | `_wait_for_token_shells` | Retry through BasePage.retry_with_backoff; fail with context |
| E723 | `_scan_token_shells` | Retry through BasePage.retry_with_backoff; fail with context |
| E724 | `_scan_token_shells` | Retry through BasePage.retry_with_backoff; fail with context |
| E725 | `_matches_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E726 | `_matches_label` | Retry through BasePage.retry_with_backoff; fail with context |
| E727 | `_field_box` | Retry through BasePage.retry_with_backoff; fail with context |
| E728 | `_shell_has_value` | Retry through BasePage.retry_with_backoff; fail with context |
| E729 | `_shell_has_value` | Retry through BasePage.retry_with_backoff; fail with context |
| E730 | `_visible_option` | Retry through BasePage.retry_with_backoff; fail with context |
| E731 | `_visual_still_loading` | Documented optional UI; fail if present and unreadable |
| E732 | `_combobox_name` | Retry through BasePage.retry_with_backoff; fail with context |
| E733 | `_combobox_name` | Retry through BasePage.retry_with_backoff; fail with context |
| E734 | `_combobox_name` | Retry through BasePage.retry_with_backoff; fail with context |
| E735 | `_combobox_name` | Retry through BasePage.retry_with_backoff; fail with context |
| E736 | `_click_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E737 | `_click_text` | Raise contextual failure |
| E738 | `_click_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E739 | `_click_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E740 | `_click_text` | Raise contextual failure |
| E741 | `_snap` | Retry through BasePage.retry_with_backoff; fail with context |
| E742 | `_total_row_present` | Retry through BasePage.retry_with_backoff; fail with context |
| E743 | `_total_row_present` | Retry through BasePage.retry_with_backoff; fail with context |
| E744 | `_phrase` | Retry through BasePage.retry_with_backoff; fail with context |
| E745 | `_scroll_exact` | Retry through BasePage.retry_with_backoff; fail with context |

## Delivery step 15: Secondary authentication

Offline results (`result/084-step15-offline.xml`): 96 passed, 0 failed, 0 skipped.

Domain callers pass their owning page. Authentication confirmation is submitted once, and password errors omit submitted values.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E746 | `_visible` | Documented optional UI; fail if present and unreadable |
| E747 | `_shown_now` | Documented optional UI; fail if present and unreadable |
| E748 | `_arcgis_root_now` | Documented optional UI; fail if present and unreadable |
| E749 | `_agamim_auth_tab` | Documented optional UI; fail if present and unreadable |
| E750 | `arcgis_gate_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E751 | `arcgis_gate_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E752 | `bypass_secondary_auth` | Raise contextual failure |
| E753 | `bypass_secondary_auth` | Narrowed and documented cleanup |
| E754 | `_confirm_arcgis_dialog` | Retry through BasePage.retry_with_backoff; fail with context |
| E755 | `_confirm_arcgis_dialog` | Raise contextual failure |
| E756 | `_pause_for_user` | Raise contextual failure |
| E757 | `_wait_for_auth_tab_to_close` | Retry through BasePage.retry_with_backoff; fail with context |

## Delivery step 16: Status picture readers

Offline results (`result/084-step16-offline.xml`): 102 passed, 0 failed, 0 skipped.

The status-picture sanity caller now fails when card, category, or ranking data is missing.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E758 | `select_operation` | Preserved explicit failure with specific exceptions |
| E759 | `read_alerts_by_category` | Retry through BasePage.retry_with_backoff; fail with context |
| E760 | `_ranking_from_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E761 | `_ranking_from_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E762 | `_ranking_group` | Retry through BasePage.retry_with_backoff; fail with context |
| E763 | `_ranking_group` | Retry through BasePage.retry_with_backoff; fail with context |
| E764 | `_scroll_ranking` | Retry through BasePage.retry_with_backoff; fail with context |
| E765 | `_scroll_ranking` | Raise contextual failure |
| E766 | `_scroll_ranking` | Retry through BasePage.retry_with_backoff; fail with context |
| E767 | `_scroll_ranking` | Retry through BasePage.retry_with_backoff; fail with context |
| E768 | `_drag_ranking_thumb` | Retry through BasePage.retry_with_backoff; fail with context |
| E769 | `_value_on_node` | Retry through BasePage.retry_with_backoff; fail with context |
| E770 | `_value_on_node` | Retry through BasePage.retry_with_backoff; fail with context |
| E771 | `_range_total_in_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E772 | `_range_total_in_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E773 | `_range_total_in_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E774 | `_range_total_in_scope` | Raise contextual failure |
| E775 | `_range_total_in_scope` | Retry through BasePage.retry_with_backoff; fail with context |
| E776 | `_categories_from_chart` | Retry through BasePage.retry_with_backoff; fail with context |
| E777 | `_pair_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E778 | `_aria_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E779 | `_aria_labels` | Retry through BasePage.retry_with_backoff; fail with context |
| E780 | `_titled_container` | Retry through BasePage.retry_with_backoff; fail with context |
| E781 | `_titled_container` | Retry through BasePage.retry_with_backoff; fail with context |
| E782 | `_titled_container` | Retry through BasePage.retry_with_backoff; fail with context |
| E783 | `_date_fields_visible` | Retry through BasePage.retry_with_backoff; fail with context |
| E784 | `_gauge_scale` | Retry through BasePage.retry_with_backoff; fail with context |
| E785 | `_pair_options` | Retry through BasePage.retry_with_backoff; fail with context |
| E786 | `_pair_options` | Retry through BasePage.retry_with_backoff; fail with context |

## Delivery step 17: Shared components

Offline results (`result/084-step17-offline.xml`): 267 passed, 3 failed, 0 skipped.

Domain pages pass their owning page to shared components. The three failures are the pre-existing baseline failures.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E789 | `_container` | Retry through BasePage.retry_with_backoff; fail with context |
| E790 | `_container` | Retry through BasePage.retry_with_backoff; fail with context |
| E791 | `_texts` | Retry through BasePage.retry_with_backoff; fail with context |
| E792 | `_texts` | Retry through BasePage.retry_with_backoff; fail with context |
| E793 | `_points_from_marks` | Retry through BasePage.retry_with_backoff; fail with context |
| E794 | `_points_from_marks` | Retry through BasePage.retry_with_backoff; fail with context |
| E795 | `_dropdown_shows_selection` | Retry through BasePage.retry_with_backoff; fail with context |
| E796 | `clear_search` | Retry through BasePage.retry_with_backoff; fail with context |
| E797 | `count_data_marks` | Retry through BasePage.retry_with_backoff; fail with context |
| E798 | `count_data_marks` | Retry through BasePage.retry_with_backoff; fail with context |
| E799 | `_first_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E800 | `displayed_title_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E801 | `displayed_title_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E802 | `read_rows` | Preserved explicit failure with specific exceptions |
| E803 | `read_rows` | Preserved explicit failure with specific exceptions |
| E804 | `read_rows` | Narrowed and documented cleanup |
| E805 | `_require_click_target` | Preserved explicit failure with specific exceptions |
| E806 | `_click_at` | Preserved explicit failure with specific exceptions |
| E807 | `_click_overlay` | Preserved explicit failure with specific exceptions |
| E808 | `_click_show_as_table` | Preserved explicit failure with specific exceptions |

## Delivery step 18: Shared portal, base page, and browser session

Offline results (`result/084-step18-offline.xml`): 273 passed, 3 failed, 0 skipped.

Legacy retry callers retain their behavior, and recovery errors are recorded.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E787 | `retry_with_backoff` | Preserved explicit failure with specific exceptions |
| E788 | `retry_with_backoff` | Narrowed and documented cleanup |

## Delivery step 18: Shared portal

Offline results (`result/084-step18-offline.xml`): 273 passed, 3 failed, 0 skipped.

The three failures are the pre-existing baseline failures.

Live verification is deferred while the concurrent live test process is running.

| ID | Function | Disposition |
| --- | --- | --- |
| E809 | `_report_frame` | Retry through BasePage.retry_with_backoff; fail with context |
| E810 | `_last_refresh_caption_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E811 | `_last_refresh_caption_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E812 | `_last_refresh_caption_text` | Retry through BasePage.retry_with_backoff; fail with context |
| E813 | `_click_even_if_hidden` | Raise contextual failure |
| E814 | `_is_portal_home` | Retry through BasePage.retry_with_backoff; fail with context |
| E815 | `_is_portal_home` | Retry through BasePage.retry_with_backoff; fail with context |
| E816 | `_is_login_page` | Retry through BasePage.retry_with_backoff; fail with context |
| E817 | `_page_debug_summary` | Narrowed and documented cleanup |
| E818 | `_is_portal_profile_error` | Retry through BasePage.retry_with_backoff; fail with context |
| E819 | `_recover_from_portal_glitch` | Raise contextual failure |
| E820 | `_open_all_products_catalog` | Retry through BasePage.retry_with_backoff; fail with context |
| E821 | `_open_all_products_catalog` | Preserved explicit failure with specific exceptions |
| E822 | `_open_all_products_catalog` | Preserved explicit failure with specific exceptions |
| E823 | `_catalog_shows_no_products` | Documented optional UI; fail if present and unreadable |
| E824 | `_switch_catalog_to_archive` | Raise contextual failure |
| E825 | `_open_dashboard_via_portal_search` | Raise contextual failure |
| E826 | `_auto_click_hitachbrut` | Retry through BasePage.retry_with_backoff; fail with context |
| E827 | `_auto_click_hitachbrut` | Raise contextual failure |
| E828 | `_auto_click_hitachbrut` | Raise contextual failure |
| E829 | `_auto_click_hitachbrut` | Raise contextual failure |
| E830 | `_ensure_authenticated` | Raise contextual failure |
| E831 | `navigate` | Retry through BasePage.retry_with_backoff; fail with context |
| E832 | `navigate` | Raise contextual failure |
| E833 | `reload_and_measure_ready_ms` | Raise contextual failure |

| ID | Function | Disposition |
| --- | --- | --- |
| B001 | `install_single_tab_policy` | Raise contextual failure |
| B002 | `_on_new_page` | Preserve loading and Microsoft SSO popups; fail for other unreadable tabs |
| B003 | `_on_new_page` | Raise contextual failure and leave the unknown tab open |
| B004 | `_on_new_page` | Narrowed and documented cleanup |
| B005 | `_on_new_page` | Raise contextual failure |
| B006 | `ensure_single_tab` | Narrowed and documented cleanup; preserve SSO tabs |
| B007 | `ensure_single_tab` | Narrowed and documented cleanup |
| B008 | `wait_for_auth_popups_to_finish` | Tolerate only confirmed closed popups |
| B009 | `save_auth_state` | Narrowed warning without exposing session data |

## Final offline audit

### Optional UI and cleanup

All 15 optional UI entries in `pages/` and `core/`, plus B008 in `browser_session.py`, were reviewed. Each has a local explanation. Absence is established by a successful presence check, a documented visibility timeout on an open page, or a confirmed closed popup or detached frame. Failed reads of present content propagate.

`tests/unit/test_page_reader_errors.py` optional UI and cleanup selection: 43 passed (`result/084-optional-cleanup.xml`). This includes absent overlays and spinners, persistent spinners, unreadable optional content, closed browsers, and cleanup failures preserving the original error.

### Final rescan

All 833 inventoried handlers in `pages/` and `core/`, and all 9 browser-session handlers, have a recorded disposition. The current source contains 387 exception handlers across these locations.

Remaining broad handlers:
- `core/base_page.py`, `BasePage.retry_with_backoff`: the central retry loop. With `retry_on`, only specified errors are retried; unexpected errors propagate and exhaustion raises. Callers omitting `retry_on` retain legacy retry behavior and still fail when retries are exhausted.
- `core/base_page.py`, recovery callback: records the recovery error as a note on the final failure.
- `pages/authorities_status/page.py`, `extract_visual_as_table`: catches `BaseException` only to dismiss the menu, then raises the original or contextual error.

Remaining narrower non-raising handlers are documented diagnostics, retry-state bookkeeping for variables not yet initialized, parsing alternatives, bounded polling, or alternative reading strategies that preserve explicit reader failures.

### Caller audit

Audited `tests/`, `conftest.py`, `pages/`, and `core/`.
- `tests/e2e/test_edge_cases.py`: visibility errors in the cascading-filter and refresh tests now fail through `BasePage.retry_with_backoff`.
- `tests/helpers/db_parity_engine.py`: map container and map text reads now fail instead of falling back or returning `None`.
- `pages/public_inquiries/page.py`: corrected five parsing handlers that referenced an undefined exception variable.
- `tests/helpers/dashboard_fixture.py` retries navigation once for transient portal problems and raises if the second attempt fails.
- Root `conftest.py` retains diagnostic, reporting, and session-teardown handlers, which do not supply assertion data.

### Offline comparison

`tests/unit` and `tests/helpers/sanity_yaml`: 289 passed, 3 failed, 0 errors, 0 skipped (`result/084-final-offline.xml`). The three failures are the pre-existing baseline failures.

No previously recorded offline test changed its result.

Tests without a recorded baseline result (135):

| Test | Current |
| --- | --- |
| `tests/unit/test_page_reader_errors.py::test_retry_preserves_successful_values[None]` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_preserves_successful_values[False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_preserves_successful_values[0]` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_preserves_successful_values[]` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_preserves_successful_values[value4]` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_preserves_successful_values[value5]` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_recovers_from_transient_timeout` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_exhaustion_fails_with_context` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_does_not_repeat_parsing_errors` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_propagates_programming_errors` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_stops_when_browser_is_closed` | passed |
| `tests/unit/test_page_reader_errors.py::test_retry_records_recovery_failure` | passed |
| `tests/unit/test_page_reader_errors.py::test_legacy_retry_behavior` | passed |
| `tests/unit/test_page_reader_errors.py::test_virtual_grid_propagates_row_read_failure` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_filter_labels[success]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_filter_labels[empty]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_filter_labels[transient]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_filter_labels[exhausted]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_filter_labels[closed]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_section_visibility[success]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_section_visibility[absent]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_section_visibility[transient]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_section_visibility[exhausted]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen1_caller_propagates_section_failure[False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen1_caller_propagates_section_failure[True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_status_rows_do_not_return_partial_data[success]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_status_rows_do_not_return_partial_data[transient]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_status_rows_do_not_return_partial_data[exhausted]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_optional_spinner[absent]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_optional_spinner[stuck]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_optional_spinner[closed]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_marker_cleanup[False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_marker_cleanup[True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_dropdown_cleanup_failure` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen2_visual_table_failure[success]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen2_visual_table_failure[empty]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen2_visual_table_failure[failure]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen2_district_grid[success]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen2_district_grid[transient]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen2_district_grid[exhausted]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_final_grade_does_not_fallback_after_read_failure[read]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_final_grade_does_not_fallback_after_read_failure[timeout]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_extract_table_cleanup[False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_extract_table_cleanup[True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen3_cells_and_filters[_cell_text]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen3_cells_and_filters[_checked_slicer_labels]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_screen3_cleanup` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_remaining_grid_readers[_column_header_labels]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_remaining_grid_readers[_visible_data_grids]` | passed |
| `tests/unit/test_page_reader_errors.py::test_authorities_remaining_cleanup` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_initial_visibility` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_optional_spinner[False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_optional_spinner[True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_card_cleanup` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_chart_date_reader` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_sandbox_text_skips_main_frame[success]` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_sandbox_text_skips_main_frame[transient]` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_sandbox_text_skips_main_frame[exhausted]` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_chart_cleanup` | passed |
| `tests/unit/test_page_reader_errors.py::test_fleet_tooltip_visibility` | passed |
| `tests/unit/test_page_reader_errors.py::test_fleet_reset_cleanup` | passed |
| `tests/unit/test_page_reader_errors.py::test_fleet_tooltip_validation_propagates_failures[title]` | passed |
| `tests/unit/test_page_reader_errors.py::test_fleet_tooltip_validation_propagates_failures[tooltip]` | passed |
| `tests/unit/test_page_reader_errors.py::test_fleet_hierarchy_control_label` | passed |
| `tests/unit/test_page_reader_errors.py::test_fleet_drilldown_failure_does_not_skip[read]` | passed |
| `tests/unit/test_page_reader_errors.py::test_fleet_drilldown_failure_does_not_skip[timeout]` | passed |
| `tests/unit/test_page_reader_errors.py::test_fleet_dismiss_tooltip_cleanup` | passed |
| `tests/unit/test_page_reader_errors.py::test_credit_period_reader` | passed |
| `tests/unit/test_page_reader_errors.py::test_credit_optional_info_overlay[absent]` | passed |
| `tests/unit/test_page_reader_errors.py::test_credit_optional_info_overlay[closed]` | passed |
| `tests/unit/test_page_reader_errors.py::test_credit_optional_info_overlay[stuck]` | passed |
| `tests/unit/test_page_reader_errors.py::test_credit_optional_info_overlay[unreadable]` | passed |
| `tests/unit/test_page_reader_errors.py::test_credit_table_cleanup` | passed |
| `tests/unit/test_page_reader_errors.py::test_marsal_logo_reader` | passed |
| `tests/unit/test_page_reader_errors.py::test_marsal_date_and_filter_failures` | passed |
| `tests/unit/test_page_reader_errors.py::test_marsal_optional_spinner[False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_marsal_optional_spinner[True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_portal_landing_control_reader` | passed |
| `tests/unit/test_page_reader_errors.py::test_portal_popup_cleanup` | passed |
| `tests/unit/test_page_reader_errors.py::test_portal_environment_options` | passed |
| `tests/unit/test_page_reader_errors.py::test_portal_dashboard_loading` | passed |
| `tests/unit/test_page_reader_errors.py::test_portal_archive_navigation` | passed |
| `tests/unit/test_page_reader_errors.py::test_public_inquiries_chart_titles` | passed |
| `tests/unit/test_page_reader_errors.py::test_public_inquiries_grid_propagates_table_failure` | passed |
| `tests/unit/test_page_reader_errors.py::test_public_inquiries_table_cleanup[False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_public_inquiries_table_cleanup[True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_filter_and_graph_readers` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_filter_preserves_cause` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_optional_spinners[absent]` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_optional_spinners[hidden]` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_optional_spinners[stuck]` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_optional_spinners[closed]` | passed |
| `tests/unit/test_page_reader_errors.py::test_secondary_auth_gate_reader` | passed |
| `tests/unit/test_page_reader_errors.py::test_secondary_auth_optional_screens` | passed |
| `tests/unit/test_page_reader_errors.py::test_secondary_auth_confirmation_failure` | passed |
| `tests/unit/test_page_reader_errors.py::test_secondary_auth_cleanup` | passed |
| `tests/unit/test_page_reader_errors.py::test_status_picture_category_reader` | passed |
| `tests/unit/test_page_reader_errors.py::test_status_picture_ranking_reader` | passed |
| `tests/unit/test_page_reader_errors.py::test_status_picture_gauge_reader` | passed |
| `tests/unit/test_page_reader_errors.py::test_status_picture_callers_fail_on_missing_data[card]` | passed |
| `tests/unit/test_page_reader_errors.py::test_status_picture_callers_fail_on_missing_data[category]` | passed |
| `tests/unit/test_page_reader_errors.py::test_status_picture_callers_fail_on_missing_data[ranking]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_component_readers[chart-True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_component_readers[chart-False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_component_readers[slicer-True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_component_readers[slicer-False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_component_readers[visual-True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_component_readers[visual-False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_component_readers[table-True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_component_readers[table-False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_visual_absent_title` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_visual_table_cleanup[False]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_visual_table_cleanup[True]` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_portal_login_reader` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_portal_empty_catalog` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_browser_preserves_microsoft_popup` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_browser_unknown_tab_fails` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_browser_cleanup` | passed |
| `tests/unit/test_page_reader_errors.py::test_shared_browser_closed_auth_popup` | passed |
| `tests/unit/test_page_reader_errors.py::test_alerts_population_reader` | passed |
| `tests/unit/test_page_reader_errors.py::test_public_inquiries_coordinate_parse_failure` | passed |
| `tests/unit/test_page_reader_errors.py::test_db_parity_map_read_failure` | passed |
| `tests/unit/test_page_reader_errors.py::test_refresh_caption_reads_html_and_svg[html]` | passed |
| `tests/unit/test_page_reader_errors.py::test_refresh_caption_reads_html_and_svg[svg]` | passed |
| `tests/unit/test_page_reader_errors.py::test_refresh_caption_reads_html_and_svg[error]` | passed |
| `tests/unit/test_page_reader_errors.py::test_refresh_caption_reads_html_and_svg[svg_error]` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_tab_alternative_click[alternative]` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_tab_alternative_click[all_blocked]` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_tab_alternative_click[read_error]` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_tab_alternative_click[closed]` | passed |
| `tests/unit/test_page_reader_errors.py::test_rescue_graph_reads_multiline_snapshot_label` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_listbox_detached_frame[detached]` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_listbox_detached_frame[detaches_during_read]` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_listbox_detached_frame[unreadable]` | passed |
| `tests/unit/test_page_reader_errors.py::test_hosen_listbox_detached_frame[closed]` | passed |

At the time of this offline audit, another process was running live tests in the same workspace. Subsequent live results are recorded below.

### Diff review

Compared the changed source and tests with the working tree saved before implementation. Existing assertions and Playwright expectation checks are unchanged. No existing function was removed. Signature changes add optional keyword-only arguments. No new cross-module private imports were added, and `core/` contains no newly added dashboard-specific knowledge. All changed readers use `BasePage.retry_with_backoff`. Test changes only make previously suppressed failures explicit; reference data is unchanged.

### Final disposition of every inventory entry

| ID | File | Function | Original classification | Final disposition |
| --- | --- | --- | --- | --- |
| E001 | `pages/authorities_status/page.py` | `wait_for_screen_1_idle` | optional UI | Tolerate documented absence only |
| E002 | `pages/authorities_status/page.py` | `_visible_slicer_control` | feeds an assertion | Retry via BasePage; fail with context |
| E003 | `pages/authorities_status/page.py` | `_visible_slicer_control` | feeds an assertion | Retry via BasePage; fail with context |
| E004 | `pages/authorities_status/page.py` | `_open_dropdown_away_from_clear` | feeds an assertion | Retry via BasePage; fail with context |
| E005 | `pages/authorities_status/page.py` | `_open_dropdown_away_from_clear` | feeds an assertion | Retry via BasePage; fail with context |
| E006 | `pages/authorities_status/page.py` | `_open_dropdown_away_from_clear` | feeds an assertion | Fail explicitly with context |
| E007 | `pages/authorities_status/page.py` | `_open_dropdown_away_from_clear` | feeds an assertion | Retry via BasePage; fail with context |
| E008 | `pages/authorities_status/page.py` | `_pick_open_filter_choice` | feeds an assertion | Retry via BasePage; fail with context |
| E009 | `pages/authorities_status/page.py` | `_pick_open_filter_choice` | feeds an assertion | Fail explicitly with context |
| E010 | `pages/authorities_status/page.py` | `_select_dropdown_label` | cleanup | Keep cleanup; preserve primary error |
| E011 | `pages/authorities_status/page.py` | `_current_filter_labels` | feeds an assertion | Retry via BasePage; fail with context |
| E012 | `pages/authorities_status/page.py` | `_select_date` | cleanup | Keep cleanup; preserve primary error |
| E013 | `pages/authorities_status/page.py` | `_visible_date_choice_row` | feeds an assertion | Retry via BasePage; fail with context |
| E014 | `pages/authorities_status/page.py` | `_visible_date_choice_row` | feeds an assertion | Retry via BasePage; fail with context |
| E015 | `pages/authorities_status/page.py` | `_date_listbox` | feeds an assertion | Retry via BasePage; fail with context |
| E016 | `pages/authorities_status/page.py` | `_date_listbox` | feeds an assertion | Retry via BasePage; fail with context |
| E017 | `pages/authorities_status/page.py` | `_visible_date_choice` | feeds an assertion | Retry via BasePage; fail with context |
| E018 | `pages/authorities_status/page.py` | `_visible_date_choice` | feeds an assertion | Retry via BasePage; fail with context |
| E019 | `pages/authorities_status/page.py` | `_date_scroll_container` | feeds an assertion | Retry via BasePage; fail with context |
| E020 | `pages/authorities_status/page.py` | `_date_scroll_container` | feeds an assertion | Retry via BasePage; fail with context |
| E021 | `pages/authorities_status/page.py` | `_wait_for_date_rows` | feeds an assertion | Retry via BasePage; fail with context |
| E022 | `pages/authorities_status/page.py` | `_visible_date_texts` | feeds an assertion | Retry via BasePage; fail with context |
| E023 | `pages/authorities_status/page.py` | `_visible_date_texts` | feeds an assertion | Retry via BasePage; fail with context |
| E024 | `pages/authorities_status/page.py` | `_first_visible_date_text` | feeds an assertion | Retry via BasePage; fail with context |
| E025 | `pages/authorities_status/page.py` | `_scroll_date_list` | feeds an assertion | Retry via BasePage; fail with context |
| E026 | `pages/authorities_status/page.py` | `_scroll_date_list` | feeds an assertion | Retry via BasePage; fail with context |
| E027 | `pages/authorities_status/page.py` | `_scroll_date_list` | feeds an assertion | Fail explicitly with context |
| E028 | `pages/authorities_status/page.py` | `_bump_scroll_top` | feeds an assertion | Fail explicitly with context |
| E029 | `pages/authorities_status/page.py` | `_visible_date_row` | feeds an assertion | Retry via BasePage; fail with context |
| E030 | `pages/authorities_status/page.py` | `_visible_date_row` | feeds an assertion | Retry via BasePage; fail with context |
| E031 | `pages/authorities_status/page.py` | `_raise_date_not_visible` | cleanup | Keep cleanup; preserve primary error |
| E032 | `pages/authorities_status/page.py` | `_raise_date_not_visible` | cleanup | Keep cleanup; preserve primary error |
| E033 | `pages/authorities_status/page.py` | `_sandbox_input` | feeds an assertion | Retry via BasePage; fail with context |
| E034 | `pages/authorities_status/page.py` | `_sandbox_input` | feeds an assertion | Retry via BasePage; fail with context |
| E035 | `pages/authorities_status/page.py` | `_sandbox_combo_for_placeholder` | feeds an assertion | Retry via BasePage; fail with context |
| E036 | `pages/authorities_status/page.py` | `_sandbox_combo_for_placeholder` | feeds an assertion | Retry via BasePage; fail with context |
| E037 | `pages/authorities_status/page.py` | `_sandbox_option_count` | feeds an assertion | Retry via BasePage; fail with context |
| E038 | `pages/authorities_status/page.py` | `_sandbox_option_count` | feeds an assertion | Fail explicitly with context |
| E039 | `pages/authorities_status/page.py` | `_sandbox_arrow` | feeds an assertion | Retry via BasePage; fail with context |
| E040 | `pages/authorities_status/page.py` | `_sandbox_arrow` | feeds an assertion | Retry via BasePage; fail with context |
| E041 | `pages/authorities_status/page.py` | `_sandbox_arrow` | feeds an assertion | Retry via BasePage; fail with context |
| E042 | `pages/authorities_status/page.py` | `_sandbox_dropdown_visible` | feeds an assertion | Retry via BasePage; fail with context |
| E043 | `pages/authorities_status/page.py` | `_open_sandbox_dropdown` | feeds an assertion | Fail explicitly with context |
| E044 | `pages/authorities_status/page.py` | `_open_sandbox_dropdown` | feeds an assertion | Fail explicitly with context |
| E045 | `pages/authorities_status/page.py` | `_open_sandbox_dropdown` | feeds an assertion | Retry via BasePage; fail with context |
| E046 | `pages/authorities_status/page.py` | `_pick_sandbox_choice` | feeds an assertion | Retry via BasePage; fail with context |
| E047 | `pages/authorities_status/page.py` | `_pick_sandbox_choice` | feeds an assertion | Retry via BasePage; fail with context |
| E048 | `pages/authorities_status/page.py` | `_pick_sandbox_choice` | feeds an assertion | Retry via BasePage; fail with context |
| E049 | `pages/authorities_status/page.py` | `_pick_sandbox_choice` | feeds an assertion | Fail explicitly with context |
| E050 | `pages/authorities_status/page.py` | `_pick_sandbox_choice` | feeds an assertion | Fail explicitly with context |
| E051 | `pages/authorities_status/page.py` | `_pick_sandbox_choice` | feeds an assertion | Fail explicitly with context |
| E052 | `pages/authorities_status/page.py` | `_sandbox_pick_now` | feeds an assertion | Fail explicitly with context |
| E053 | `pages/authorities_status/page.py` | `_chips` | feeds an assertion | Retry via BasePage; fail with context |
| E054 | `pages/authorities_status/page.py` | `_sandbox_selected_tokens` | feeds an assertion | Retry via BasePage; fail with context |
| E055 | `pages/authorities_status/page.py` | `_sandbox_combo_visible` | feeds an assertion | Retry via BasePage; fail with context |
| E056 | `pages/authorities_status/page.py` | `_sandbox_combo_visible` | feeds an assertion | Retry via BasePage; fail with context |
| E057 | `pages/authorities_status/page.py` | `_tokens_near_label` | feeds an assertion | Retry via BasePage; fail with context |
| E058 | `pages/authorities_status/page.py` | `_sandbox_tokens` | feeds an assertion | Retry via BasePage; fail with context |
| E059 | `pages/authorities_status/page.py` | `section_anchor_visible` | feeds an assertion | Retry via BasePage; fail with context |
| E060 | `pages/authorities_status/page.py` | `_section` | feeds an assertion | Retry via BasePage; fail with context |
| E061 | `pages/authorities_status/page.py` | `_section` | feeds an assertion | Retry via BasePage; fail with context |
| E062 | `pages/authorities_status/page.py` | `_section` | feeds an assertion | Retry via BasePage; fail with context |
| E063 | `pages/authorities_status/page.py` | `_svg_text` | feeds an assertion | Retry via BasePage; fail with context |
| E064 | `pages/authorities_status/page.py` | `_digit_text` | feeds an assertion | Retry via BasePage; fail with context |
| E065 | `pages/authorities_status/page.py` | `_digit_text` | feeds an assertion | Retry via BasePage; fail with context |
| E066 | `pages/authorities_status/page.py` | `_digit_text` | feeds an assertion | Retry via BasePage; fail with context |
| E067 | `pages/authorities_status/page.py` | `_digit_text` | feeds an assertion | Retry via BasePage; fail with context |
| E068 | `pages/authorities_status/page.py` | `_read_date` | feeds an assertion | Retry via BasePage; fail with context |
| E069 | `pages/authorities_status/page.py` | `_count_for_heading` | feeds an assertion | Retry via BasePage; fail with context |
| E070 | `pages/authorities_status/page.py` | `_count_for_heading` | cleanup | Keep cleanup; preserve primary error |
| E071 | `pages/authorities_status/page.py` | `_grid_near_heading` | feeds an assertion | Retry via BasePage; fail with context |
| E072 | `pages/authorities_status/page.py` | `_painted_svg_digit` | feeds an assertion | Retry via BasePage; fail with context |
| E073 | `pages/authorities_status/page.py` | `_painted_svg_digit` | feeds an assertion | Retry via BasePage; fail with context |
| E074 | `pages/authorities_status/page.py` | `_painted_svg_digit` | feeds an assertion | Retry via BasePage; fail with context |
| E075 | `pages/authorities_status/page.py` | `_painted_svg_digit` | feeds an assertion | Retry via BasePage; fail with context |
| E076 | `pages/authorities_status/page.py` | `_survey_filled_digit` | feeds an assertion | Retry via BasePage; fail with context |
| E077 | `pages/authorities_status/page.py` | `_survey_filled_digit` | feeds an assertion | Retry via BasePage; fail with context |
| E078 | `pages/authorities_status/page.py` | `_survey_filled_digit` | feeds an assertion | Retry via BasePage; fail with context |
| E079 | `pages/authorities_status/page.py` | `_read_authorities_status` | feeds an assertion | Retry via BasePage; fail with context |
| E080 | `pages/authorities_status/page.py` | `_header_index` | feeds an assertion | Retry via BasePage; fail with context |
| E081 | `pages/authorities_status/page.py` | `_row_trend` | feeds an assertion | Retry via BasePage; fail with context |
| E082 | `pages/authorities_status/page.py` | `_status_rows.read_visible` | feeds an assertion | Retry via BasePage; fail with context |
| E083 | `pages/authorities_status/page.py` | `_status_rows.read_visible` | feeds an assertion | Retry via BasePage; fail with context |
| E084 | `pages/authorities_status/page.py` | `_names_under` | feeds an assertion | Retry via BasePage; fail with context |
| E085 | `pages/authorities_status/page.py` | `_facility_near` | feeds an assertion | Retry via BasePage; fail with context |
| E086 | `pages/authorities_status/page.py` | `_facility_near` | feeds an assertion | Retry via BasePage; fail with context |
| E087 | `pages/authorities_status/page.py` | `_facility_sides` | feeds an assertion | Retry via BasePage; fail with context |
| E088 | `pages/authorities_status/page.py` | `_facility_sides` | feeds an assertion | Retry via BasePage; fail with context |
| E089 | `pages/authorities_status/page.py` | `_facility_sides` | feeds an assertion | Retry via BasePage; fail with context |
| E090 | `pages/authorities_status/page.py` | `_name_rows.read_visible` | feeds an assertion | Retry via BasePage; fail with context |
| E091 | `pages/authorities_status/page.py` | `_name_rows.read_visible` | feeds an assertion | Retry via BasePage; fail with context |
| E092 | `pages/authorities_status/page.py` | `_read_missing_daily_report` | feeds an assertion | Retry via BasePage; fail with context |
| E093 | `pages/authorities_status/page.py` | `wait_for_screen_2_idle` | optional UI | Documented optional UI; fail if present and unreadable |
| E094 | `pages/authorities_status/page.py` | `wait_for_screen_3_idle` | optional UI | Documented optional UI; fail if present and unreadable |
| E095 | `pages/authorities_status/page.py` | `_click_page_nav` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E096 | `pages/authorities_status/page.py` | `_click_page_nav` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E097 | `pages/authorities_status/page.py` | `_visible_nav_names` | cleanup | Narrowed and documented cleanup |
| E098 | `pages/authorities_status/page.py` | `_visible_nav_names` | cleanup | Narrowed and documented cleanup |
| E099 | `pages/authorities_status/page.py` | `_locator_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E100 | `pages/authorities_status/page.py` | `_locator_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E101 | `pages/authorities_status/page.py` | `select_screen_2_filter` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E102 | `pages/authorities_status/page.py` | `select_screen_3_filter` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E103 | `pages/authorities_status/page.py` | `_first_visible_phrase` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E104 | `pages/authorities_status/page.py` | `screen_2_section_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E105 | `pages/authorities_status/page.py` | `screen_3_section_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E106 | `pages/authorities_status/page.py` | `_selected_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E107 | `pages/authorities_status/page.py` | `_visual_for_phrase` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E108 | `pages/authorities_status/page.py` | `_nearest_metric` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E109 | `pages/authorities_status/page.py` | `_nearest_metric` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E110 | `pages/authorities_status/page.py` | `_metric_from_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E111 | `pages/authorities_status/page.py` | `_protection_blob` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E112 | `pages/authorities_status/page.py` | `_protection_blob` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E113 | `pages/authorities_status/page.py` | `_service_targets_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E114 | `pages/authorities_status/page.py` | `_service_targets_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E115 | `pages/authorities_status/page.py` | `_service_targets_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E116 | `pages/authorities_status/page.py` | `_painted_chart_groups` | feeds an assertion | Raise contextual failure |
| E117 | `pages/authorities_status/page.py` | `_painted_chart_groups` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E118 | `pages/authorities_status/page.py` | `_service_visual_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E119 | `pages/authorities_status/page.py` | `_visible_text_nodes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E120 | `pages/authorities_status/page.py` | `_visible_text_nodes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E121 | `pages/authorities_status/page.py` | `_read_service_targets.read_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E122 | `pages/authorities_status/page.py` | `_read_service_targets.read_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E123 | `pages/authorities_status/page.py` | `_read_service_targets` | feeds an assertion | Raise contextual failure |
| E124 | `pages/authorities_status/page.py` | `_read_service_targets` | cleanup | Narrowed and documented cleanup |
| E125 | `pages/authorities_status/page.py` | `_service_targets_from_locators.absorb` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E126 | `pages/authorities_status/page.py` | `_service_targets_from_locators.absorb` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E127 | `pages/authorities_status/page.py` | `_service_targets_from_locators` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E128 | `pages/authorities_status/page.py` | `_aria_blob` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E129 | `pages/authorities_status/page.py` | `_service_targets_from_aria` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E130 | `pages/authorities_status/page.py` | `_service_chart_heading` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E131 | `pages/authorities_status/page.py` | `_service_chart_heading` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E132 | `pages/authorities_status/page.py` | `_nested_frame_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E133 | `pages/authorities_status/page.py` | `_nested_frame_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E134 | `pages/authorities_status/page.py` | `_trends_heading` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E135 | `pages/authorities_status/page.py` | `_trends_heading` | cleanup | Narrowed and documented cleanup |
| E136 | `pages/authorities_status/page.py` | `_chart_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E137 | `pages/authorities_status/page.py` | `_largest_plot` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E138 | `pages/authorities_status/page.py` | `_chart_candidates` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E139 | `pages/authorities_status/page.py` | `_chart_candidates` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E140 | `pages/authorities_status/page.py` | `_open_tab_chart` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E141 | `pages/authorities_status/page.py` | `_open_tab_chart` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E142 | `pages/authorities_status/page.py` | `_open_tab_chart` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E143 | `pages/authorities_status/page.py` | `_open_tab_chart` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E144 | `pages/authorities_status/page.py` | `_read_grade_trends` | cleanup | Narrowed and documented cleanup |
| E145 | `pages/authorities_status/page.py` | `_view_label_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E146 | `pages/authorities_status/page.py` | `_view_label_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E147 | `pages/authorities_status/page.py` | `_open_screen_2_view` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E148 | `pages/authorities_status/page.py` | `_open_screen_2_view` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E149 | `pages/authorities_status/page.py` | `_open_screen_2_view` | feeds an assertion | Raise contextual failure |
| E150 | `pages/authorities_status/page.py` | `_district_score_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E151 | `pages/authorities_status/page.py` | `_district_score_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E152 | `pages/authorities_status/page.py` | `_selection_facts` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E153 | `pages/authorities_status/page.py` | `_clear_marked` | cleanup | Narrowed and documented cleanup |
| E154 | `pages/authorities_status/page.py` | `_mark_table_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E155 | `pages/authorities_status/page.py` | `_read_marked_table` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E156 | `pages/authorities_status/page.py` | `_read_marked_table` | feeds an assertion | Raise contextual failure |
| E157 | `pages/authorities_status/page.py` | `_read_district_grid.read_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E158 | `pages/authorities_status/page.py` | `_read_district_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E159 | `pages/authorities_status/page.py` | `_read_district_grid` | feeds an assertion | Raise contextual failure |
| E160 | `pages/authorities_status/page.py` | `_read_district_grid` | feeds an assertion | Raise contextual failure |
| E161 | `pages/authorities_status/page.py` | `_read_district_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E162 | `pages/authorities_status/page.py` | `_final_grade_ready` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E163 | `pages/authorities_status/page.py` | `_final_grade_ready` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E164 | `pages/authorities_status/page.py` | `select_sub_tab` | cleanup | Narrowed and documented cleanup |
| E165 | `pages/authorities_status/page.py` | `select_sub_tab` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E166 | `pages/authorities_status/page.py` | `select_sub_tab` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E167 | `pages/authorities_status/page.py` | `_wait_sub_tab_ready` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E168 | `pages/authorities_status/page.py` | `_wait_sub_tab_ready` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E169 | `pages/authorities_status/page.py` | `_mark_sub_tab` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E170 | `pages/authorities_status/page.py` | `_clear_sub_tab_mark` | cleanup | Narrowed and documented cleanup |
| E171 | `pages/authorities_status/page.py` | `_mark_screen2_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E172 | `pages/authorities_status/page.py` | `_plot_target` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E173 | `pages/authorities_status/page.py` | `_plot_target` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E174 | `pages/authorities_status/page.py` | `_native_score_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E175 | `pages/authorities_status/page.py` | `_native_score_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E176 | `pages/authorities_status/page.py` | `_native_score_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E177 | `pages/authorities_status/page.py` | `_read_plain_grid.read_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E178 | `pages/authorities_status/page.py` | `_read_plain_grid.read_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E179 | `pages/authorities_status/page.py` | `_read_plain_grid.read_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E180 | `pages/authorities_status/page.py` | `_read_plain_grid.read_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E181 | `pages/authorities_status/page.py` | `_read_plain_grid.read_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E182 | `pages/authorities_status/page.py` | `_export_search_roots` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E183 | `pages/authorities_status/page.py` | `_compact_back_box` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E184 | `pages/authorities_status/page.py` | `_compact_back_box` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E185 | `pages/authorities_status/page.py` | `_click_back_via_pointer` | cleanup | Narrowed and documented cleanup |
| E186 | `pages/authorities_status/page.py` | `_click_back_to_report` | cleanup | Narrowed and documented cleanup |
| E187 | `pages/authorities_status/page.py` | `_click_back_to_report` | cleanup | Narrowed and documented cleanup |
| E188 | `pages/authorities_status/page.py` | `_click_back_to_report` | cleanup | Narrowed and documented cleanup |
| E189 | `pages/authorities_status/page.py` | `_click_back_to_report` | cleanup | Narrowed and documented cleanup |
| E190 | `pages/authorities_status/page.py` | `_click_back_to_report` | cleanup | Narrowed and documented cleanup |
| E191 | `pages/authorities_status/page.py` | `_back_button_gone` | cleanup | Narrowed and documented cleanup |
| E192 | `pages/authorities_status/page.py` | `_back_button_gone` | cleanup | Narrowed and documented cleanup |
| E193 | `pages/authorities_status/page.py` | `_leave_show_as_table` | cleanup | Narrowed and documented cleanup |
| E194 | `pages/authorities_status/page.py` | `_menu_blocks_back` | cleanup | Narrowed and documented cleanup |
| E195 | `pages/authorities_status/page.py` | `_dismiss_context_menu` | cleanup | Narrowed and documented cleanup |
| E196 | `pages/authorities_status/page.py` | `_back_to_report` | cleanup | Narrowed and documented cleanup |
| E197 | `pages/authorities_status/page.py` | `_click_show_table_in_any_frame` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E198 | `pages/authorities_status/page.py` | `_click_show_table_in_any_frame` | feeds an assertion | Raise contextual failure |
| E199 | `pages/authorities_status/page.py` | `_open_menu_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E200 | `pages/authorities_status/page.py` | `_open_menu_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E201 | `pages/authorities_status/page.py` | `_open_show_as_table` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E202 | `pages/authorities_status/page.py` | `_open_show_as_table` | cleanup | Narrowed and documented cleanup |
| E203 | `pages/authorities_status/page.py` | `_open_show_as_table` | feeds an assertion | Raise contextual failure |
| E204 | `pages/authorities_status/page.py` | `_open_show_as_table` | feeds an assertion | Raise contextual failure |
| E205 | `pages/authorities_status/page.py` | `_open_show_as_table` | feeds an assertion | Raise contextual failure |
| E206 | `pages/authorities_status/page.py` | `_open_show_as_table` | feeds an assertion | Raise contextual failure |
| E207 | `pages/authorities_status/page.py` | `extract_visual_as_table` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E208 | `pages/authorities_status/page.py` | `extract_visual_as_table` | feeds an assertion | Raise contextual failure |
| E209 | `pages/authorities_status/page.py` | `extract_visual_as_table` | cleanup | Narrowed and documented cleanup |
| E210 | `pages/authorities_status/page.py` | `extract_visual_as_table` | cleanup | Narrowed and documented cleanup |
| E211 | `pages/authorities_status/page.py` | `_visible_export_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E212 | `pages/authorities_status/page.py` | `_visible_export_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E213 | `pages/authorities_status/page.py` | `_selected_option_date` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E214 | `pages/authorities_status/page.py` | `_report_content_frame` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E215 | `pages/authorities_status/page.py` | `_chart_score_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E216 | `pages/authorities_status/page.py` | `_scores_for_axis_dates` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E217 | `pages/authorities_status/page.py` | `_scores_for_axis_dates` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E218 | `pages/authorities_status/page.py` | `_scores_for_axis_dates` | feeds an assertion | Raise contextual failure |
| E219 | `pages/authorities_status/page.py` | `_scores_for_axis_dates` | feeds an assertion | Raise contextual failure |
| E220 | `pages/authorities_status/page.py` | `_scores_for_axis_dates` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E221 | `pages/authorities_status/page.py` | `_scores_for_axis_dates` | cleanup | Narrowed and documented cleanup |
| E222 | `pages/authorities_status/page.py` | `_walk_chart_scores` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E223 | `pages/authorities_status/page.py` | `_walk_chart_scores` | feeds an assertion | Raise contextual failure |
| E224 | `pages/authorities_status/page.py` | `_walk_chart_scores` | feeds an assertion | Raise contextual failure |
| E225 | `pages/authorities_status/page.py` | `_walk_chart_scores` | feeds an assertion | Raise contextual failure |
| E226 | `pages/authorities_status/page.py` | `_final_grade_grid_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E227 | `pages/authorities_status/page.py` | `_final_grade_plot_rows` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E228 | `pages/authorities_status/page.py` | `_read_final_grade_trend` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E229 | `pages/authorities_status/page.py` | `_largest_chart_plot` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E230 | `pages/authorities_status/page.py` | `_largest_chart_plot` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E231 | `pages/authorities_status/page.py` | `_final_grade_from_chart_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E232 | `pages/authorities_status/page.py` | `_final_grade_from_chart_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E233 | `pages/authorities_status/page.py` | `_read_plot_table` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E234 | `pages/authorities_status/page.py` | `_read_plot_table` | feeds an assertion | Raise contextual failure |
| E235 | `pages/authorities_status/page.py` | `_read_table_data` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E236 | `pages/authorities_status/page.py` | `_screen3_authority_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E237 | `pages/authorities_status/page.py` | `_screen3_authority_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E238 | `pages/authorities_status/page.py` | `_mark_screen3_summary_hosts` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E239 | `pages/authorities_status/page.py` | `_clear_screen3_summary_hosts` | cleanup | Narrowed and documented cleanup |
| E240 | `pages/authorities_status/page.py` | `_cell_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E241 | `pages/authorities_status/page.py` | `_read_screen3_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E242 | `pages/authorities_status/page.py` | `_read_screen3_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E243 | `pages/authorities_status/page.py` | `_read_screen3_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E244 | `pages/authorities_status/page.py` | `_read_screen3_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E245 | `pages/authorities_status/page.py` | `_read_screen3_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E246 | `pages/authorities_status/page.py` | `_read_screen3_table` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E247 | `pages/authorities_status/page.py` | `_screen3_map_plot` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E248 | `pages/authorities_status/page.py` | `_screen3_map_plot` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E249 | `pages/authorities_status/page.py` | `_click_show_table_menuitem` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E250 | `pages/authorities_status/page.py` | `_click_show_table_menuitem` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E251 | `pages/authorities_status/page.py` | `_click_show_table_menuitem` | feeds an assertion | Raise contextual failure |
| E252 | `pages/authorities_status/page.py` | `_click_show_table_menuitem` | cleanup | Narrowed and documented cleanup |
| E253 | `pages/authorities_status/page.py` | `_report_export_roots` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E254 | `pages/authorities_status/page.py` | `_non_authority_export_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E255 | `pages/authorities_status/page.py` | `_non_authority_export_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E256 | `pages/authorities_status/page.py` | `_non_authority_export_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E257 | `pages/authorities_status/page.py` | `_compact_back_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E258 | `pages/authorities_status/page.py` | `_read_open_export_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E259 | `pages/authorities_status/page.py` | `_read_open_export_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E260 | `pages/authorities_status/page.py` | `_probe_show_table` | cleanup | Narrowed and documented cleanup |
| E261 | `pages/authorities_status/page.py` | `_probe_show_table` | cleanup | Narrowed and documented cleanup |
| E262 | `pages/authorities_status/page.py` | `_read_show_as_table_summary` | feeds an assertion | Raise contextual failure |
| E263 | `pages/authorities_status/page.py` | `_active_page_caption` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E264 | `pages/authorities_status/page.py` | `_click_targets_button` | cleanup | Narrowed and documented cleanup |
| E265 | `pages/authorities_status/page.py` | `_click_targets_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E266 | `pages/authorities_status/page.py` | `_click_targets_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E267 | `pages/authorities_status/page.py` | `_click_targets_button` | feeds an assertion | Raise contextual failure |
| E268 | `pages/authorities_status/page.py` | `_task_slicer_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E269 | `pages/authorities_status/page.py` | `_caption_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E270 | `pages/authorities_status/page.py` | `_caption_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E271 | `pages/authorities_status/page.py` | `wait_for_block_idle` | optional UI | Documented optional UI; fail if present and unreadable |
| E272 | `pages/authorities_status/page.py` | `_select_block_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E273 | `pages/authorities_status/page.py` | `_select_block_label` | feeds an assertion | Raise contextual failure |
| E274 | `pages/authorities_status/page.py` | `_select_block_label` | cleanup | Narrowed and documented cleanup |
| E275 | `pages/authorities_status/page.py` | `_filter_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E276 | `pages/authorities_status/page.py` | `_select_titled_checkbox` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E277 | `pages/authorities_status/page.py` | `_select_titled_checkbox` | feeds an assertion | Raise contextual failure |
| E278 | `pages/authorities_status/page.py` | `_select_titled_checkbox` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E279 | `pages/authorities_status/page.py` | `_select_titled_checkbox` | cleanup | Narrowed and documented cleanup |
| E280 | `pages/authorities_status/page.py` | `_click_filter_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E281 | `pages/authorities_status/page.py` | `_click_filter_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E282 | `pages/authorities_status/page.py` | `_header_dates` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E283 | `pages/authorities_status/page.py` | `_clear_block_filter` | feeds an assertion | Raise contextual failure |
| E284 | `pages/authorities_status/page.py` | `_checked_slicer_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E285 | `pages/authorities_status/page.py` | `_sandbox_chip` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E286 | `pages/authorities_status/page.py` | `_value_for_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E287 | `pages/authorities_status/page.py` | `_value_for_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E288 | `pages/authorities_status/page.py` | `_value_for_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E289 | `pages/authorities_status/page.py` | `_value_for_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E290 | `pages/authorities_status/page.py` | `_value_for_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E291 | `pages/authorities_status/page.py` | `_value_for_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E292 | `pages/authorities_status/page.py` | `_value_for_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E293 | `pages/authorities_status/page.py` | `_value_for_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E294 | `pages/authorities_status/page.py` | `_value_for_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E295 | `pages/authorities_status/page.py` | `_read_block_filter` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E296 | `pages/authorities_status/page.py` | `_read_block_filter` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E297 | `pages/authorities_status/page.py` | `_click_named` | feeds an assertion | Raise contextual failure |
| E298 | `pages/authorities_status/page.py` | `_click_named` | feeds an assertion | Raise contextual failure |
| E299 | `pages/authorities_status/page.py` | `_visible_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E300 | `pages/authorities_status/page.py` | `_first_visible_node` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E301 | `pages/authorities_status/page.py` | `_first_visible_node` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E302 | `pages/authorities_status/page.py` | `_visual_blob` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E303 | `pages/authorities_status/page.py` | `_visual_blob` | cleanup | Narrowed and documented cleanup |
| E304 | `pages/authorities_status/page.py` | `_visual_blob` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E305 | `pages/authorities_status/page.py` | `_visual_blob` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E306 | `pages/authorities_status/page.py` | `_donut_measure_blob` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E307 | `pages/authorities_status/page.py` | `_donut_measure_blob` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E308 | `pages/authorities_status/page.py` | `_donut_measure_blob` | cleanup | Narrowed and documented cleanup |
| E309 | `pages/authorities_status/page.py` | `_caption_column_measure` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E310 | `pages/authorities_status/page.py` | `_read_typed_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E311 | `pages/authorities_status/page.py` | `_read_typed_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E312 | `pages/authorities_status/page.py` | `_read_typed_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E313 | `pages/authorities_status/page.py` | `_read_typed_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E314 | `pages/authorities_status/page.py` | `_numbers_after_title` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E315 | `pages/authorities_status/page.py` | `_read_name_list` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E316 | `pages/authorities_status/page.py` | `_read_name_list` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E317 | `pages/authorities_status/page.py` | `_read_name_list` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E318 | `pages/authorities_status/page.py` | `_read_summary` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E319 | `pages/authorities_status/page.py` | `_summary_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E320 | `pages/authorities_status/page.py` | `_holiday_authority_count` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E321 | `pages/authorities_status/page.py` | `_survey_filled_count` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E322 | `pages/authorities_status/page.py` | `_survey_filled_count` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E323 | `pages/authorities_status/page.py` | `_survey_filled_count` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E324 | `pages/authorities_status/page.py` | `_survey_filled_count` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E325 | `pages/authorities_status/page.py` | `_survey_filled_count` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E326 | `pages/authorities_status/page.py` | `_survey_filled_count` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E327 | `pages/authorities_status/page.py` | `_survey_out_of_count` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E328 | `pages/authorities_status/page.py` | `_survey_out_of_count` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E329 | `pages/authorities_status/page.py` | `_bracket_near_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E330 | `pages/authorities_status/page.py` | `_named_control` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E331 | `pages/authorities_status/page.py` | `_named_control` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E332 | `pages/authorities_status/page.py` | `_visible_header_folds` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E333 | `pages/authorities_status/page.py` | `_visible_header_folds` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E334 | `pages/authorities_status/page.py` | `_visible_data_grids` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E335 | `pages/authorities_status/page.py` | `_visible_data_grids` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E336 | `pages/authorities_status/page.py` | `_tab_box_and_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E337 | `pages/authorities_status/page.py` | `_tab_box_and_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E338 | `pages/authorities_status/page.py` | `_tab_box_and_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E339 | `pages/authorities_status/page.py` | `_await_tab_measure_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E340 | `pages/authorities_status/page.py` | `_await_tab_measure_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E341 | `pages/authorities_status/page.py` | `_visuals_under_tab` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E342 | `pages/authorities_status/page.py` | `_visuals_under_tab` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E343 | `pages/authorities_status/page.py` | `_read_target_for_headers` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E344 | `pages/authorities_status/page.py` | `_active_tab_root` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E345 | `pages/authorities_status/page.py` | `_covering_grid_below_tab` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E346 | `pages/authorities_status/page.py` | `_mark_tab_visuals` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E347 | `pages/authorities_status/page.py` | `_mark_tab_visuals` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E348 | `pages/authorities_status/page.py` | `_await_active_tab_root` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E349 | `pages/authorities_status/page.py` | `_grid_containing_header` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E350 | `pages/authorities_status/page.py` | `_grid_containing_header` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E351 | `pages/authorities_status/page.py` | `_grid_containing_header` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E352 | `pages/authorities_status/page.py` | `_header_candidate_texts` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E353 | `pages/authorities_status/page.py` | `_mark_header_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E354 | `pages/authorities_status/page.py` | `_mark_header_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E355 | `pages/authorities_status/page.py` | `_mark_header_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E356 | `pages/authorities_status/page.py` | `_mark_header_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E357 | `pages/authorities_status/page.py` | `_mark_header_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E358 | `pages/authorities_status/page.py` | `_visual_for_headers` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E359 | `pages/authorities_status/page.py` | `_visual_for_headers` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E360 | `pages/authorities_status/page.py` | `_read_header_viewport` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E361 | `pages/authorities_status/page.py` | `_read_header_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E362 | `pages/authorities_status/page.py` | `_grid_for_headers` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E363 | `pages/authorities_status/page.py` | `_grid_for_headers` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E364 | `pages/authorities_status/page.py` | `_grid_for_headers` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E365 | `pages/authorities_status/page.py` | `_grid_for_headers` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E366 | `pages/authorities_status/page.py` | `_menu_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E367 | `pages/authorities_status/page.py` | `_menu_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E368 | `pages/authorities_status/page.py` | `_read_pivot_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E369 | `pages/authorities_status/page.py` | `_read_pivot_rows.read_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E370 | `pages/authorities_status/page.py` | `_read_pivot_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E371 | `pages/authorities_status/page.py` | `_read_table_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E372 | `pages/authorities_status/page.py` | `_pivot_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E373 | `pages/authorities_status/page.py` | `_pivot_matrix` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E374 | `pages/authorities_status/page.py` | `_visible_export_grids` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E375 | `pages/authorities_status/page.py` | `_visible_export_grids` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E376 | `pages/authorities_status/page.py` | `_absorb_export_bucket` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E377 | `pages/authorities_status/page.py` | `_indicator_bool` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E378 | `pages/authorities_status/page.py` | `_mark_role_card` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E379 | `pages/authorities_status/page.py` | `_clear_role_card` | cleanup | Narrowed and documented cleanup |
| E380 | `pages/authorities_status/page.py` | `_municipality_node` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E381 | `pages/authorities_status/page.py` | `_read_labeled_bars` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E382 | `pages/authorities_status/page.py` | `_describe_tab_visuals` | cleanup | Narrowed and documented cleanup |
| E383 | `pages/authorities_status/page.py` | `_describe_tab_visuals` | cleanup | Narrowed and documented cleanup |
| E384 | `pages/authorities_status/page.py` | `_describe_tab_visuals` | cleanup | Narrowed and documented cleanup |
| E385 | `pages/authorities_status/page.py` | `_describe_tab_visuals` | cleanup | Narrowed and documented cleanup |
| E386 | `pages/authorities_status/page.py` | `_column_header_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E387 | `pages/authorities_status/page.py` | `_column_header_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E388 | `pages/authorities_status/page.py` | `_split_grid_for_distinctive` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E389 | `pages/authorities_status/page.py` | `_split_grid_for_distinctive` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E390 | `pages/authorities_status/page.py` | `_await_split_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E391 | `pages/authorities_status/page.py` | `_frame_grid_covering_headers` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E392 | `pages/authorities_status/page.py` | `_nearest_grid_under_tab` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E393 | `pages/authorities_status/page.py` | `_visuals_opening_below_tab` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E394 | `pages/authorities_status/page.py` | `_visuals_opening_below_tab` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E395 | `pages/authorities_status/page.py` | `_column_band_below_tab` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E396 | `pages/authorities_status/page.py` | `_column_pairs_in_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E397 | `pages/authorities_status/page.py` | `_describe_gap_chart` | cleanup | Narrowed and documented cleanup |
| E398 | `pages/authorities_status/page.py` | `_describe_gap_chart` | cleanup | Narrowed and documented cleanup |
| E399 | `pages/authorities_status/page.py` | `_describe_gap_chart` | cleanup | Narrowed and documented cleanup |
| E400 | `pages/hosen_status/page.py` | `section_anchor_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E401 | `pages/hosen_status/page.py` | `_hide_visible_spinner` | optional UI | Documented optional UI; fail if present and unreadable |
| E402 | `pages/hosen_status/page.py` | `_select_smart_filter` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E403 | `pages/hosen_status/page.py` | `_select_smart_filter` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E404 | `pages/hosen_status/page.py` | `_select_smart_filter` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E405 | `pages/hosen_status/page.py` | `_select_smart_filter` | feeds an assertion | Raise contextual failure |
| E406 | `pages/hosen_status/page.py` | `_click_open_choice` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E407 | `pages/hosen_status/page.py` | `_click_open_choice` | feeds an assertion | Raise contextual failure |
| E408 | `pages/hosen_status/page.py` | `_filter_value_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E409 | `pages/hosen_status/page.py` | `_smart_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E410 | `pages/hosen_status/page.py` | `_smart_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E411 | `pages/hosen_status/page.py` | `_smart_filter_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E412 | `pages/hosen_status/page.py` | `_report_frames` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E413 | `pages/hosen_status/page.py` | `_unnamed_comboboxes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E414 | `pages/hosen_status/page.py` | `_unnamed_comboboxes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E415 | `pages/hosen_status/page.py` | `_select_unnamed_combobox` | feeds an assertion | Raise contextual failure |
| E416 | `pages/hosen_status/page.py` | `_frames_under` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E417 | `pages/hosen_status/page.py` | `_visible_listbox` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E418 | `pages/hosen_status/page.py` | `_visible_listbox` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E419 | `pages/hosen_status/page.py` | `_frame_has_slicer_date_combobox` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E420 | `pages/hosen_status/page.py` | `_visible_named_option` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E421 | `pages/hosen_status/page.py` | `_visible_named_option` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E422 | `pages/hosen_status/page.py` | `_read_screen_1_date` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E423 | `pages/hosen_status/page.py` | `_read_screen_1_date` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E424 | `pages/hosen_status/page.py` | `_mark_titled_dropdown` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E425 | `pages/hosen_status/page.py` | `_mark_card` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E426 | `pages/hosen_status/page.py` | `_clear_card_mark` | cleanup | Narrowed and documented cleanup |
| E427 | `pages/hosen_status/page.py` | `_read_card` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E428 | `pages/hosen_status/page.py` | `_read_card` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E429 | `pages/hosen_status/page.py` | `_read_card` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E430 | `pages/hosen_status/page.py` | `_read_card` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E431 | `pages/hosen_status/page.py` | `_read_card` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E432 | `pages/hosen_status/page.py` | `_visible_missing_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E433 | `pages/hosen_status/page.py` | `_visible_resilience_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E434 | `pages/hosen_status/page.py` | `_node_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E435 | `pages/hosen_status/page.py` | `_node_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E436 | `pages/hosen_status/page.py` | `_click_named_control` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E437 | `pages/hosen_status/page.py` | `_click_named_control` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E438 | `pages/hosen_status/page.py` | `_navigation_scopes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E439 | `pages/hosen_status/page.py` | `_smart_filter_shell_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E440 | `pages/hosen_status/page.py` | `_smart_filter_shell_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E441 | `pages/hosen_status/page.py` | `screen_2_section_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E442 | `pages/hosen_status/page.py` | `_read_screen_2_title` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E443 | `pages/hosen_status/page.py` | `_read_screen_2_title` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E444 | `pages/hosen_status/page.py` | `_header_fields` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E445 | `pages/hosen_status/page.py` | `_header_fields` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E446 | `pages/hosen_status/page.py` | `_breakdown_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E447 | `pages/hosen_status/page.py` | `_breakdown_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E448 | `pages/hosen_status/page.py` | `_breakdown_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E449 | `pages/hosen_status/page.py` | `_visible_breakdown_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E450 | `pages/hosen_status/page.py` | `_visible_breakdown_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E451 | `pages/hosen_status/page.py` | `_mark_visual_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E452 | `pages/hosen_status/page.py` | `_mark_visual_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E453 | `pages/hosen_status/page.py` | `_clear_mark` | cleanup | Narrowed and documented cleanup |
| E454 | `pages/hosen_status/page.py` | `_read_totals_sibling` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E455 | `pages/hosen_status/page.py` | `_read_totals_sibling` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E456 | `pages/hosen_status/page.py` | `_read_totals_sibling` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E457 | `pages/hosen_status/page.py` | `_trends_container` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E458 | `pages/hosen_status/page.py` | `_trends_container` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E459 | `pages/hosen_status/page.py` | `_date_textbox` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E460 | `pages/hosen_status/page.py` | `_date_textbox` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E461 | `pages/hosen_status/page.py` | `_read_textbox_date` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E462 | `pages/hosen_status/page.py` | `_fill_date_textbox` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E463 | `pages/hosen_status/page.py` | `_filter_shell_texts` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E464 | `pages/hosen_status/page.py` | `_filter_shell_texts` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E465 | `pages/hosen_status/page.py` | `_chip_for_role_names` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E466 | `pages/hosen_status/page.py` | `_chip_for_role_names` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E467 | `pages/hosen_status/page.py` | `_chip_for_role_names` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E468 | `pages/hosen_status/page.py` | `_pressed_level` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E469 | `pages/hosen_status/page.py` | `_press_level_button` | feeds an assertion | Raise contextual failure |
| E470 | `pages/hosen_status/page.py` | `_read_split_title` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E471 | `pages/hosen_status/page.py` | `_read_split_title` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E472 | `pages/hosen_status/page.py` | `screen_3_section_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E473 | `pages/hosen_status/page.py` | `screen_4_section_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E474 | `pages/hosen_status/page.py` | `_host_has_plot` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E475 | `pages/hosen_status/page.py` | `_host_has_plot` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E476 | `pages/hosen_status/page.py` | `_host_has_plot` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E477 | `pages/hosen_status/page.py` | `_ranked_chart_nodes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E478 | `pages/hosen_status/page.py` | `_ranked_chart_nodes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E479 | `pages/hosen_status/page.py` | `_ranked_chart_nodes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E480 | `pages/hosen_status/page.py` | `_ranked_chart_nodes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E481 | `pages/hosen_status/page.py` | `_title_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E482 | `pages/hosen_status/page.py` | `_title_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E483 | `pages/hosen_status/page.py` | `_chart_host` | cleanup | Narrowed and documented cleanup |
| E484 | `pages/hosen_status/page.py` | `_chart_title_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E485 | `pages/hosen_status/page.py` | `_sandbox_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E486 | `pages/hosen_status/page.py` | `_sandbox_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E487 | `pages/hosen_status/page.py` | `_legend_near` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E488 | `pages/hosen_status/page.py` | `_legend_from_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E489 | `pages/hosen_status/page.py` | `_legend_from_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E490 | `pages/hosen_status/page.py` | `_read_chart` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E491 | `pages/hosen_status/page.py` | `_export_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E492 | `pages/hosen_status/page.py` | `_export_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E493 | `pages/hosen_status/page.py` | `_export_grid` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E494 | `pages/hosen_status/page.py` | `_plot_click_target` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E495 | `pages/hosen_status/page.py` | `_plot_click_target` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E496 | `pages/hosen_status/page.py` | `_plot_click_target` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E497 | `pages/hosen_status/page.py` | `_plot_click_target` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E498 | `pages/hosen_status/page.py` | `_plot_click_target` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E499 | `pages/hosen_status/page.py` | `_clear_plot_mark` | cleanup | Narrowed and documented cleanup |
| E500 | `pages/hosen_status/page.py` | `_export_header_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E501 | `pages/hosen_status/page.py` | `_export_header_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E502 | `pages/hosen_status/page.py` | `_visible_export_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E503 | `pages/hosen_status/page.py` | `_visible_export_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E504 | `pages/hosen_status/page.py` | `_visible_export_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E505 | `pages/fleet_dashboard/main_dashboard_page.py` | `reset_dashboard_filters` | cleanup | Narrowed and documented cleanup |
| E506 | `pages/fleet_dashboard/main_dashboard_page.py` | `click_table_row` | feeds an assertion | Raise contextual failure |
| E507 | `pages/fleet_dashboard/main_dashboard_page.py` | `_node_contains_any_title` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E508 | `pages/fleet_dashboard/main_dashboard_page.py` | `_count_interactive_bars` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E509 | `pages/fleet_dashboard/main_dashboard_page.py` | `_count_interactive_bars` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E510 | `pages/fleet_dashboard/main_dashboard_page.py` | `chart_section` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E511 | `pages/fleet_dashboard/main_dashboard_page.py` | `chart_section` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E512 | `pages/fleet_dashboard/main_dashboard_page.py` | `chart_section` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E513 | `pages/fleet_dashboard/main_dashboard_page.py` | `tooltip` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E514 | `pages/fleet_dashboard/main_dashboard_page.py` | `tooltip` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E515 | `pages/fleet_dashboard/main_dashboard_page.py` | `_is_chart_tooltip` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E516 | `pages/fleet_dashboard/main_dashboard_page.py` | `_tooltip_is_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E517 | `pages/fleet_dashboard/main_dashboard_page.py` | `_tooltip_is_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E518 | `pages/fleet_dashboard/main_dashboard_page.py` | `_read_visible_tooltip_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E519 | `pages/fleet_dashboard/main_dashboard_page.py` | `_iter_chart_shapes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E520 | `pages/fleet_dashboard/main_dashboard_page.py` | `_iter_chart_shapes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E521 | `pages/fleet_dashboard/main_dashboard_page.py` | `_shapes_for_segment_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E522 | `pages/fleet_dashboard/main_dashboard_page.py` | `_shapes_for_segment_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E523 | `pages/fleet_dashboard/main_dashboard_page.py` | `_shapes_for_segment_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E524 | `pages/fleet_dashboard/main_dashboard_page.py` | `_shapes_for_segment_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E525 | `pages/fleet_dashboard/main_dashboard_page.py` | `_shapes_for_segment_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E526 | `pages/fleet_dashboard/main_dashboard_page.py` | `_hover_chart_shapes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E527 | `pages/fleet_dashboard/main_dashboard_page.py` | `_segment_label_target` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E528 | `pages/fleet_dashboard/main_dashboard_page.py` | `_pin_segment_tooltip` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E529 | `pages/fleet_dashboard/main_dashboard_page.py` | `_pin_segment_tooltip` | feeds an assertion | Raise contextual failure |
| E530 | `pages/fleet_dashboard/main_dashboard_page.py` | `_pin_segment_tooltip` | cleanup | Narrowed and documented cleanup |
| E531 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart_segment._hover_until_match` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E532 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart_segment._hover_until_match` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E533 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart_segment._hover_until_match` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E534 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart_segment._hover_until_match` | feeds an assertion | Raise contextual failure |
| E535 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart_segment` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E536 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart_segment` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E537 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart_segment` | feeds an assertion | Raise contextual failure |
| E538 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart_segment` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E539 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart` | feeds an assertion | Raise contextual failure |
| E540 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E541 | `pages/fleet_dashboard/main_dashboard_page.py` | `hover_chart` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E542 | `pages/fleet_dashboard/main_dashboard_page.py` | `dismiss_tooltip` | cleanup | Narrowed and documented cleanup |
| E543 | `pages/fleet_dashboard/main_dashboard_page.py` | `dismiss_tooltip` | cleanup | Narrowed and documented cleanup |
| E544 | `pages/fleet_dashboard/main_dashboard_page.py` | `dismiss_tooltip` | cleanup | Narrowed and documented cleanup |
| E545 | `pages/fleet_dashboard/main_dashboard_page.py` | `dismiss_tooltip` | cleanup | Narrowed and documented cleanup |
| E546 | `pages/fleet_dashboard/main_dashboard_page.py` | `dismiss_tooltip` | cleanup | Narrowed and documented cleanup |
| E547 | `pages/fleet_dashboard/main_dashboard_page.py` | `_chart_visual_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E548 | `pages/fleet_dashboard/main_dashboard_page.py` | `_chart_visual_host` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E549 | `pages/fleet_dashboard/main_dashboard_page.py` | `_reveal_chart_header` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E550 | `pages/fleet_dashboard/main_dashboard_page.py` | `_reveal_chart_header` | feeds an assertion | Raise contextual failure |
| E551 | `pages/fleet_dashboard/main_dashboard_page.py` | `_reveal_chart_header` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E552 | `pages/fleet_dashboard/main_dashboard_page.py` | `_reveal_chart_header` | feeds an assertion | Raise contextual failure |
| E553 | `pages/fleet_dashboard/main_dashboard_page.py` | `_control_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E554 | `pages/fleet_dashboard/main_dashboard_page.py` | `_header_action_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E555 | `pages/fleet_dashboard/main_dashboard_page.py` | `_header_action_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E556 | `pages/fleet_dashboard/main_dashboard_page.py` | `_header_action_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E557 | `pages/fleet_dashboard/main_dashboard_page.py` | `_header_action_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E558 | `pages/fleet_dashboard/main_dashboard_page.py` | `_header_action_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E559 | `pages/fleet_dashboard/main_dashboard_page.py` | `_header_action_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E560 | `pages/fleet_dashboard/main_dashboard_page.py` | `_find_expand_hierarchy_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E561 | `pages/fleet_dashboard/main_dashboard_page.py` | `_find_expand_hierarchy_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E562 | `pages/fleet_dashboard/main_dashboard_page.py` | `_find_expand_hierarchy_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E563 | `pages/fleet_dashboard/main_dashboard_page.py` | `_find_expand_hierarchy_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E564 | `pages/fleet_dashboard/main_dashboard_page.py` | `_find_expand_hierarchy_button` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E565 | `pages/fleet_dashboard/main_dashboard_page.py` | `_is_header_button_enabled` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E566 | `pages/fleet_dashboard/main_dashboard_page.py` | `_is_header_button_enabled` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E567 | `pages/fleet_dashboard/main_dashboard_page.py` | `_is_header_button_enabled` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E568 | `pages/fleet_dashboard/main_dashboard_page.py` | `_is_header_button_enabled` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E569 | `pages/fleet_dashboard/main_dashboard_page.py` | `_find_visible_drilldown_action` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E570 | `pages/fleet_dashboard/main_dashboard_page.py` | `_find_visible_drilldown_action` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E571 | `pages/fleet_dashboard/main_dashboard_page.py` | `_find_visible_drilldown_action` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E572 | `pages/fleet_dashboard/main_dashboard_page.py` | `_click_tooltip_drilldown_action` | feeds an assertion | Raise contextual failure |
| E573 | `pages/fleet_dashboard/main_dashboard_page.py` | `probe_expand_hierarchy` | feeds an assertion | Raise contextual failure |
| E574 | `pages/fleet_dashboard/main_dashboard_page.py` | `probe_expand_hierarchy` | feeds an assertion | Raise contextual failure |
| E575 | `pages/fleet_dashboard/main_dashboard_page.py` | `probe_expand_hierarchy` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E576 | `pages/fleet_dashboard/main_dashboard_page.py` | `_try_click_header_expand` | feeds an assertion | Raise contextual failure |
| E577 | `pages/fleet_dashboard/main_dashboard_page.py` | `assert_expand_hierarchy_visible` | feeds an assertion | Raise contextual failure |
| E578 | `pages/fleet_dashboard/main_dashboard_page.py` | `assert_expand_hierarchy_visible` | cleanup | Narrowed and documented cleanup |
| E579 | `pages/fleet_dashboard/main_dashboard_page.py` | `expand_chart_hierarchy` | feeds an assertion | Raise contextual failure |
| E580 | `pages/fleet_dashboard/main_dashboard_page.py` | `expand_chart_hierarchy` | feeds an assertion | Raise contextual failure |
| E581 | `pages/fleet_dashboard/main_dashboard_page.py` | `_find_visible_collapse_action` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E582 | `pages/fleet_dashboard/main_dashboard_page.py` | `_find_visible_collapse_action` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E583 | `pages/fleet_dashboard/main_dashboard_page.py` | `drill_up_chart` | feeds an assertion | Raise contextual failure |
| E584 | `pages/fleet_dashboard/main_dashboard_page.py` | `drill_up_chart` | feeds an assertion | Raise contextual failure |
| E585 | `pages/fleet_dashboard/main_dashboard_page.py` | `reset_chart_hierarchy` | cleanup | Narrowed and documented cleanup |
| E586 | `pages/fleet_dashboard/main_dashboard_page.py` | `reset_chart_hierarchy` | cleanup | Narrowed and documented cleanup |
| E587 | `pages/fleet_dashboard/main_dashboard_page.py` | `get_chart_segment_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E588 | `pages/fleet_dashboard/main_dashboard_page.py` | `get_chart_segment_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E589 | `pages/fleet_dashboard/main_dashboard_page.py` | `get_chart_segment_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E590 | `pages/fleet_dashboard/main_dashboard_page.py` | `get_chart_segment_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E591 | `pages/fleet_dashboard/main_dashboard_page.py` | `get_chart_segment_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E592 | `pages/fleet_dashboard/main_dashboard_page.py` | `expand_via_tooltip_drilldown` | feeds an assertion | Raise contextual failure |
| E593 | `pages/fleet_dashboard/main_dashboard_page.py` | `expand_via_tooltip_drilldown` | feeds an assertion | Raise contextual failure |
| E594 | `pages/credit_consumption/credit_consumption_page.py` | `_close_info_popup` | cleanup | Narrowed and documented cleanup |
| E595 | `pages/credit_consumption/credit_consumption_page.py` | `_info_popup_marker` | optional UI | Documented optional UI; fail if present and unreadable |
| E596 | `pages/credit_consumption/credit_consumption_page.py` | `_info_popup_marker` | optional UI | Documented optional UI; fail if present and unreadable |
| E597 | `pages/credit_consumption/credit_consumption_page.py` | `_iter_visual_boxes` | cleanup | Narrowed and documented cleanup |
| E598 | `pages/credit_consumption/credit_consumption_page.py` | `_iter_visual_boxes` | cleanup | Narrowed and documented cleanup |
| E599 | `pages/credit_consumption/credit_consumption_page.py` | `_click_overlay_close_visual` | cleanup | Narrowed and documented cleanup |
| E600 | `pages/credit_consumption/credit_consumption_page.py` | `_click_overlay_close_visual` | cleanup | Narrowed and documented cleanup |
| E601 | `pages/credit_consumption/credit_consumption_page.py` | `_overlay_box_from_marker` | cleanup | Narrowed and documented cleanup |
| E602 | `pages/credit_consumption/credit_consumption_page.py` | `_click_info_overlay_close_shape` | cleanup | Narrowed and documented cleanup |
| E603 | `pages/credit_consumption/credit_consumption_page.py` | `_click_topmost_at` | cleanup | Narrowed and documented cleanup |
| E604 | `pages/credit_consumption/credit_consumption_page.py` | `_click_topmost_at` | cleanup | Narrowed and documented cleanup |
| E605 | `pages/marsal/page.py` | `wait_for_dashboard_idle` | optional UI | Documented optional UI; fail if present and unreadable |
| E606 | `pages/marsal/page.py` | `_lookup_filter_dropdown_once` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E607 | `pages/marsal/page.py` | `_lookup_filter_dropdown_once` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E608 | `pages/marsal/page.py` | `_lookup_filter_dropdown_once` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E609 | `pages/marsal/page.py` | `_select_filter_value` | feeds an assertion | Raise contextual failure |
| E610 | `pages/marsal/page.py` | `_combobox_name_for_caption` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E611 | `pages/marsal/page.py` | `_combobox_name_for_caption` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E612 | `pages/marsal/page.py` | `_role_frame` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E613 | `pages/marsal/page.py` | `_role_frame` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E614 | `pages/marsal/page.py` | `_caption_boxes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E615 | `pages/marsal/page.py` | `_caption_boxes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E616 | `pages/marsal/page.py` | `_row_combobox` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E617 | `pages/marsal/page.py` | `_matching_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E618 | `pages/marsal/page.py` | `_matching_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E619 | `pages/marsal/page.py` | `_title_node` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E620 | `pages/marsal/page.py` | `_title_node` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E621 | `pages/marsal/page.py` | `_title_node` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E622 | `pages/marsal/page.py` | `_items_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E623 | `pages/marsal/page.py` | `_items_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E624 | `pages/marsal/page.py` | `_needle_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E625 | `pages/marsal/page.py` | `_needle_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E626 | `pages/marsal/page.py` | `_paired_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E627 | `pages/marsal/page.py` | `_paired_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E628 | `pages/marsal/page.py` | `_percent_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E629 | `pages/marsal/page.py` | `_percent_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E630 | `pages/marsal/page.py` | `_percent_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E631 | `pages/marsal/page.py` | `_visual_container` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E632 | `pages/marsal/page.py` | `_visual_container` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E633 | `pages/marsal/page.py` | `_date_fields` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E634 | `pages/marsal/page.py` | `_date_fields` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E635 | `pages/marsal/page.py` | `_title_box` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E636 | `pages/marsal/page.py` | `_title_box` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E637 | `pages/marsal/page.py` | `_displayed` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E638 | `pages/marsal/page.py` | `apply_dashboard_filters` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E639 | `pages/marsal/page.py` | `apply_dashboard_filters` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E640 | `pages/marsal/page.py` | `_control_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E641 | `pages/marsal/page.py` | `_control_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E642 | `pages/marsal/page.py` | `_report_surface_frames` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E643 | `pages/marsal/page.py` | `_image_inside_chart` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E644 | `pages/marsal/page.py` | `_combobox_boxes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E645 | `pages/marsal/page.py` | `_combobox_boxes` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E646 | `pages/marsal/page.py` | `_horizontal_gap` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E647 | `pages/marsal/page.py` | `_sidebar_logo` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E648 | `pages/marsal/page.py` | `_sidebar_logo` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E649 | `pages/marsal/page.py` | `_logo_width` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E650 | `pages/marsal/page.py` | `_require_sidebar_logo` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E651 | `pages/marsal/page.py` | `_brand_visible_slice` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E652 | `pages/marsal/page.py` | `_visible_phrase` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E653 | `pages/marsal/page.py` | `_visible_phrase` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E654 | `pages/marsal/page.py` | `_read_filter_values` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E655 | `pages/marsal/page.py` | `_row_hosts` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E656 | `pages/marsal/page.py` | `_row_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E657 | `pages/marsal/page.py` | `_row_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E658 | `pages/marsal/page.py` | `_row_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E659 | `pages/marsal/page.py` | `_row_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E660 | `pages/marsal/page.py` | `_named_kpi_variant` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E661 | `pages/marsal/page.py` | `_card_value_under_title` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E662 | `pages/marsal/page.py` | `_metric_card_number` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E663 | `pages/marsal/page.py` | `_metric_card_number` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E664 | `pages/marsal/page.py` | `_metric_card_number` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E665 | `pages/marsal/page.py` | `_kpi_value` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E666 | `pages/marsal/page.py` | `_kpi_value` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E667 | `pages/marsal/page.py` | `_info_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E668 | `pages/marsal/page.py` | `_info_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E669 | `pages/marsal/page.py` | `_nonempty_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E670 | `pages/marsal/page.py` | `_nonempty_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E671 | `pages/marsal/page.py` | `_nonempty_visual` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E672 | `pages/marsal/page.py` | `_chart_rows` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E673 | `pages/marsal/page.py` | `_read_data_visual` | feeds an assertion | Raise contextual failure |
| E674 | `pages/marsal/page.py` | `_read_data_visual` | feeds an assertion | Raise contextual failure |
| E675 | `pages/marsal/page.py` | `_read_card` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E676 | `pages/portal/portal_page.py` | `_first_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E677 | `pages/portal/portal_page.py` | `_filter_locator` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E678 | `pages/portal/portal_page.py` | `_landing_control_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E679 | `pages/portal/portal_page.py` | `login` | feeds an assertion | Raise contextual failure |
| E680 | `pages/portal/portal_page.py` | `login` | feeds an assertion | Raise contextual failure |
| E681 | `pages/portal/portal_page.py` | `login` | feeds an assertion | Raise contextual failure |
| E682 | `pages/portal/portal_page.py` | `enter_catalog_from_landing` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E683 | `pages/portal/portal_page.py` | `_wait_section_rendered` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E684 | `pages/portal/portal_page.py` | `_wait_section_rendered` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E685 | `pages/portal/portal_page.py` | `_visible_snippets` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E686 | `pages/portal/portal_page.py` | `_menu_text_appeared` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E687 | `pages/portal/portal_page.py` | `operational_environment_options` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E688 | `pages/portal/portal_page.py` | `operational_environment_options` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E689 | `pages/portal/portal_page.py` | `operational_environment_options` | feeds an assertion | Raise contextual failure |
| E690 | `pages/portal/portal_page.py` | `_exposes_option_list` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E691 | `pages/portal/portal_page.py` | `_visible_option_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E692 | `pages/portal/portal_page.py` | `_visible_option_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E693 | `pages/portal/portal_page.py` | `_dismiss_oauth_popup` | cleanup | Narrowed and documented cleanup |
| E694 | `pages/portal/portal_page.py` | `_dismiss_oauth_popup` | cleanup | Narrowed and documented cleanup |
| E695 | `pages/portal/portal_page.py` | `_dismiss_oauth_popup` | cleanup | Narrowed and documented cleanup |
| E696 | `pages/portal/portal_page.py` | `_dismiss_oauth_popup` | cleanup | Narrowed and documented cleanup |
| E697 | `pages/portal/portal_page.py` | `_sweep_oauth_popups` | cleanup | Narrowed and documented cleanup |
| E698 | `pages/portal/portal_page.py` | `_sweep_oauth_popups` | cleanup | Narrowed and documented cleanup |
| E699 | `pages/portal/portal_page.py` | `_oauth_settled_reason` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E700 | `pages/portal/portal_page.py` | `open_dashboard` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E701 | `pages/portal/portal_page.py` | `open_dashboard` | cleanup | Narrowed and documented cleanup |
| E702 | `pages/portal/portal_page.py` | `_open_catalog_card` | feeds an assertion | Raise contextual failure |
| E703 | `pages/portal/portal_page.py` | `_select_archive_segment` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E704 | `pages/portal/portal_page.py` | `_select_archive_segment` | feeds an assertion | Raise contextual failure |
| E705 | `pages/portal/portal_page.py` | `_select_archive_segment` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E706 | `pages/portal/portal_page.py` | `_banner_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E707 | `pages/portal/portal_page.py` | `_banner_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E708 | `pages/portal/portal_page.py` | `assert_dashboard_loaded` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E709 | `pages/portal/portal_page.py` | `assert_dashboard_loaded` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E710 | `pages/portal/portal_page.py` | `assert_dashboard_loaded` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E711 | `pages/portal/portal_page.py` | `_report_content_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E712 | `pages/portal/portal_page.py` | `back_to_catalog` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E713 | `pages/public_inquiries/page.py` | `_read_via_show_as_table` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E714 | `pages/public_inquiries/page.py` | `_read_via_show_as_table` | cleanup | Narrowed and documented cleanup |
| E715 | `pages/public_inquiries/page.py` | `_chart_host_ok` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E716 | `pages/public_inquiries/page.py` | `_displayed_title_is` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E717 | `pages/rescue_capabilities/page.py` | `wait_for_dashboard_idle` | optional UI | Documented optional UI; fail if present and unreadable |
| E718 | `pages/rescue_capabilities/page.py` | `_select_filter` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E719 | `pages/rescue_capabilities/page.py` | `_select_filter` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E720 | `pages/rescue_capabilities/page.py` | `_select_filter` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E721 | `pages/rescue_capabilities/page.py` | `_select_filter` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E722 | `pages/rescue_capabilities/page.py` | `_wait_for_token_shells` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E723 | `pages/rescue_capabilities/page.py` | `_scan_token_shells` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E724 | `pages/rescue_capabilities/page.py` | `_scan_token_shells` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E725 | `pages/rescue_capabilities/page.py` | `_matches_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E726 | `pages/rescue_capabilities/page.py` | `_matches_label` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E727 | `pages/rescue_capabilities/page.py` | `_field_box` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E728 | `pages/rescue_capabilities/page.py` | `_shell_has_value` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E729 | `pages/rescue_capabilities/page.py` | `_shell_has_value` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E730 | `pages/rescue_capabilities/page.py` | `_visible_option` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E731 | `pages/rescue_capabilities/page.py` | `_visual_still_loading` | optional UI | Documented optional UI; fail if present and unreadable |
| E732 | `pages/rescue_capabilities/page.py` | `_combobox_name` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E733 | `pages/rescue_capabilities/page.py` | `_combobox_name` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E734 | `pages/rescue_capabilities/page.py` | `_combobox_name` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E735 | `pages/rescue_capabilities/page.py` | `_combobox_name` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E736 | `pages/rescue_capabilities/page.py` | `_click_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E737 | `pages/rescue_capabilities/page.py` | `_click_text` | feeds an assertion | Raise contextual failure |
| E738 | `pages/rescue_capabilities/page.py` | `_click_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E739 | `pages/rescue_capabilities/page.py` | `_click_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E740 | `pages/rescue_capabilities/page.py` | `_click_text` | feeds an assertion | Raise contextual failure |
| E741 | `pages/rescue_capabilities/page.py` | `_snap` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E742 | `pages/rescue_capabilities/page.py` | `_total_row_present` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E743 | `pages/rescue_capabilities/page.py` | `_total_row_present` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E744 | `pages/rescue_capabilities/page.py` | `_phrase` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E745 | `pages/rescue_capabilities/page.py` | `_scroll_exact` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E746 | `pages/secondary_auth.py` | `_visible` | optional UI | Documented optional UI; fail if present and unreadable |
| E747 | `pages/secondary_auth.py` | `_shown_now` | optional UI | Documented optional UI; fail if present and unreadable |
| E748 | `pages/secondary_auth.py` | `_arcgis_root_now` | optional UI | Documented optional UI; fail if present and unreadable |
| E749 | `pages/secondary_auth.py` | `_agamim_auth_tab` | optional UI | Documented optional UI; fail if present and unreadable |
| E750 | `pages/secondary_auth.py` | `arcgis_gate_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E751 | `pages/secondary_auth.py` | `arcgis_gate_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E752 | `pages/secondary_auth.py` | `bypass_secondary_auth` | feeds an assertion | Raise contextual failure |
| E753 | `pages/secondary_auth.py` | `bypass_secondary_auth` | cleanup | Narrowed and documented cleanup |
| E754 | `pages/secondary_auth.py` | `_confirm_arcgis_dialog` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E755 | `pages/secondary_auth.py` | `_confirm_arcgis_dialog` | feeds an assertion | Raise contextual failure |
| E756 | `pages/secondary_auth.py` | `_pause_for_user` | feeds an assertion | Raise contextual failure |
| E757 | `pages/secondary_auth.py` | `_wait_for_auth_tab_to_close` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E758 | `pages/status_picture/status_picture_page.py` | `select_operation` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E759 | `pages/status_picture/status_picture_page.py` | `read_alerts_by_category` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E760 | `pages/status_picture/status_picture_page.py` | `_ranking_from_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E761 | `pages/status_picture/status_picture_page.py` | `_ranking_from_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E762 | `pages/status_picture/status_picture_page.py` | `_ranking_group` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E763 | `pages/status_picture/status_picture_page.py` | `_ranking_group` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E764 | `pages/status_picture/status_picture_page.py` | `_scroll_ranking` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E765 | `pages/status_picture/status_picture_page.py` | `_scroll_ranking` | feeds an assertion | Raise contextual failure |
| E766 | `pages/status_picture/status_picture_page.py` | `_scroll_ranking` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E767 | `pages/status_picture/status_picture_page.py` | `_scroll_ranking` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E768 | `pages/status_picture/status_picture_page.py` | `_drag_ranking_thumb` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E769 | `pages/status_picture/status_picture_page.py` | `_value_on_node` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E770 | `pages/status_picture/status_picture_page.py` | `_value_on_node` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E771 | `pages/status_picture/status_picture_page.py` | `_range_total_in_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E772 | `pages/status_picture/status_picture_page.py` | `_range_total_in_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E773 | `pages/status_picture/status_picture_page.py` | `_range_total_in_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E774 | `pages/status_picture/status_picture_page.py` | `_range_total_in_scope` | feeds an assertion | Raise contextual failure |
| E775 | `pages/status_picture/status_picture_page.py` | `_range_total_in_scope` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E776 | `pages/status_picture/status_picture_page.py` | `_categories_from_chart` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E777 | `pages/status_picture/status_picture_page.py` | `_pair_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E778 | `pages/status_picture/status_picture_page.py` | `_aria_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E779 | `pages/status_picture/status_picture_page.py` | `_aria_labels` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E780 | `pages/status_picture/status_picture_page.py` | `_titled_container` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E781 | `pages/status_picture/status_picture_page.py` | `_titled_container` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E782 | `pages/status_picture/status_picture_page.py` | `_titled_container` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E783 | `pages/status_picture/status_picture_page.py` | `_date_fields_visible` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E784 | `pages/status_picture/status_picture_page.py` | `_gauge_scale` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E785 | `pages/status_picture/status_picture_page.py` | `_pair_options` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E786 | `pages/status_picture/status_picture_page.py` | `_pair_options` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E787 | `core/base_page.py` | `retry_with_backoff` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E788 | `core/base_page.py` | `retry_with_backoff` | cleanup | Narrowed and documented cleanup |
| E789 | `core/components/chart.py` | `_container` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E790 | `core/components/chart.py` | `_container` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E791 | `core/components/chart.py` | `_texts` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E792 | `core/components/chart.py` | `_texts` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E793 | `core/components/chart.py` | `_points_from_marks` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E794 | `core/components/chart.py` | `_points_from_marks` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E795 | `core/components/slicer.py` | `_dropdown_shows_selection` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E796 | `core/components/slicer.py` | `clear_search` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E797 | `core/components/visual.py` | `count_data_marks` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E798 | `core/components/visual.py` | `count_data_marks` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E799 | `core/components/visual.py` | `_first_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E800 | `core/components/visual.py` | `displayed_title_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E801 | `core/components/visual.py` | `displayed_title_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E802 | `core/components/visual_table.py` | `read_rows` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E803 | `core/components/visual_table.py` | `read_rows` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E804 | `core/components/visual_table.py` | `read_rows` | cleanup | Narrowed and documented cleanup |
| E805 | `core/components/visual_table.py` | `_require_click_target` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E806 | `core/components/visual_table.py` | `_click_at` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E807 | `core/components/visual_table.py` | `_click_overlay` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E808 | `core/components/visual_table.py` | `_click_show_as_table` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E809 | `core/portal/page.py` | `_report_frame` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E810 | `core/portal/page.py` | `_last_refresh_caption_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E811 | `core/portal/page.py` | `_last_refresh_caption_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E812 | `core/portal/page.py` | `_last_refresh_caption_text` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E813 | `core/portal/page.py` | `_click_even_if_hidden` | feeds an assertion | Raise contextual failure |
| E814 | `core/portal/page.py` | `_is_portal_home` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E815 | `core/portal/page.py` | `_is_portal_home` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E816 | `core/portal/page.py` | `_is_login_page` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E817 | `core/portal/page.py` | `_page_debug_summary` | cleanup | Narrowed and documented cleanup |
| E818 | `core/portal/page.py` | `_is_portal_profile_error` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E819 | `core/portal/page.py` | `_recover_from_portal_glitch` | feeds an assertion | Raise contextual failure |
| E820 | `core/portal/page.py` | `_open_all_products_catalog` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E821 | `core/portal/page.py` | `_open_all_products_catalog` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E822 | `core/portal/page.py` | `_open_all_products_catalog` | feeds an assertion | Preserved explicit failure with specific exceptions |
| E823 | `core/portal/page.py` | `_catalog_shows_no_products` | optional UI | Documented optional UI; fail if present and unreadable |
| E824 | `core/portal/page.py` | `_switch_catalog_to_archive` | feeds an assertion | Raise contextual failure |
| E825 | `core/portal/page.py` | `_open_dashboard_via_portal_search` | feeds an assertion | Raise contextual failure |
| E826 | `core/portal/page.py` | `_auto_click_hitachbrut` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E827 | `core/portal/page.py` | `_auto_click_hitachbrut` | feeds an assertion | Raise contextual failure |
| E828 | `core/portal/page.py` | `_auto_click_hitachbrut` | feeds an assertion | Raise contextual failure |
| E829 | `core/portal/page.py` | `_auto_click_hitachbrut` | feeds an assertion | Raise contextual failure |
| E830 | `core/portal/page.py` | `_ensure_authenticated` | feeds an assertion | Raise contextual failure |
| E831 | `core/portal/page.py` | `navigate` | feeds an assertion | Retry through BasePage.retry_with_backoff; fail with context |
| E832 | `core/portal/page.py` | `navigate` | feeds an assertion | Raise contextual failure |
| E833 | `core/portal/page.py` | `reload_and_measure_ready_ms` | feeds an assertion | Raise contextual failure |
| B001 | `browser_session.py` | `install_single_tab_policy` | feeds an assertion | Raise contextual failure |
| B002 | `browser_session.py` | `_on_new_page` | feeds an assertion | Preserve loading and Microsoft SSO popups; fail for other unreadable tabs |
| B003 | `browser_session.py` | `_on_new_page` | feeds an assertion | Raise contextual failure and leave the unknown tab open |
| B004 | `browser_session.py` | `_on_new_page` | cleanup | Narrowed and documented cleanup |
| B005 | `browser_session.py` | `_on_new_page` | feeds an assertion | Raise contextual failure |
| B006 | `browser_session.py` | `ensure_single_tab` | cleanup | Narrowed and documented cleanup; preserve SSO tabs |
| B007 | `browser_session.py` | `ensure_single_tab` | cleanup | Narrowed and documented cleanup |
| B008 | `browser_session.py` | `wait_for_auth_popups_to_finish` | optional UI | Tolerate only confirmed closed popups |
| B009 | `browser_session.py` | `save_auth_state` | cleanup | Narrowed warning without exposing session data |

## Live verification after the concurrent run finished

- Fleet smoke, initial run: 10 passed, 1 failed (`result/084-fleet-smoke-initial.xml`, `result/runs/20261227_081737/`). The freshness caption was an SVG element.
- Fleet smoke, after fixing SVG caption reads: 11 passed (`result/084-final-fleet-smoke.xml`, `result/runs/20261227_082117/`).
- Rescue capabilities sanity and UI: 7 passed (`result/084-step14-live.xml`, `result/runs/20261227_082626/`).
- Offline tests after these fixes: 289 passed, 3 pre-existing failures (`result/084-final-offline.xml`).

The full live regression run remains pending.
- Authorities status Screen 1 sanity and UI: 1 passed, 1 failed (`result/084-step2-live.xml`, `result/runs/20261227_082837/`). The freshness UI test passed; the sanity test failed while opening the district dropdown. See `findings.md`.
- Hosen status Screens 1 and 2: initial run failed both tests (`result/084-step6-live-initial.xml`, `result/runs/20261227_083202/`). After fixes, Screen 1 passed (`result/runs/20261227_083823/`) and Screen 2 passed (`result/084-step6-hosen2-live.xml`, `result/runs/20261227_084652/`).
- Latest offline run: 289 passed, 3 pre-existing failures (`result/084-final-offline.xml`).
- Final fleet smoke after the shared visual-table fix: 11 passed (`result/084-final-fleet-smoke.xml`, `result/runs/20261227_085049/`).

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

The aggregate JUnit file is `result/084-final.xml`. `baseline.json` remains incomplete because the pre-change code is no longer the working tree; `specs/083-unify-sanity-comparison/baseline.json` and the original snapshot `result/083-original/` were used where this baseline has no result.

### Changes from the baseline

252 existing tests have the same result. 401 tests added after the baseline all passed.

| Test identifier | Baseline result | Current result | Explanation | Resolution |
| --- | --- | --- | --- | --- |
| `tests/e2e/test_chart_drilldown.py::test_tooltip_expand_shows_sub_unit_children` | skipped | failed | An ineffective tooltip drilldown click is no longer skipped. | Left failing; exposed by 084. |
| `tests/e2e/test_table_validation.py::test_filtered_tab_count_matches_db` | failed | passed | Previously unsuccessful test now passes. | None needed. |
| `tests/e2e/test_table_validation.py::test_tab_table_row_count_matches_kpi[allocated]` | skipped | passed | Previously unsuccessful test now passes. | None needed. |
| `tests/e2e/test_table_validation.py::test_tab_table_row_count_matches_kpi[withdrawn]` | skipped | passed | Previously unsuccessful test now passes. | None needed. |
| `tests/e2e/test_table_validation.py::test_vehicle_search_matches_db` | failed | passed | Previously unsuccessful test now passes. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_alerted_population_by_settlement_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_alerts_by_date_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_alerts_by_hour_daily_avg_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_alerts_by_hour_sum_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_filtered_population_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_global_metrics_match_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_mahoz_daily_avg_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_mahoz_sum_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_nafa_daily_avg_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_nafa_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_rashut_daily_avg_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_rashut_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_yeshuv_daily_avg_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/alerts_analysis_dashboard/test_data_validation.py::test_hierarchy_yeshuv_matches_db` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py::test_authorities_screen1_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py::test_authorities_screen2_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py::test_authorities_screen3_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py::test_authorities_screen4_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py::test_authorities_screen5_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py::test_authorities_screen6_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py::test_authorities_screen7_matches_golden` | error | failed | Same 4,700 vs 4770 data mismatch as the original code. | Pre-existing; left failing. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_daily_alerts_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_daily_trends_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_expenses_by_authority_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_export_page_opens` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_export_table_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_kpi_metrics_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_category_actuals_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_credit_reasons_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_credited_ledger_rows` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_pull_source_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_summary_kpis_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/fleet_dashboard/test_db_sanity.py::test_ui_unit_breakdown_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/hosen_status_dashboard/test_screen1_sanity.py::test_hosen_screen1_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py::test_hosen_screen2_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py::test_hosen_screen3_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/hosen_status_dashboard/test_screen4_sanity.py::test_hosen_screen4_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen1_charts_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen1_filters_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen1_kpi_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen2_filters_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen2_investigation_rows_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen3_distributions_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen3_filters_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen3_surveys_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen4_feedback_rows_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/public_inquiries_dashboard/test_data_validation.py::test_hasbara_screen4_filters_match_golden` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-graph_1_2026]` | not run | passed | No baseline result; 083 baseline: failed. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-graph_2_2027]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-summary_cards]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-tabs-mihaletz_02]` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-tabs-saar]` | not run | passed | No baseline result; 083 baseline: failed. | None needed. |
| `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py::test_rescue_yaml_schema` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/sanity/status_picture_dashboard/test_status_picture_validation.py::test_screen_1_alerts_by_category` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/status_picture_dashboard/test_status_picture_validation.py::test_screen_1_filtered_metrics` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/status_picture_dashboard/test_status_picture_validation.py::test_screen_1_global_metrics` | error | passed | Baseline setup failed, mostly because the portal host did not resolve. | None needed. |
| `tests/sanity/status_picture_dashboard/test_status_picture_validation.py::test_screen_1_top_settlements` | error | failed | Tied settlement names differ from golden data; also failed before the refactor. | Pre-existing; left failing. |
| `tests/sanity/test_portal_navigation.py::test_all_dashboards_load_from_catalog` | failed | passed | Previously unsuccessful test now passes. | None needed. |
| `tests/sanity/test_portal_navigation.py::test_portal_login_and_shell_navigation` | failed | passed | Previously unsuccessful test now passes. | None needed. |
| `tests/ui/alerts_analysis_dashboard/test_population_invariants.py::test_hour_date_and_district_sums_match` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
| `tests/ui/alerts_analysis_dashboard/test_population_invariants.py::test_population_cards_within_total` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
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
| `tests/ui/fleet_dashboard/test_dashboard_smoke.py::test_dashboard_loads_within_sla` | not run | passed | No baseline result; 083 baseline: passed. | None needed. |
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

### Final checks

`git diff --check` reports no whitespace errors, and no existing file was split, moved, or renamed. The runs retain `report.html`, `run.csv`, per-test logs, and failure screenshots. Trace files are recorded only when tracing is enabled, which was off for these runs.

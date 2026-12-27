# Method and Definition Mapping: Authorities Status

Baseline: current working-tree `pages/authorities_status/page.py`, SHA-256 `9134c0cfcbf74dbb3b835fdac5e5e7b74e47b6fc02870a5a476f32f9f57b91ad`.

This inventory is the required mapping before any code is moved. Every original method, module-level function, constant, and class attribute has exactly one destination. Nested functions move with their enclosing definition. Existing definitions that currently have no caller are retained.

## Assignment rules

1. Trace references from each screen's public entry points and existing screen tests.
2. For the generic Screens 4–7 dispatcher, assign specialized branches according to the existing golden data in `data/reshuyot/db_sanity.yaml`. Preserve the dispatcher conditions so any previously accepted block still reaches the same implementation.
3. Assign a definition reached by one screen to that screen. Assign definitions reached by multiple screens to `common`, except the named Screen 1 readiness callbacks, which remain in `screen1`.
4. Retain unused definitions in the area indicated by their name, description, or surrounding related behavior. Generic unused definitions go to `common`.
5. If the baseline hash differs when implementation starts, update and review this mapping before moving any code.

## Summary

| Target module | Class | Methods | Module-level functions | Other definitions | Long JavaScript occurrences |
| --- | --- | ---: | ---: | ---: | ---: |
| `pages/authorities_status/common.py` | `AuthoritiesStatusCommon` | 167 | 12 | 12 | 27 |
| `pages/authorities_status/screen1.py` | `AuthoritiesStatusScreen1` | 34 | 1 | 2 | 8 |
| `pages/authorities_status/screen2.py` | `AuthoritiesStatusScreen2` | 74 | 9 | 5 | 22 |
| `pages/authorities_status/screen3.py` | `AuthoritiesStatusScreen3` | 15 | 0 | 0 | 2 |
| `pages/authorities_status/screen4.py` | `AuthoritiesStatusScreen4` | 5 | 0 | 0 | 0 |
| `pages/authorities_status/screen5.py` | `AuthoritiesStatusScreen5` | 5 | 0 | 0 | 1 |
| `pages/authorities_status/screen6.py` | `AuthoritiesStatusScreen6` | 8 | 0 | 0 | 4 |
| `pages/authorities_status/screen7.py` | `AuthoritiesStatusScreen7` | 57 | 0 | 0 | 9 |
| **Total** | | **365** | **22** | **19** | **73** |

`pages/authorities_status/page.py` retains the thin `AuthoritiesStatusPage` facade and receives no original screen implementation.

## common.py methods

| Original method | Original lines | Target | Basis |
| --- | --- | --- | --- |
| `__init__` | 617–625 | `common.py` | Dashboard initialization, identity, or readiness |
| `_report_ready_locator` | 627–628 | `common.py` | Dashboard initialization, identity, or readiness |
| `_role_name` | 630–636 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_slicer` | 638–656 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_visible_slicer_control` | 719–731 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_chip_texts_match_placeholder` | 837–843 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_select_date` | 973–1020 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_ensure_date_dropdown_open` | 1022–1029 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_visible_date_choice_row` | 1031–1044 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_visible_date_control` | 1046–1052 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_date_listbox` | 1054–1069 | `common.py` | Retained existing definition; associated with this area |
| `_pick_open_date` | 1071–1087 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_date_scroll_deltas` | 1089–1099 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_date_ordinal` | 1101–1107 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_date_pattern` | 1109–1112 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_visible_date_choice` | 1114–1136 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_date_row_selector` | 1138–1140 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_date_scroll_container` | 1142–1176 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_wait_for_date_rows` | 1178–1197 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_visible_date_texts` | 1199–1225 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_last_visible_date_text` | 1227–1230 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_first_visible_date_text` | 1232–1241 | `common.py` | Retained existing definition; associated with this area |
| `_scroll_date_list` | 1243–1300 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_bump_scroll_top` | 1302–1341 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_visible_date_row` | 1343–1356 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_raise_date_not_visible` | 1358–1384 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_sandbox_input` | 1386–1405 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_sandbox_combo_for_placeholder` | 1407–1438 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_wait_sandbox_input` | 1440–1452 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_sandbox_has_value` | 1454–1457 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_sandbox_option_count` | 1459–1482 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_wait_sandbox_options` | 1484–1495 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_sandbox_dropdown_items` | 1497–1500 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_sandbox_arrow` | 1502–1533 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_sandbox_dropdown_visible` | 1535–1542 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_open_sandbox_dropdown` | 1544–1565 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_pick_sandbox_choice` | 1567–1601 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_sandbox_pick_now` | 1603–1667 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_select_sandbox` | 1669–1699 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_chips` | 1701–1734 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_sandbox_selected_tokens` | 1736–1777 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_tokens_near_label` | 1831–1922 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_sandbox_tokens` | 1924–2116 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_section` | 2145–2159 | `common.py` | Used by Screens 1, 2, 4, 5, 6, 7 |
| `_digit_text` | 2168–2197 | `common.py` | Used by Screens 1, 4 |
| `_read_date` | 2217–2227 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_header_index` | 2429–2440 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_page_nav_labels` | 3000–3012 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_nav_name_matches` | 3014–3038 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_nav_suffix_matches` | 3040–3063 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_click_page_nav` | 3065–3100 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_visible_nav_names` | 3102–3126 | `common.py` | Used by Screens 3, 4, 5, 6, 7 |
| `_locator_visible` | 3128–3137 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_first_visible_phrase` | 3200–3215 | `common.py` | Used by Screens 2, 4, 5, 6, 7 |
| `_selected_filter_label` | 3286–3299 | `common.py` | Used by Screens 2, 3 |
| `_visual_for_phrase` | 3301–3313 | `common.py` | Used by Screens 2, 4, 5, 6, 7 |
| `_value_after_label` | 3449–3468 | `common.py` | Used by Screens 2, 4, 5, 6, 7 |
| `_menu_items` | 5407–5419 | `common.py` | Retained existing definition; associated with this area |
| `_back_button_pattern` | 5524–5526 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_export_search_roots` | 5528–5544 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_back_label_text` | 5546–5551 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_compact_back_box` | 5553–5592 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_back_control_script` | 5594–5620 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_click_back_via_pointer` | 5622–5636 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_click_back_to_report` | 5638–5706 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_back_button_gone` | 5708–5746 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_menu_blocks_back` | 5757–5771 | `common.py` | Retained existing definition; associated with this area |
| `_dismiss_context_menu` | 5773–5783 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_hierarchy_only_menu` | 5785–5793 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_back_to_report` | 5795–5824 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_show_table_pattern` | 5826–5828 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_click_show_table_in_any_frame` | 5830–5852 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_open_menu_text` | 5854–5884 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_open_show_as_table` | 5886–6024 | `common.py` | Used by Screens 2, 4, 5, 6, 7 |
| `_report_content_frame` | 6212–6224 | `common.py` | Used by Screens 1, 2, 3, 4, 5, 6, 7 |
| `_screen3_authority_grid` | 6915–6931 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_cell_text` | 6996–7003 | `common.py` | Used by Screens 3, 4, 5, 6, 7 |
| `_read_screen3_visible` | 7005–7114 | `common.py` | Used by Screens 3, 4, 5, 6, 7 |
| `_screen3_map_plot` | 7137–7168 | `common.py` | Used by Screens 3, 4, 5, 6, 7 |
| `_boxes_match` | 7216–7225 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_shares_authority_table` | 7227–7247 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_report_export_roots` | 7249–7267 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_non_authority_export_grid` | 7269–7314 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_export_grid_open` | 7316–7318 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_export_view_open` | 7320–7328 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_compact_back_visible` | 7330–7355 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_export_back_visible` | 7357–7359 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_show_table_confirmed` | 7361–7367 | `common.py` | Used by Screens 2, 3, 4, 5, 6, 7 |
| `_read_open_export_rows` | 7369–7386 | `common.py` | Used by Screens 3, 4, 5, 6, 7 |
| `_block_page_name` | 7487–7492 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_active_page_caption` | 7494–7509 | `common.py` | Retained existing definition; associated with this area |
| `_task_slicer_host` | 7613–7632 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_expect_task_row` | 7682–7691 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_block_ready_locator` | 7693–7709 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_block_settle` | 7711–7719 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `wait_for_block_idle` | 7721–7736 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `open_screen_by_title` | 7738–7751 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_filter_role_name` | 7769–7771 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_select_block_label` | 7773–7805 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_filter_host` | 7807–7815 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_checkbox_score` | 7817–7834 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_select_titled_checkbox` | 7836–7912 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_click_filter_button` | 7914–7947 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_header_dates` | 7949–8033 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_type_into_date` | 8035–8049 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_select_date_range` | 8051–8071 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `apply_block_filters` | 8073–8101 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_clear_block_filter` | 8103–8151 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_checked_slicer_labels` | 8153–8189 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_sandbox_chip` | 8191–8280 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_value_for_filter_label` | 8282–8472 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_block_filter` | 8474–8541 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_visible_text` | 8577–8608 | `common.py` | Used by Screens 1, 4, 5, 6, 7 |
| `_first_visible_node` | 8610–8621 | `common.py` | Used by Screens 1, 4, 5, 6, 7 |
| `_visual_blob` | 8623–8658 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_metric_near` | 8660–8677 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_adjacent_number` | 8679–8691 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_zipped_metrics` | 8693–8736 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_kpi` | 8738–8740 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_hebrew_label` | 8742–8747 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_blob_for_schema` | 8749–8760 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_donut_measure_labels` | 8762–8776 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_donut_measure_blob` | 8778–8860 | `common.py` | Used by Screens 4, 7 |
| `_donut_callout_number` | 8862–8881 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_percent_near_label` | 8883–8897 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_caption_column_measure` | 8899–9066 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_truncated_caption_measure` | 9068–9088 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_donut_measures` | 9090–9155 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_typed_visual` | 9157–9258 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_text_lines` | 9260–9262 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_title_span` | 9264–9273 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_slice_after_title` | 9275–9292 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_numbers_after_title` | 9294–9308 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_name_list` | 9310–9361 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_is_list_chrome` | 9363–9376 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_summary` | 9378–9392 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_summary_scope` | 9429–9440 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_fill_summary` | 9505–9571 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_text_after` | 9725–9749 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_view_mode_is_table` | 9751–9756 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_header_folds` | 9758–9767 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_grid_containing_header` | 10178–10213 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_grid_for_headers` | 10572–10633 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_menu_host` | 10635–10652 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_menu_rows` | 10654–10669 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_cached_menu_rows` | 10671–10675 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_align_record` | 10677–10704 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_identity_keys` | 10706–10720 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_row_is_detail` | 10722–10725 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_pivot_rows` | 10774–10876 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_table_rows` | 10878–10922 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_pivot_host` | 10924–10937 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_pivot_matrix` | 10939–10979 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_rows_from_pivot_matrix` | 10981–11007 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_pivot_wide` | 11009–11045 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_fill_summary_blanks` | 11047–11073 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_visible_export_grids` | 11075–11090 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_absorb_export_bucket` | 11092–11170 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_rows_from_export_bucket` | 11172–11193 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_wide_menu_rows` | 11195–11258 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_collapsed_summary` | 11260–11276 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_merge_blank_identity_rows` | 11278–11293 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_visible_summary_rows` | 11295–11301 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_fill_summary_from_totals` | 11303–11317 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_summary_record` | 11319–11347 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `_read_block_value` | 13176–13204 | `common.py` | Used by Screens 4, 5, 6, 7 |
| `read_block_metrics` | 13206–13247 | `common.py` | Used by Screens 4, 5, 6, 7 |

## screen1.py methods

| Original method | Original lines | Target | Basis |
| --- | --- | --- | --- |
| `_screen_1_settle` | 658–666 | `screen1.py` | Screen 1 readiness; retained default callback for shared filters |
| `wait_for_screen_1_idle` | 668–683 | `screen1.py` | Screen 1 readiness; retained default callback for shared filters |
| `select_screen_1_filter` | 685–717 | `screen1.py` | Used by Screen 1 |
| `_open_dropdown_away_from_clear` | 733–786 | `screen1.py` | Used by Screen 1 |
| `_pick_open_filter_choice` | 788–818 | `screen1.py` | Used by Screen 1 |
| `_select_dropdown_label` | 820–835 | `screen1.py` | Used by Screen 1 |
| `_chips_match_slicer` | 845–851 | `screen1.py` | Used by Screen 1 |
| `_current_filter_labels` | 853–874 | `screen1.py` | Used by Screen 1 |
| `_live_filter_labels` | 876–888 | `screen1.py` | Used by Screen 1 |
| `_await_live_filter_labels` | 890–907 | `screen1.py` | Used by Screen 1 |
| `_restore_screen_1_filters` | 909–920 | `screen1.py` | Used by Screen 1 |
| `_reselect_sandbox_after_date` | 922–946 | `screen1.py` | Used by Screen 1 |
| `wait_for_screen_1_filter_labels` | 948–961 | `screen1.py` | Used by Screen 1 |
| `_require_filter_label` | 963–971 | `screen1.py` | Used by Screen 1 |
| `_sandbox_combo_visible` | 1779–1829 | `screen1.py` | Used by Screen 1 |
| `section_anchor_visible` | 2118–2139 | `screen1.py` | Used by Screen 1 |
| `_document_visible` | 2141–2143 | `screen1.py` | Used by Screen 1 |
| `_svg_text` | 2161–2166 | `screen1.py` | Used by Screen 1 |
| `read_screen_1_metrics` | 2199–2215 | `screen1.py` | Used by Screen 1 |
| `_survey_measure_text` | 2229–2231 | `screen1.py` | Used by Screen 1 |
| `_count_for_heading` | 2233–2288 | `screen1.py` | Used by Screen 1 |
| `_grid_near_heading` | 2290–2333 | `screen1.py` | Used by Screen 1 |
| `_painted_svg_digit` | 2335–2373 | `screen1.py` | Used by Screen 1 |
| `_survey_filled_digit` | 2375–2400 | `screen1.py` | Used by Screen 1 |
| `_read_survey_status` | 2402–2407 | `screen1.py` | Used by Screen 1 |
| `_read_authorities_status` | 2409–2427 | `screen1.py` | Used by Screen 1 |
| `_row_trend` | 2442–2480 | `screen1.py` | Used by Screen 1 |
| `_status_rows` | 2482–2557 | `screen1.py` | Used by Screen 1 |
| `_read_facilities` | 2559–2595 | `screen1.py` | Used by Screen 1 |
| `_names_under` | 2597–2659 | `screen1.py` | Used by Screen 1 |
| `_facility_near` | 2661–2762 | `screen1.py` | Used by Screen 1 |
| `_facility_sides` | 2764–2838 | `screen1.py` | Used by Screen 1 |
| `_name_rows` | 2840–2888 | `screen1.py` | Used by Screen 1 |
| `_read_missing_daily_report` | 2890–2906 | `screen1.py` | Used by Screen 1 |

## screen2.py methods

| Original method | Original lines | Target | Basis |
| --- | --- | --- | --- |
| `_screen_2_page_name` | 2908–2913 | `screen2.py` | Used by Screen 2 |
| `_screen_2_ready_locator` | 2915–2924 | `screen2.py` | Used by Screen 2 |
| `_screen_2_settle` | 2926–2934 | `screen2.py` | Used by Screen 2 |
| `wait_for_screen_2_idle` | 2936–2951 | `screen2.py` | Used by Screen 2 |
| `open_screen_2` | 3139–3148 | `screen2.py` | Used by Screen 2 |
| `select_screen_2_filter` | 3150–3167 | `screen2.py` | Used by Screen 2 |
| `_phrase_visible` | 3217–3219 | `screen2.py` | Used by Screen 2 |
| `screen_2_section_visible` | 3221–3254 | `screen2.py` | Used by Screen 2 |
| `_nearest_metric` | 3315–3415 | `screen2.py` | Used by Screen 2 |
| `_metric_from_visual` | 3417–3435 | `screen2.py` | Used by Screen 2 |
| `_read_sector_profile` | 3437–3447 | `screen2.py` | Used by Screen 2 |
| `_protection_blob` | 3470–3490 | `screen2.py` | Used by Screen 2 |
| `_read_protection_data` | 3492–3503 | `screen2.py` | Used by Screen 2 |
| `_service_targets_grid` | 3505–3539 | `screen2.py` | Used by Screen 2 |
| `_map_service_rows` | 3541–3562 | `screen2.py` | Used by Screen 2 |
| `_chart_skip` | 3564–3591 | `screen2.py` | Used by Screen 2 |
| `_painted_chart_nodes` | 3593–3599 | `screen2.py` | Retained existing definition; associated with this area |
| `_painted_chart_groups` | 3601–3671 | `screen2.py` | Used by Screen 2 |
| `_pair_paint_by_row` | 3673–3767 | `screen2.py` | Used by Screen 2 |
| `_service_targets_from_paint` | 3769–3797 | `screen2.py` | Used by Screen 2 |
| `_pairs_from_chart_text` | 3799–3860 | `screen2.py` | Used by Screen 2 |
| `_service_visual_rows` | 3862–3889 | `screen2.py` | Used by Screen 2 |
| `_visible_text_nodes` | 3891–3948 | `screen2.py` | Used by Screen 2 |
| `_read_service_targets` | 3950–4057 | `screen2.py` | Used by Screen 2 |
| `_service_targets_from_locators` | 4059–4170 | `screen2.py` | Used by Screen 2 |
| `_trim_service_name` | 4172–4183 | `screen2.py` | Used by Screen 2 |
| `_aria_blob` | 4185–4209 | `screen2.py` | Retained existing definition; associated with this area |
| `_service_targets_from_aria` | 4211–4241 | `screen2.py` | Retained existing definition; associated with this area |
| `_service_chart_heading` | 4243–4266 | `screen2.py` | Retained existing definition; associated with this area |
| `_nested_frame_text` | 4268–4289 | `screen2.py` | Retained existing definition; associated with this area |
| `_trends_heading` | 4291–4352 | `screen2.py` | Used by Screen 2 |
| `_chart_host` | 4354–4412 | `screen2.py` | Used by Screen 2 |
| `_largest_plot` | 4414–4451 | `screen2.py` | Retained existing definition; associated with this area |
| `_chart_candidates` | 4453–4484 | `screen2.py` | Used by Screen 2 |
| `_map_trend_rows` | 4539–4589 | `screen2.py` | Used by Screen 2 |
| `_read_grade_trends` | 4591–4611 | `screen2.py` | Used by Screen 2 |
| `_view_label_visible` | 4613–4624 | `screen2.py` | Retained existing definition; associated with this area |
| `_open_screen_2_view` | 4626–4673 | `screen2.py` | Retained existing definition; associated with this area |
| `_final_grade_node` | 4675–4677 | `screen2.py` | Used by Screen 2 |
| `_district_score_grid` | 4679–4697 | `screen2.py` | Used by Screen 2 |
| `_district_table_node` | 4699–4701 | `screen2.py` | Used by Screen 2 |
| `_selection_facts` | 4703–4828 | `screen2.py` | Used by Screen 2 |
| `_selected_point_date` | 4830–4832 | `screen2.py` | Used by Screen 2 |
| `_clear_marked` | 4834–4842 | `screen2.py` | Used by Screen 2 |
| `_mark_table_host` | 4844–4873 | `screen2.py` | Used by Screen 2 |
| `_read_marked_table` | 4875–4896 | `screen2.py` | Retained existing definition; associated with this area |
| `_read_district_grid` | 4898–5026 | `screen2.py` | Used by Screen 2 |
| `_final_grade_ready` | 5028–5052 | `screen2.py` | Retained existing definition; associated with this area |
| `select_sub_tab` | 5054–5087 | `screen2.py` | Used by Screen 2 |
| `_wait_sub_tab_ready` | 5089–5168 | `screen2.py` | Used by Screen 2 |
| `_sub_tab_signal` | 5170–5181 | `screen2.py` | Used by Screen 2 |
| `_sub_tab_content` | 5183–5200 | `screen2.py` | Used by Screen 2 |
| `_mark_sub_tab` | 5202–5282 | `screen2.py` | Used by Screen 2 |
| `_clear_sub_tab_mark` | 5284–5292 | `screen2.py` | Used by Screen 2 |
| `_mark_screen2_visual` | 5294–5352 | `screen2.py` | Used by Screen 2 |
| `_plot_target` | 5354–5384 | `screen2.py` | Retained existing definition; associated with this area |
| `_native_score_grid` | 5386–5405 | `screen2.py` | Used by Screen 2 |
| `_read_plain_grid` | 5421–5522 | `screen2.py` | Used by Screen 2 |
| `_leave_show_as_table` | 5748–5755 | `screen2.py` | Used by Screen 2 |
| `extract_visual_as_table` | 6026–6118 | `screen2.py` | Used by Screen 2 |
| `_visible_export_grid` | 6120–6147 | `screen2.py` | Used by Screen 2 |
| `_selected_option_date` | 6149–6194 | `screen2.py` | Used by Screen 2 |
| `_export_selected_date` | 6196–6210 | `screen2.py` | Used by Screen 2 |
| `_chart_score_label` | 6226–6253 | `screen2.py` | Used by Screen 2 |
| `_scores_for_axis_dates` | 6255–6372 | `screen2.py` | Used by Screen 2 |
| `_walk_chart_scores` | 6374–6453 | `screen2.py` | Used by Screen 2 |
| `_final_grade_grid_rows` | 6455–6471 | `screen2.py` | Used by Screen 2 |
| `_final_grade_plot_rows` | 6473–6685 | `screen2.py` | Used by Screen 2 |
| `_read_final_grade_trend` | 6687–6739 | `screen2.py` | Used by Screen 2 |
| `_largest_chart_plot` | 6741–6771 | `screen2.py` | Used by Screen 2 |
| `_final_grade_from_chart_text` | 6773–6822 | `screen2.py` | Retained existing definition; associated with this area |
| `_read_plot_table` | 6824–6855 | `screen2.py` | Retained existing definition; associated with this area |
| `_read_table_data` | 6857–6893 | `screen2.py` | Used by Screen 2 |
| `read_screen_2_metrics` | 6895–6913 | `screen2.py` | Used by Screen 2 |

## screen3.py methods

| Original method | Original lines | Target | Basis |
| --- | --- | --- | --- |
| `_screen_3_page_name` | 2953–2958 | `screen3.py` | Used by Screen 3 |
| `_screen_3_ready_locator` | 2960–2971 | `screen3.py` | Used by Screen 3 |
| `_screen_3_settle` | 2973–2981 | `screen3.py` | Used by Screen 3 |
| `wait_for_screen_3_idle` | 2983–2998 | `screen3.py` | Used by Screen 3 |
| `open_screen_3` | 3169–3179 | `screen3.py` | Used by Screen 3 |
| `select_screen_3_filter` | 3181–3198 | `screen3.py` | Used by Screen 3 |
| `screen_3_section_visible` | 3256–3284 | `screen3.py` | Used by Screen 3 |
| `_mark_screen3_summary_hosts` | 6933–6980 | `screen3.py` | Retained existing definition; associated with this area |
| `_clear_screen3_summary_hosts` | 6982–6994 | `screen3.py` | Retained existing definition; associated with this area |
| `_read_screen3_table` | 7116–7135 | `screen3.py` | Used by Screen 3 |
| `_click_show_table_menuitem` | 7170–7214 | `screen3.py` | Used by Screen 3 |
| `_probe_show_table` | 7388–7423 | `screen3.py` | Used by Screen 3 |
| `_summary_from_open_export` | 7425–7441 | `screen3.py` | Used by Screen 3 |
| `_read_show_as_table_summary` | 7443–7472 | `screen3.py` | Used by Screen 3 |
| `read_screen_3_metrics` | 7474–7485 | `screen3.py` | Used by Screen 3 |

## screen4.py methods

| Original method | Original lines | Target | Basis |
| --- | --- | --- | --- |
| `open_screen_4` | 7753–7755 | `screen4.py` | Used by Screen 4 |
| `_fill_fraction` | 9394–9427 | `screen4.py` | Used by Screen 4 |
| `_survey_filled_count` | 9573–9631 | `screen4.py` | Used by Screen 4 |
| `_survey_out_of_count` | 9633–9654 | `screen4.py` | Used by Screen 4 |
| `read_screen_4_metrics` | 13249–13251 | `screen4.py` | Used by Screen 4 |

## screen5.py methods

| Original method | Original lines | Target | Basis |
| --- | --- | --- | --- |
| `_click_targets_button` | 7511–7611 | `screen5.py` | Used by Screen 5 |
| `_caption_visible` | 7634–7645 | `screen5.py` | Used by Screen 5 |
| `_ensure_targets_page` | 7647–7680 | `screen5.py` | Used by Screen 5 |
| `open_screen_5` | 7757–7759 | `screen5.py` | Used by Screen 5 |
| `read_screen_5_metrics` | 13253–13255 | `screen5.py` | Used by Screen 5 |

## screen6.py methods

| Original method | Original lines | Target | Basis |
| --- | --- | --- | --- |
| `open_screen_6` | 7761–7763 | `screen6.py` | Used by Screen 6 |
| `_indicator_from_text` | 11359–11376 | `screen6.py` | Used by Screen 6 |
| `_indicator_bool` | 11378–11429 | `screen6.py` | Retained existing definition; associated with this area |
| `_mark_role_card` | 11431–12026 | `screen6.py` | Used by Screen 6 |
| `_clear_role_card` | 12028–12040 | `screen6.py` | Retained existing definition; associated with this area |
| `_municipality_node` | 12042–12081 | `screen6.py` | Retained existing definition; associated with this area |
| `_read_roles` | 12083–12139 | `screen6.py` | Used by Screen 6 |
| `read_screen_6_metrics` | 13257–13259 | `screen6.py` | Used by Screen 6 |

## screen7.py methods

| Original method | Original lines | Target | Basis |
| --- | --- | --- | --- |
| `_open_tab_chart` | 4486–4537 | `screen7.py` | Used by Screen 7 |
| `open_screen_7` | 7765–7767 | `screen7.py` | Used by Screen 7 |
| `_click_named` | 8543–8566 | `screen7.py` | Used by Screen 7 |
| `_confirm_label` | 8568–8575 | `screen7.py` | Used by Screen 7 |
| `_holiday_authority_count` | 9442–9503 | `screen7.py` | Used by Screen 7 |
| `_bracket_near_label` | 9656–9723 | `screen7.py` | Used by Screen 7 |
| `_named_control` | 9769–9808 | `screen7.py` | Used by Screen 7 |
| `_required_header_keys` | 9810–9819 | `screen7.py` | Used by Screen 7 |
| `_header_key_folds` | 9821–9826 | `screen7.py` | Used by Screen 7 |
| `_header_line_pattern` | 9828–9836 | `screen7.py` | Used by Screen 7 |
| `_visible_header_folds` | 9838–9862 | `screen7.py` | Used by Screen 7 |
| `_folds_cover_headers` | 9864–9872 | `screen7.py` | Used by Screen 7 |
| `_visible_data_grids` | 9874–9887 | `screen7.py` | Used by Screen 7 |
| `_box_covers_tab` | 9889–9892 | `screen7.py` | Used by Screen 7 |
| `_tab_box_and_scope` | 9894–9925 | `screen7.py` | Used by Screen 7 |
| `_await_tab_measure_grid` | 9927–9953 | `screen7.py` | Used by Screen 7 |
| `_visuals_under_tab` | 9955–9999 | `screen7.py` | Used by Screen 7 |
| `_node_covers_headers` | 10001–10003 | `screen7.py` | Used by Screen 7 |
| `_read_target_for_headers` | 10005–10038 | `screen7.py` | Used by Screen 7 |
| `_active_tab_root` | 10040–10075 | `screen7.py` | Used by Screen 7 |
| `_covering_grid_below_tab` | 10077–10114 | `screen7.py` | Used by Screen 7 |
| `_tab_has_visual` | 10116–10118 | `screen7.py` | Used by Screen 7 |
| `_mark_tab_visuals` | 10120–10149 | `screen7.py` | Used by Screen 7 |
| `_await_active_tab_root` | 10151–10176 | `screen7.py` | Used by Screen 7 |
| `_distinctive_headers` | 10215–10229 | `screen7.py` | Used by Screen 7 |
| `_header_candidate_texts` | 10231–10270 | `screen7.py` | Used by Screen 7 |
| `_grid_matches_distinctive` | 10272–10277 | `screen7.py` | Used by Screen 7 |
| `_mark_header_visual` | 10279–10375 | `screen7.py` | Retained dependency of `_visual_for_headers` |
| `_visual_for_headers` | 10377–10404 | `screen7.py` | Retained existing definition; associated with this area |
| `_schema_key_for_header` | 10406–10421 | `screen7.py` | Used by Screen 7 |
| `_read_header_viewport` | 10423–10549 | `screen7.py` | Used by Screen 7 |
| `_read_header_rows` | 10551–10570 | `screen7.py` | Used by Screen 7 |
| `_measure_keys` | 10727–10738 | `screen7.py` | Used by Screen 7 |
| `_rows_carry_measure` | 10740–10751 | `screen7.py` | Used by Screen 7 |
| `_rows_with_measure` | 10753–10772 | `screen7.py` | Used by Screen 7 |
| `_read_total` | 11349–11357 | `screen7.py` | Used by Screen 7 |
| `_read_section` | 12141–12199 | `screen7.py` | Used by Screen 7 |
| `_read_labeled_bars` | 12201–12274 | `screen7.py` | Used by Screen 7 |
| `_describe_tab_visuals` | 12276–12327 | `screen7.py` | Retained existing definition; associated with this area |
| `_schema_is_gap` | 12329–12335 | `screen7.py` | Used by Screen 7 |
| `_column_header_labels` | 12337–12365 | `screen7.py` | Used by Screen 7 |
| `_split_grid_for_distinctive` | 12367–12403 | `screen7.py` | Used by Screen 7 |
| `_await_split_grid` | 12405–12437 | `screen7.py` | Used by Screen 7 |
| `_open_view_column_headers` | 12439–12449 | `screen7.py` | Used by Screen 7 |
| `_frame_grid_covering_headers` | 12451–12475 | `screen7.py` | Used by Screen 7 |
| `_nearest_grid_under_tab` | 12477–12503 | `screen7.py` | Used by Screen 7 |
| `_identity_row_text` | 12505–12516 | `screen7.py` | Used by Screen 7 |
| `_gap_mismatch_text` | 12518–12528 | `screen7.py` | Used by Screen 7 |
| `_visuals_opening_below_tab` | 12530–12582 | `screen7.py` | Used by Screen 7 |
| `_read_gap_column_chart` | 12584–12636 | `screen7.py` | Used by Screen 7 |
| `_column_band_below_tab` | 12638–12699 | `screen7.py` | Used by Screen 7 |
| `_column_pairs_in_visual` | 12701–12775 | `screen7.py` | Used by Screen 7 |
| `_describe_gap_chart` | 12777–12828 | `screen7.py` | Used by Screen 7 |
| `_gap_pairs_from_band` | 12830–12898 | `screen7.py` | Used by Screen 7 |
| `_pairs_from_column_payload` | 12900–13022 | `screen7.py` | Used by Screen 7 |
| `_read_tab_section` | 13024–13174 | `screen7.py` | Used by Screen 7 |
| `read_screen_7_metrics` | 13261–13263 | `screen7.py` | Used by Screen 7 |

## Module-level definitions and class attributes

Module-level definitions used outside their owning module receive the public name shown below. Update all references to the renamed definition. Keep original names when the definition is used only within its module.

| Original definition | Kind | Original lines | Target | Cross-module public name |
| --- | --- | --- | --- | --- |
| `_BIDI` | module definition | 25–25 | `common.py` | — |
| `_HEBREW` | module definition | 26–26 | `common.py` | `HEBREW` |
| `_FILTER_ROLES` | module definition | 27–31 | `common.py` | `FILTER_ROLES` |
| `_STATUS_HEADINGS` | module definition | 32–36 | `screen1.py` | — |
| `_FACILITY_HEADINGS` | module definition | 37–41 | `screen1.py` | — |
| `_SKIP_CELL` | module definition | 42–53 | `common.py` | `SKIP_CELL` |
| `_DATE_CELL` | module definition | 54–54 | `common.py` | `DATE_CELL` |
| `_SCREEN_2_NAV_ROLES` | module definition | 55–55 | `common.py` | — |
| `_SCREEN_2_PROFILE_LABELS` | module definition | 56–66 | `screen2.py` | — |
| `_SCREEN_2_PROTECTION_LABELS` | module definition | 67–72 | `screen2.py` | — |
| `_SCREEN_2_SECTION_LABELS` | module definition | 73–80 | `screen2.py` | — |
| `_SCREEN_2_SUB_TABS` | module definition | 81–86 | `screen2.py` | — |
| `_SUB_TAB_MARK` | module definition | 87–87 | `screen2.py` | — |
| `_SHOW_TABLE_LABELS` | module definition | 88–88 | `common.py` | — |
| `_BACK_TO_REPORT_LABELS` | module definition | 89–89 | `common.py` | — |
| `_ACTIVE_PAGE_CAPTION_JS` | module definition | 90–135 | `common.py` | — |
| `_LEFT_EXPORT_PAGE_JS` | module definition | 136–197 | `common.py` | — |
| `_plain` | function | 200–205 | `common.py` | `plain` |
| `_filter_chrome` | function | 208–219 | `common.py` | — |
| `_fold_header` | function | 222–225 | `common.py` | — |
| `_FORMAT_CHARS` | module definition | 228–230 | `common.py` | — |
| `_header_key` | function | 233–236 | `common.py` | — |
| `_loose_header` | function | 239–244 | `common.py` | — |
| `_join_cell` | function | 247–258 | `common.py` | — |
| `_measure_text` | function | 261–270 | `common.py` | `measure_text` |
| `_promote_total_label` | function | 273–290 | `common.py` | — |
| `_summary_mapping` | function | 293–330 | `common.py` | `summary_mapping` |
| `_fold_quotes` | function | 333–341 | `common.py` | `fold_quotes` |
| `_quote_spellings` | function | 344–355 | `common.py` | `quote_spellings` |
| `_canon_date` | function | 358–366 | `common.py` | `canon_date` |
| `_authority_score_header` | function | 369–372 | `screen2.py` | — |
| `_final_grade_point` | function | 375–380 | `screen2.py` | — |
| `_choose_selected_date` | function | 383–465 | `screen2.py` | — |
| `_map_final_grade_rows` | function | 468–505 | `screen2.py` | — |
| `_dedupe_doubled` | function | 508–514 | `screen2.py` | — |
| `_doubled_tokens` | function | 517–526 | `screen2.py` | — |
| `_label_date_score` | function | 529–540 | `screen2.py` | — |
| `_series_from_chart_blob` | function | 543–574 | `screen2.py` | — |
| `_map_district_rows` | function | 577–596 | `screen2.py` | — |
| `_trend_from_paint` | function | 599–611 | `screen1.py` | — |
| `DASHBOARD_SEARCH_TERM` | class attribute | 615–615 | `common.py` | — |

## Dependencies outside the owning screen

The following references cross into a screen-specific module from another module. They preserve existing dispatch and default behavior. All other cross-module references should point to `common`.

| Caller | Caller module | Referenced definition | Definition module |
| --- | --- | --- | --- |
| `_slicer` | `common.py` | `_screen_1_settle` | `screen1.py` |
| `_select_date` | `common.py` | `_screen_1_settle` | `screen1.py` |
| `apply_block_filters` | `common.py` | `_ensure_targets_page` | `screen5.py` |
| `_fill_summary` | `common.py` | `_bracket_near_label` | `screen7.py` |
| `_fill_summary` | `common.py` | `_fill_fraction` | `screen4.py` |
| `_fill_summary` | `common.py` | `_holiday_authority_count` | `screen7.py` |
| `_fill_summary` | `common.py` | `_survey_filled_count` | `screen4.py` |
| `_fill_summary` | `common.py` | `_survey_out_of_count` | `screen4.py` |
| `_read_block_value` | `common.py` | `_read_roles` | `screen6.py` |
| `_read_block_value` | `common.py` | `_read_section` | `screen7.py` |
| `_read_block_value` | `common.py` | `_read_tab_section` | `screen7.py` |
| `read_block_metrics` | `common.py` | `_read_roles` | `screen6.py` |

## JavaScript extraction

Extract every embedded JavaScript string or template spanning 5 or more source lines. Shorter expressions remain inline. Paths below are relative to `pages/authorities_status/`. The 73 occurrences produce 72 files because Screens 3 and 6 contain an identical attribute-cleanup script. Create that shared file during the Screen 3 step and reuse it during the Screen 6 step.

| Original lines | Owner | Target file | Form |
| --- | --- | --- | --- |
| 90–135 | `_ACTIVE_PAGE_CAPTION_JS` | `js/common/active_page_caption.js` | Static |
| 136–197 | `_LEFT_EXPORT_PAGE_JS` | `js/common/left_export_page.js` | Static |
| 1182–1191 | `_wait_for_date_rows` | `js/common/wait_for_date_rows.js` | Static |
| 1279–1292 | `_scroll_date_list` | `js/common/scroll_date_list.js` | Static |
| 1306–1335 | `_bump_scroll_top` | `js/common/bump_scroll_top.js` | Static |
| 1463–1471 | `_sandbox_option_count` | `js/common/sandbox_option_count.js` | Static |
| 1611–1660 | `_sandbox_pick_now` | `js/common/sandbox_pick_now.js` | Static |
| 1743–1769 | `_sandbox_selected_tokens` | `js/common/sandbox_selected_tokens.js` | Static |
| 1794–1821 | `_sandbox_combo_visible` | `js/screen1/sandbox_combo_visible.js` | Static |
| 1838–1884 | `_tokens_near_label` | `js/common/tokens_near_label.js` | Static |
| 1932–1988 | `_sandbox_tokens` | `js/common/sandbox_tokens.js` | Static |
| 2244–2272 | `_count_for_heading` | `js/screen1/count_for_heading.js` | Static |
| 2301–2326 | `_grid_near_heading` | `js/screen1/grid_near_heading.js` | Static |
| 2446–2460 | `_row_trend` | `js/screen1/row_trend.js` | Static |
| 2602–2651 | `_names_under` | `js/screen1/names_under.js` | Static |
| 2670–2749 | `_facility_near` | `js/screen1/facility_near.js` | Static |
| 2772–2799 | `_facility_sides` | `js/screen1/facility_sides.js` | Static |
| 2816–2830 | `_facility_sides` | `js/screen1/facility_sides_2.js` | Static |
| 3326–3404 | `_nearest_metric` | `js/screen2/nearest_metric.js` | Static |
| 3603–3646 | `_painted_chart_groups` | `js/screen2/painted_chart_groups.js` | Static |
| 3896–3911 | `_visible_text_nodes` | `js/screen2/visible_text_nodes.js` | Static |
| 3922–3941 | `_visible_text_nodes` | `js/screen2/visible_text_nodes_2.js` | Static |
| 4189–4204 | `_aria_blob` | `js/screen2/aria_blob.js` | Static |
| 4217–4232 | `_service_targets_from_aria` | `js/screen2/service_targets_from_aria.js` | Static |
| 4306–4318 | `_trends_heading` | `js/screen2/trends_heading.js` | Static |
| 4322–4337 | `_trends_heading` | `js/screen2/trends_heading_2.js` | Static |
| 4358–4404 | `_chart_host` | `js/screen2/chart_host.js` | Static |
| 4418–4443 | `_largest_plot` | `js/screen2/largest_plot.js` | Static |
| 4707–4823 | `_selection_facts` | `js/screen2/selection_facts.js` | Static |
| 4848–4865 | `_mark_table_host` | `js/screen2/mark_table_host.js` | Static |
| 4906–4929 | `_read_district_grid` | `js/screen2/read_district_grid.js` | Static |
| 5107–5159 | `_wait_sub_tab_ready` | `js/screen2/wait_sub_tab_ready.js` | Static |
| 5207–5270 | `_mark_sub_tab` | `js/screen2/mark_sub_tab.js` | Static |
| 5299–5340 | `_mark_screen2_visual` | `js/screen2/mark_screen2_visual.js` | Static |
| 5605–5620 | `_back_control_script` | `js/common/back_control_script.js` | Template |
| 5902–5914 | `_open_show_as_table` | `js/common/open_show_as_table.js` | Static |
| 5985–6006 | `_open_show_as_table` | `js/common/open_show_as_table_2.js` | Static |
| 6157–6189 | `_selected_option_date` | `js/screen2/selected_option_date.js` | Static |
| 6230–6248 | `_chart_score_label` | `js/screen2/chart_score_label.js` | Static |
| 6278–6301 | `_scores_for_axis_dates` | `js/screen2/scores_for_axis_dates.js` | Static |
| 6335–6351 | `_scores_for_axis_dates` | `js/screen2/scores_for_axis_dates_2.js` | Static |
| 6423–6441 | `_walk_chart_scores` | `js/screen2/walk_chart_scores.js` | Static |
| 6485–6569 | `_final_grade_plot_rows` | `js/screen2/final_grade_plot_rows.js` | Static |
| 6939–6971 | `_mark_screen3_summary_hosts` | `js/screen3/mark_screen3_summary_hosts.js` | Static |
| 6986–6990 | `_clear_screen3_summary_hosts` | `js/common/clear_attribute_marks.js` | Static |
| 7562–7602 | `_click_targets_button` | `js/screen5/click_targets_button.js` | Static |
| 7880–7888 | `_select_titled_checkbox` | `js/common/select_titled_checkbox.js` | Static |
| 7960–8010 | `_header_dates` | `js/common/header_dates.js` | Static |
| 8116–8140 | `_clear_block_filter` | `js/common/clear_block_filter.js` | Static |
| 8159–8177 | `_checked_slicer_labels` | `js/common/checked_slicer_labels.js` | Static |
| 8202–8267 | `_sandbox_chip` | `js/common/sandbox_chip.js` | Static |
| 8291–8312 | `_value_for_filter_label` | `js/common/value_for_filter_label.js` | Static |
| 8313–8344 | `_value_for_filter_label` | `js/common/value_for_filter_label_2.js` | Static |
| 8345–8385 | `_value_for_filter_label` | `js/common/value_for_filter_label_3.js` | Static |
| 8782–8826 | `_donut_measure_blob` | `js/common/donut_measure_blob.js` | Static |
| 8852–8856 | `_donut_measure_blob` | `js/common/donut_measure_blob_2.js` | Static |
| 8916–9052 | `_caption_column_measure` | `js/common/caption_column_measure.js` | Static |
| 9448–9472 | `_holiday_authority_count` | `js/screen7/holiday_authority_count.js` | Static |
| 9658–9710 | `_bracket_near_label` | `js/screen7/bracket_near_label.js` | Static |
| 10235–10263 | `_header_candidate_texts` | `js/screen7/header_candidate_texts.js` | Static |
| 10330–10365 | `_mark_header_visual` | `js/screen7/mark_header_visual.js` | Static |
| 10427–10476 | `_read_header_viewport` | `js/screen7/read_header_viewport.js` | Static |
| 10794–10825 | `_read_pivot_rows` | `js/common/read_pivot_rows.js` | Static |
| 10943–10974 | `_pivot_matrix` | `js/common/pivot_matrix.js` | Static |
| 11096–11145 | `_absorb_export_bucket` | `js/common/absorb_export_bucket.js` | Static |
| 11382–11418 | `_indicator_bool` | `js/screen6/indicator_bool.js` | Static |
| 11446–12000 | `_mark_role_card` | `js/screen6/mark_role_card.js` | Static |
| 12032–12036 | `_clear_role_card` | `js/common/clear_attribute_marks.js` | Static |
| 12046–12071 | `_municipality_node` | `js/screen6/municipality_node.js` | Static |
| 12221–12241 | `_read_labeled_bars` | `js/screen7/read_labeled_bars.js` | Static |
| 12642–12693 | `_column_band_below_tab` | `js/screen7/column_band_below_tab.js` | Static |
| 12705–12768 | `_column_pairs_in_visual` | `js/screen7/column_pairs_in_visual.js` | Static |
| 12811–12822 | `_describe_gap_chart` | `js/screen7/describe_gap_chart.js` | Static |

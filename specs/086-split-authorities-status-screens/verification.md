# Verification: Split Authorities Status Dashboard by Screen

Baseline source SHA-256: `9134c0cfcbf74dbb3b835fdac5e5e7b74e47b6fc02870a5a476f32f9f57b91ad`.

The mapping accounts for all 365 methods and 41 other definitions.

## baseline

Command: `python -m pytest tests/unit tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard tests/ui/fleet_dashboard`

Exit code: 1. Results: 10 failed, 473 passed. Total: 483.

Fleet UI: 11 passed.

- `tests.unit.test_failure_screenshot::test_call_failure_attaches_html_and_screenshot`: failed. AttributeError: <module 'conftest' from 'C:\\Users\\TAL SHAUL\\Documents\\Validation-Core-main\\conftest.py'> has no attribute 'SCREENSHOTS_DIR'
- `tests.unit.test_failure_screenshot::test_reportportal_error_does_not_fail_screenshot`: failed. AttributeError: <module 'conftest' from 'C:\\Users\\TAL SHAUL\\Documents\\Validation-Core-main\\conftest.py'> has no attribute 'SCREENSHOTS_DIR'
- `tests.unit.test_report_descriptions::test_every_test_docstring_has_four_sections`: failed. AssertionError: docstrings missing a section:
- `tests.sanity.authorities_status_dashboard.test_screen1_sanity::test_authorities_screen1_matches_golden`: failed. core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._open_sandbox_dropdown: read for field=<Locator frame=<Frame name=visual-sandbox url='https://app.powerbi.com/13.0.28523.560/cvSandboxPack.cshtml?locale=he-IL&pbiglobals=1#112f5a26-640a-4159-a637-133146c4f399'> selector='div.ssCombo >> nth=1 >> input >> nth=0'>, frame=<Frame name=visual-sandbox url='https://app.powerbi.com/13.0.28523.560/cvSandboxPack.cshtml?locale=he-IL&pbiglobals=1#112f5a26-640a-4159-a637-133146c4f399'>: TimeoutError: Locator.wait_for: Timeout 5000ms exceeded.
- `tests.sanity.authorities_status_dashboard.test_screen2_sanity::test_authorities_screen2_matches_golden`: failed. core.errors.ReadError: AuthoritiesStatusPage._scroll_date_list: read for delta=480: TimeoutError: Frame.wait_for_function: Timeout 800ms exceeded.
- `tests.sanity.authorities_status_dashboard.test_screen3_sanity::test_authorities_screen3_matches_golden`: failed. core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_show_table_in_any_frame: read for self._report_frame().get_by_text(pattern).filter(visible=True).first: TimeoutError: Locator.wait_for: Timeout 800ms exceeded.
- `tests.sanity.authorities_status_dashboard.test_screen4_sanity::test_authorities_screen4_matches_golden`: failed. core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['תמונת מצב מעמ"ל', 'תמונת מצב מעמ״ל']: Error: Locator.inner_text: Error: Node is not an HTMLElement
- `tests.sanity.authorities_status_dashboard.test_screen5_sanity::test_authorities_screen5_matches_golden`: failed. core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['הזנות יקל"ר מלאות לייצוא', 'הזנות יקל״ר מלאות לייצוא']: Error: Locator.inner_text: Error: Node is not an HTMLElement
- `tests.sanity.authorities_status_dashboard.test_screen6_sanity::test_authorities_screen6_matches_golden`: failed. core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['התייצבות יקל"ר', 'התייצבות יקל״ר']: Error: Locator.inner_text: Error: Node is not an HTMLElement
- `tests.sanity.authorities_status_dashboard.test_screen7_sanity::test_authorities_screen7_matches_golden`: failed. core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['פתיחת מוסדות חינוך']: Error: Locator.inner_text: Error: Node is not an HTMLElement

## common

Command: `python -m pytest tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard tests/ui/fleet_dashboard`

Exit code: 1. Results: 8 failed, 314 passed. Total: 322.

Fleet UI: 1 failed, 10 passed.

- Difference: `tests.ui.fleet_dashboard.test_dashboard_filters::test_cross_category_filter_aggregation`: passed → failed.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen1_sanity::test_authorities_screen1_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._open_sandbox_dropdown: read for field=<Locator frame=<Frame name=visual-sandbox url='https://app.powerbi.com/13.0.28523.560/cvSandboxPack.cshtml?locale=he-IL&pbiglobals=1#c

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen2_sanity::test_authorities_screen2_matches_golden`: core.errors.ReadError: AuthoritiesStatusPage._scroll_date_list: read for delta=480: TimeoutError: Frame.wait_for_function: Timeout 800ms exceeded.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen3_sanity::test_authorities_screen3_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_show_table_in_any_frame: read for self._report_frame().get_by_text(pattern).filter(visible=True).first: TimeoutError: Locator.wait_for: Timeout 800ms exceeded.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen4_sanity::test_authorities_screen4_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['תמונת מצב מעמ״ל', 'תמונת מצב מעמ"ל']: Error: Locator.inner_text: Error: Node is not an HTMLElement

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen5_sanity::test_authorities_screen5_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['הזנות יקל"ר מלאות לייצוא', 'הזנות יקל״ר מלאות לייצוא']: Error: Locator.inner_text: Error: Node is not an HTMLElement

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen6_sanity::test_authorities_screen6_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['התייצבות יקל״ר', 'התייצבות יקל"ר']: Error: Locator.inner_text: Error: Node is not an HTMLElement

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen7_sanity::test_authorities_screen7_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['פתיחת מוסדות חינוך']: Error: Locator.inner_text: Error: Node is not an HTMLElement

Fleet rerun: `python -m pytest tests/ui/fleet_dashboard` — 11 passed. The initial fleet failure was a 30-second click timeout in the separate fleet dashboard, which does not import the Authorities Status modules. The rerun passed without code changes.

Static comparison: all 406 original definitions are present once in their expected locations; only documented helper renames and JavaScript extraction changed their contents.

## screen1

Command: `python -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/sanity/authorities_status_dashboard/test_screen6_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`

Exit code: 1. Results: 7 failed, 315 passed. Total: 322.

Fleet UI: 11 passed.

All executed tests match their individual baseline results.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen1_sanity::test_authorities_screen1_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._open_sandbox_dropdown: read for field=<Locator frame=<Frame name=visual-sandbox url='https://app.powerbi.com/13.0.28523.560/cvSandboxPack.cshtml?locale=he-IL&pbiglobals=1#8

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen2_sanity::test_authorities_screen2_matches_golden`: core.errors.ReadError: AuthoritiesStatusPage._scroll_date_list: read for delta=480: TimeoutError: Frame.wait_for_function: Timeout 800ms exceeded.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen3_sanity::test_authorities_screen3_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_show_table_in_any_frame: read for self._report_frame().get_by_text(pattern).filter(visible=True).first: TimeoutError: Locator.wait_for: Timeout 800ms exceeded.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen4_sanity::test_authorities_screen4_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['תמונת מצב מעמ״ל', 'תמונת מצב מעמ"ל']: Error: Locator.inner_text: Error: Node is not an HTMLElement

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen5_sanity::test_authorities_screen5_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['הזנות יקל"ר מלאות לייצוא', 'הזנות יקל״ר מלאות לייצוא']: Error: Locator.inner_text: Error: Node is not an HTMLElement

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen6_sanity::test_authorities_screen6_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['התייצבות יקל״ר', 'התייצבות יקל"ר']: Error: Locator.inner_text: Error: Node is not an HTMLElement

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen7_sanity::test_authorities_screen7_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['פתיחת מוסדות חינוך']: Error: Locator.inner_text: Error: Node is not an HTMLElement

## screen2

Command: `python -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`

Exit code: 1. Results: 2 failed, 314 passed. Total: 316.

Fleet UI: 1 failed, 10 passed.

- Difference: `tests.ui.fleet_dashboard.test_dashboard_smoke::test_dashboard_loads_within_sla`: passed → failed.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen2_sanity::test_authorities_screen2_matches_golden`: core.errors.ReadError: AuthoritiesStatusPage._scroll_date_list: read for delta=480: TimeoutError: Frame.wait_for_function: Timeout 800ms exceeded.

### Shared behavior review after Screen 2 (T018)

Each definition in `common.py`, `screen1.py`, and `screen2.py` exists once, and no two functions have identical bodies. Screen 1 uses 24 shared definitions and Screen 2 uses 27, including filtering, date reading, and text normalization in `common.py`. Both screen modules import only public names from `common.py`. The existing common references to Screen 1's `_screen_1_settle` are documented in `method-mapping.md`.

Fleet rerun after Screen 2: `python -m pytest tests/ui/fleet_dashboard` — 11 passed. The initial failure was a fleet dashboard load taking 56,555 ms against a 30,000 ms SLA. The fleet dashboard is independent of the Authorities Status modules, and the full rerun passed without code changes.

## screen3

Command: `python -m pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`

Exit code: 1. Results: 1 failed, 315 passed. Total: 316.

Fleet UI: 11 passed.

All executed tests match their individual baseline results.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen3_sanity::test_authorities_screen3_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_show_table_in_any_frame: read for self._report_frame().get_by_text(pattern).filter(visible=True).first: TimeoutError: Locator.wait_for: Timeout 800ms exceeded.

## screen4

Command: `python -m pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/sanity/authorities_status_dashboard/test_screen6_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`

Exit code: 1. Results: 1 failed, 318 passed. Total: 319.

Fleet UI: 11 passed.

- Difference: `tests.sanity.authorities_status_dashboard.test_screen4_sanity::test_authorities_screen4_matches_golden`: failed → passed.
- Difference: `tests.sanity.authorities_status_dashboard.test_screen5_sanity::test_authorities_screen5_matches_golden`: failed → passed.
- Difference: `tests.sanity.authorities_status_dashboard.test_screen6_sanity::test_authorities_screen6_matches_golden`: failed → passed.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen7_sanity::test_authorities_screen7_matches_golden`: AssertionError: 'רשויות שבהן הוחמרו הנחיות פקער' was not visible (near='רשויות\n\nפתיחת מוסדות חינוך\n\nמוסדות חינוך\n100.0%\n\nסה"כ                          מוסדות חינו')

Explanation of differences: Screens 4, 5, and 6 passed in this run after failing at baseline because the live portal navigation control could not be read. Screen 7 still failed, now at a later read because a section was not visible. The static comparison found no changes to the moved definitions beyond the documented renames and JavaScript extraction. No unit-test patches needed redirection for Screen 4.

## screen5

Command: `python -m pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/sanity/authorities_status_dashboard/test_screen6_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`

Exit code: 1. Results: 1 failed, 318 passed. Total: 319.

Fleet UI: 11 passed.

- Difference: `tests.sanity.authorities_status_dashboard.test_screen4_sanity::test_authorities_screen4_matches_golden`: failed → passed.
- Difference: `tests.sanity.authorities_status_dashboard.test_screen5_sanity::test_authorities_screen5_matches_golden`: failed → passed.
- Difference: `tests.sanity.authorities_status_dashboard.test_screen6_sanity::test_authorities_screen6_matches_golden`: failed → passed.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen7_sanity::test_authorities_screen7_matches_golden`: AssertionError: 'רשויות שבהן הוחמרו הנחיות פקער' was not visible (near='רשויות\n\nפתיחת מוסדות חינוך\n\nמוסדות חינוך\n100.0%\n\nסה"כ                          מוסדות חינו')

Explanation of differences: Screens 4, 5, and 6 again passed, whereas their baseline runs failed on live portal navigation. Screen 7 remained failed. No unit-test patches needed redirection for Screen 5.

## screen6

Command: `python -m pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/sanity/authorities_status_dashboard/test_screen6_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`

Exit code: 1. Results: 1 failed, 318 passed. Total: 319.

Fleet UI: 11 passed.

- Difference: `tests.sanity.authorities_status_dashboard.test_screen4_sanity::test_authorities_screen4_matches_golden`: failed → passed.
- Difference: `tests.sanity.authorities_status_dashboard.test_screen5_sanity::test_authorities_screen5_matches_golden`: failed → passed.
- Difference: `tests.sanity.authorities_status_dashboard.test_screen6_sanity::test_authorities_screen6_matches_golden`: failed → passed.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen7_sanity::test_authorities_screen7_matches_golden`: AssertionError: 'רשויות שבהן הוחמרו הנחיות פקער' was not visible (near='רשויות\n\nפתיחת מוסדות חינוך\n\nמוסדות חינוך\n100.0%\n\nסה"כ                          מוסדות חינו')

Explanation of differences: Screens 4, 5, and 6 again passed, whereas their baseline runs failed on live portal navigation. Screen 7 remained failed. No unit-test patches needed redirection for Screen 6.

## screen7

Command: `python -m pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py tests/sanity/authorities_status_dashboard/test_screen5_sanity.py tests/sanity/authorities_status_dashboard/test_screen6_sanity.py tests/sanity/authorities_status_dashboard/test_screen7_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/ui/fleet_dashboard`

Exit code: 1. Results: 1 failed, 318 passed. Total: 319.

Fleet UI: 11 passed.

- Difference: `tests.sanity.authorities_status_dashboard.test_screen4_sanity::test_authorities_screen4_matches_golden`: failed → passed.
- Difference: `tests.sanity.authorities_status_dashboard.test_screen5_sanity::test_authorities_screen5_matches_golden`: failed → passed.
- Difference: `tests.sanity.authorities_status_dashboard.test_screen6_sanity::test_authorities_screen6_matches_golden`: failed → passed.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen7_sanity::test_authorities_screen7_matches_golden`: AssertionError: 'רשויות שבהן הוחמרו הנחיות פקער' was not visible (near='רשויות\n\nפתיחת מוסדות חינוך\n\nמוסדות חינוך\n100.0%\n\nסה"כ                          מוסדות חינו')

Explanation of differences: Screens 4, 5, and 6 again passed, whereas their baseline runs failed on live portal navigation. Screen 7 remained failed. No unit-test patches needed redirection for Screen 7.

## Final compatibility review (T033–T037)

- `pages/authorities_status/page.py` is a 24-line facade inheriting from the seven screen classes. The original import path still works, and the facade inherits from `ReportShell`.
- All 365 method names, signatures, and defaults match the baseline, as does `DASHBOARD_SEARCH_TERM`. A newly constructed facade has the same instance state as the original class, and all screens operate on that single instance.
- All 406 original definitions exist once in their mapped modules. Comparing the syntax trees with the saved baseline confirmed that only the documented public helper renames and JavaScript replacements changed them. No JavaScript spanning five or more lines remains embedded.
- All 73 extracted JavaScript occurrences match the original decoded strings across 72 files. `_back_control_script` returns identical output for all four combinations of `present` and `point`.
- Changes to `tests/unit/test_page_reader_errors.py` and `tests/unit/test_shared_powerbi_actions.py` only redirect patches to the modules that execute the moved code. Assertions and scenarios are unchanged.
- File hashes confirm that `tests/sanity/authorities_status_dashboard/`, `tests/ui/authorities_status_dashboard/`, and `data/reshuyot/db_sanity.yaml` are unchanged from the baseline. No tests or validation checks were added.

## final

Command: `python -m pytest tests/unit tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard tests/ui/fleet_dashboard`

Exit code: 1. Results: 10 failed, 473 passed. Total: 483.

Fleet UI: 11 passed.

All executed tests match their individual baseline results.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen1_sanity::test_authorities_screen1_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._open_sandbox_dropdown: read for field=<Locator frame=<Frame name=visual-sandbox url='https://app.powerbi.com/13.0.28523.560/cvSandboxPack.cshtml?locale=he-IL&pbiglobals=1#5

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen2_sanity::test_authorities_screen2_matches_golden`: core.errors.ReadError: AuthoritiesStatusPage._scroll_date_list: read for delta=480: TimeoutError: Frame.wait_for_function: Timeout 800ms exceeded.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen3_sanity::test_authorities_screen3_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_show_table_in_any_frame: read for self._report_frame().get_by_text(pattern).filter(visible=True).first: TimeoutError: Locator.wait_for: Timeout 800ms exceeded.

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen4_sanity::test_authorities_screen4_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['תמונת מצב מעמ"ל', 'תמונת מצב מעמ״ל']: Error: Locator.inner_text: Error: Node is not an HTMLElement

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen5_sanity::test_authorities_screen5_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['הזנות יקל״ר מלאות לייצוא', 'הזנות יקל"ר מלאות לייצוא']: Error: Locator.inner_text: Error: Node is not an HTMLElement

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen6_sanity::test_authorities_screen6_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['התייצבות יקל"ר', 'התייצבות יקל״ר']: Error: Locator.inner_text: Error: Node is not an HTMLElement

- Failure detail `tests.sanity.authorities_status_dashboard.test_screen7_sanity::test_authorities_screen7_matches_golden`: core.errors.LoadTimeoutError: [LOAD_TIMEOUT] AuthoritiesStatusPage._click_page_nav: read for labels=['פתיחת מוסדות חינוך']: Error: Locator.inner_text: Error: Node is not an HTMLElement

### Final regression gates (T038–T040)

- Fleet smoke tests, included in the final regression command as specified in `quickstart.md`: 11 of 11 passed.
- All 36 Authorities Status tests in `tests/unit/test_page_reader_errors.py` passed. Failed reads continue to raise failures and do not become empty values or skips.
- The ten final failures are the same individual tests that failed before the split: three unrelated unit tests and seven live Authorities Status sanity tests. The live tests failed at the same reading operations as in the baseline.

## Final structure and scope review (T044–T045)

- Imports are acyclic: `page.py` imports the seven screen modules, each screen imports `common.py`, and `common.py` imports no other Authorities Status module. All cross-module imports use public names.
- Every original definition exists once. No two functions have identical bodies. Screens 3 and 6 load the same shared `js/common/clear_attribute_marks.js` file.
- All references from `common.py` to screen-specific methods match the documented dependencies in `method-mapping.md`.
- Comparison with the workspace hashes saved before migration shows that this feature changed only `pages/authorities_status/`, the two permitted unit-test files, the three documentation files, and this feature's specification files. `core/` and other dashboards are unchanged. Separate concurrent work created `specs/087-improve-project-navigation/` and changed `.cursor/rules/specify-rules.mdc` and `.specify/feature.json`.

Representative screen-specific changes reviewed:

| Screen | Representative change | Location |
| --- | --- | --- |
| 1 | Change how a filter is selected | `screen1.py`: `select_screen_1_filter` |
| 2 | Change how a filter is selected | `screen2.py`: `select_screen_2_filter` |
| 3 | Change how a filter is selected | `screen3.py`: `select_screen_3_filter` |
| 4 | Change how numerator and denominator values are read | `screen4.py`: `_fill_fraction` |
| 5 | Change which bookmark is kept open for the task filter | `screen5.py`: `_ensure_targets_page` |
| 6 | Change how attendance role cards are read | `screen6.py`: `_read_roles` |
| 7 | Change how a titled section is read | `screen7.py`: `_read_section` |

Each location was found directly from the screen module during this review. Each implementation exists only in its own screen module, so changing that screen-specific behavior requires editing only that module. Screens 4–7 are reached through the documented common dispatcher.

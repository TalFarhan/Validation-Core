# Verification: Unify Text Normalization and YAML Sanity Comparison

## T001–T002: Setup and Collection

- Branch: `083-unify-sanity-comparison`.
- Pre-existing uncommitted paths are recorded in `result/083-baseline/initial-status.txt`. The indentation changes in `pages/mass_events/page.py` and `pages/maya_system/page.py` are unrelated and preserved.
- `.\venv\Scripts\python.exe -m pytest --collect-only -q` exited with code 2. `tests/sanity/rescue_capabilities_dashboard/conftest.py` defines `pytest_plugins`, which pytest rejects in a non-top-level conftest when the directory is collected as part of the full suite.
- Collection succeeded in two separate runs:
  - `.\venv\Scripts\python.exe -m pytest --ignore=tests/sanity/rescue_capabilities_dashboard --collect-only -o addopts= -q`: 336 tests.
  - `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard --collect-only -o addopts= -q`: 6 tests.
- The 342 collected node IDs are saved in `result/083-baseline/collected.txt`. No code or test was changed to collect them.

## T003–T005: Baseline and Original Source

- `result/runs/20261226_232520`: `.\venv\Scripts\python.exe -m pytest --ignore=tests/sanity/rescue_capabilities_dashboard`
- `result/runs/20261227_081534`: `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard`
- Saved to `baseline.json`. All 342 collected node IDs have exactly one result: 266 passed, 13 failed, 7 skipped, and 56 errors.
- All four Hosen sanity tests errored during setup because the portal hostname could not be resolved (`net::ERR_NAME_NOT_RESOLVED`).
- Concurrent work for `specs/084-fail-page-reader-errors` began changing the workspace around 07:47 on 2026-12-27. Later results, including the separate rescue run, may reflect those changes.
- The original Python source from `core/`, `pages/`, `tests/`, `db/`, and `reports/` (161 files), including uncommitted changes, is preserved in `result/083-original/`.

## T006–T010: Difference Inventory, Offline Cases, and Normalization Move

Work continued on `087-improve-project-navigation`. The behavioral differences were rechecked and supplemented. `tests/unit/data/sanity_comparison_cases.json` contains 1,993 outcomes captured from `result/083-original/` for all nine YAML dashboards and the shared normalization functions.

- T008–T009, before moving normalization: `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py -o addopts= -q --tb=short`
  - Run: `result/runs/20261227_124446`. 31 passed: 9 existing engine tests and 22 new replay tests. All existing engine tests match the baseline.
- T010: Moved normalization to `core/text.py`; `tests/helpers/sanity_yaml/normalize.py` re-exports the same objects.

## T011: Verify Normalization Move

- `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py -o addopts= -q --tb=short`
  - Run: `result/runs/20261227_124455`. 32 passed. All 9 existing engine tests match the baseline. The new identity test confirms that the old and new modules export identical objects.
- `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard -o addopts= -q --tb=short`
  - Run: `result/runs/20261227_124459`. 6 passed.

| Test | Baseline | Current | Explanation |
|---|---|---|---|
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-tabs-saar]` | failed | passed | Feature 084 fixed an intercepted tab click before this migration. Already passed in `result/runs/20261227_082626`; see `specs/084-fail-page-reader-errors/findings.md`. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py::test_rescue_screen_matches_golden[screen_1_national_status-graph_1_2026]` | failed | passed | Feature 084 fixed reading a multiline graph label before this migration. Already passed in `result/runs/20261227_082626`; see `specs/084-fail-page-reader-errors/findings.md`. |

The other four rescue tests match the baseline.

## T012–T023: Configurable Normalization and Hosen Pilot

- T012–T013: `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py -o addopts= -q --tb=short`
  - Run: `result/runs/20261227_124800`. 40 passed. Existing engine tests match the baseline.
- T014–T023: Same command after migrating all four Hosen screens and the Hosen page.
  - Run: `result/runs/20261227_124848`. 53 passed. Existing engine tests match the baseline.
  - All 1,993 captured cases match the original outcomes, including exception types. All 449 captured Hosen comparison failures also produce the original error messages.
- Additional regression check: `.\venv\Scripts\python.exe -m pytest tests/unit -o addopts= -q --tb=line -p no:cacheprovider`
  - Run: `result/runs/20261227_124905`. 521 passed, 3 failed.
  - `tests/unit/test_public_inquiries_grid_wait.py::test_source_evaluates_the_locator` changed from failed in the baseline to passed. It already passed before this migration, for example in `result/runs/20261227_123355`.
  - The three failures existed before this migration: `tests/unit/test_failure_screenshot.py::test_call_failure_attaches_html_and_screenshot`, `tests/unit/test_failure_screenshot.py::test_reportportal_error_does_not_fail_screenshot` (missing `SCREENSHOTS_DIR`), and `tests/unit/test_report_descriptions.py::test_every_test_docstring_has_four_sections` (existing tests lack required docstring sections).

## T024: Live Hosen and Rescue Verification

- `.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard tests/ui/hosen_status_dashboard -o addopts= -q --tb=short`
  - Run: `result/runs/20261227_124923`. 3 passed, 2 failed.
- Reruns of Hosen screen 3 and screen 4: `result/runs/20261227_130410` (both failed).
- Additional screen 4 reruns: `result/runs/20261227_132050`, `result/runs/20261227_132326`, `result/runs/20261227_134814`, `result/runs/20261227_135607`, and the isolated copy `result/stage3/previous/result/runs/20261227_132839`. All failed.
- Diagnostic runs: `result/runs/20261227_133003` stalled and was stopped; `result/runs/20261227_134524` recorded the detached-frame failure.
- Pre-migration commit `d46914f`, isolated copy:
  - `result/stage3/previous/result/runs/20261227_130616`: screen 3 failed with the same error; screen 4 passed.
  - `result/stage3/previous/result/runs/20261227_132426`: screen 4 passed.
  - `result/stage3/previous/result/runs/20261227_134212`: screen 4 passed.
  - `result/stage3/previous/result/runs/20261227_134716`: screen 4 failed with the same detached-frame error without diagnostic instrumentation.
- Original snapshot `result/083-original/`, isolated copy: `result/stage3/original/result/runs/20261227_131026`: screen 3 passed.

| Test | Baseline | Current | Explanation |
|---|---|---|---|
| `tests/sanity/hosen_status_dashboard/test_screen1_sanity.py::test_hosen_screen1_matches_golden` | error | passed | Baseline setup failed because the portal hostname could not be resolved. |
| `tests/sanity/hosen_status_dashboard/test_screen2_sanity.py::test_hosen_screen2_matches_golden` | error | passed | Baseline setup failed because the portal hostname could not be resolved. |
| `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py::test_hosen_screen3_matches_golden` | error | failed | `HosenStatusPage._sandbox_text` fails when a frame element belongs to a different document. The pre-migration commit fails identically. The original snapshot skipped such frames and passed. This regression predates feature 083 and remains open. |
| `tests/sanity/hosen_status_dashboard/test_screen4_sanity.py::test_hosen_screen4_matches_golden` | error | failed | `HosenStatusPage._visible_named_option` fails when it encounters a detached frame. One rerun also timed out reading a navigation button. The pre-migration commit passed three times and later failed with the same detached-frame error. The original snapshot returned no option when counting options raised an error. This is an intermittent browser-read failure that predates feature 083. The migrated screen 4 did not complete a live run; its comparison behavior is verified by offline replay. |
| `tests/ui/hosen_status_dashboard/test_dashboard_smoke.py::test_dashboard_updated_within_24_hours` | passed | passed | No change. |

- `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard -o addopts= -q --tb=short`
  - Run: `result/runs/20261227_134912`. 6 passed. The same two rescue tests listed under T011 changed from failed to passed because of the earlier feature 084 fixes.

## T025: Fleet UI Verification

- `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -o addopts= -q --tb=short`
  - Run: `result/runs/20261227_135159`. 11 passed, including all fleet smoke tests. Every result matches the baseline.

## T026: Pilot Review

- Removed from Hosen tests: duplicate YAML loading, `_BIDI_MARKS`, `_plain`, `_fold_quotes`, `_lookup`, `_has_data`, `_empty`, `_row_key`, `assert_value`, `_assert_rows`, and `_assert_tree`.
- Removed from `pages/hosen_status/page.py`: `_BIDI`, `_plain`, and `_fold_quotes`. All callers use `core.text.normalize_text`. An AST comparison confirmed that the remaining page definitions are equivalent after mapping the new normalization calls back to the old helpers.
- Preserved: screen 1 trim-only text and exact numeric parsing; screens 2–4 display-text comparison and empty-cell checks for null; screen-specific quote folding and row identities; last duplicate row; Hosen page folding of Hebrew quotes and curly double quotes.
- New cross-module imports use public names. The replay test accesses remaining private helpers only for dashboards that have not yet been migrated.
- `core/text.py` imports only the standard library and contains no dashboard-specific knowledge.
- Test names, navigation, visibility checks, skip conditions, YAML reference data, and `baseline.json` are unchanged. No new fallback or skip was added.

## Pilot Review

The user approved the Hosen pilot on 2026-12-27 and instructed to start Stage 4 (features 084 and 085). No later dashboard has been migrated.

## T028–T078: Remaining Migration (offline only)

Completed on 2026-12-30. The user explicitly prohibited live tests, so the live runs in the verification tasks and T076 were not performed. T076 remains open.

- Migrated authorities status, Marsal, credit consumption, public inquiries, fleet, alerts analysis, status picture, rescue capabilities, the shared readers, and `db_parity_engine`. Mass events, added after this plan, was migrated as well.
- All 1,993 captured cases in `tests/unit/data/sanity_comparison_cases.json` replay with their original outcomes.
- A one-off differential run against commit `3091602` compared more than 85,000 generated normalization and comparison inputs, 83 browser scripts, and the sanity test bodies driven by fake pages. No differences remained.
- Fleet chart comparison keeps its current behavior: any missing golden label fails.
- Mass events domain rules (derived totals, date windows, legend and filter containment) remain in its suite. Its value and row comparison moved to the shared engine.
- Failure messages for custom rules now use the shared `path: ui=... golden=...` format. Exception types are unchanged.

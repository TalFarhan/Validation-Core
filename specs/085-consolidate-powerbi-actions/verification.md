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


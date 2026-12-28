# Verification: Improve Project Navigation

## Initial state

- Date: 2026-12-28
- Branch: `087-improve-project-navigation`
- Commit: `967239e`
- Git status after the Stage 4 commit: clean.
- Root `conftest.py`: 660 lines. The final limit is 330 lines.

## Test baseline

The combined Stage 4 results for commit `967239e` are the baseline for this feature. Individual results are in [baseline.json](baseline.json), and the aggregate JUnit report is in `result/087-navigation/baseline.xml`.

| Result | Count |
| --- | ---: |
| Passed | 726 |
| Failed | 9 |
| Error | 4 |
| Skipped | 4 |
| Total | 743 |

The baseline covers all offline and live suites. Suites ran sequentially. Alerts Analysis sanity and UI tests ran in separate browser sessions, and `tests/sanity/rescue_capabilities_dashboard/` ran separately. Five findings remain open in [findings.md](findings.md).

## Mapping review

The proposed mapping was compared with commit `967239e` before approval:

- Every source path exists, and every `git mv` and `git rm` source is tracked.
- No two sources share a destination. The only occupied destination is `pages/credit_consumption/page.py`, which is the documented re-export removal.
- `pages/status_picture/__init__.py` and `tests/sanity/status_picture_dashboard/__init__.py` are empty.
- All 12 split test functions exist.
- Files added since planning remain in place and were added to the unchanged list.
- `db/clients/alerts.py` was proposed as `db/clients/alerts_analysis.py` to satisfy FR-001.

No project files have been renamed or moved.

## Fleet regression gate risk

`tests/e2e/test_chart_tooltips.py::test_chart_tooltip_appears_on_hover[unit]` fails in the baseline. The mapping moves this test to `tests/ui/fleet/test_chart_tooltips_ui.py`, so the 100% pass requirement for `tests/ui/fleet/` in T048 and T071 cannot be met while that failure remains. Three other transferred fleet tests are skipped in the baseline.

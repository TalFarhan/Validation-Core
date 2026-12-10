# Implementation Plan: ReportPortal Test Descriptions and Step Logs

**Branch**: `054-authorities-screen2-sanity` (git checkout stays; spec directory `057-rp-test-descriptions`) | **Date**: 2026-12-06 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/057-rp-test-descriptions/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/056-screen2-yaml-coverage`, which
already has a plan for a different slice. This command's input is a new slice,
so planning created `specs/057-rp-test-descriptions/` and repointed
`feature.json` here. `specs/056-screen2-yaml-coverage/` is not edited. Planning
does not switch the git checkout.

## Summary

Make every ReportPortal test item self-explanatory, without touching what the
test asserts.

The Description field is already the pytest docstring. `pytest-reportportal`
5.6.11 copies `obj.__doc__` through `trim_docstring` in
`_get_item_description`. Today 129 of 201 `test_*` functions have a one-line
docstring and 72 have none. Replace those with four short sections:
`Objective`, `Preconditions / Active Filters`, `Test Steps`, `Expected Result`.

ALL LOGS does not yet list phases. `TestRunReport` accumulates rows, and the
root `conftest.py` forwards only a timing line plus a `validation-steps.csv`
attachment at teardown. Add a `validation_step` context manager on that same
report. Entering a step appends one CSV row whose action is the phase sentence
and, when `--reportportal` is on, emits that sentence once via the existing
`rp_logger` bridge. The wrapper re-raises. `assert` and `pytest.fail` mark the
row `נכשל`. `pytest.skip` does not. Test modules never import
`reportportal_client`. Nested RP step items are not used.

Implementation order is the user's order: `tests/e2e/test_chart_drilldown.py`,
then `tests/sanity/`, then the rest of `tests/e2e/` and `tests/ui/`, then
`tests/unit/`. An offline AST audit is the gate that all 201 functions carry
the four labels. Fleet smoke without the flag stays the constitution gate.

## Technical Context

**Language/Version**: Python 3.11. Edits are the test suite, `reports/test_run_report.py`, and the root `conftest.py`.

**Primary Dependencies**: `pytest`, `pytest-reportportal` 5.6.11 (already pinned as `pytest-reportportal>=5.4`). No new dependency. The step bridge uses the stdlib `contextmanager` and the existing `logging` logger `rp_logger`.

**Storage**: N/A for a new store. Steps append in-memory `ReportRow`s and are flushed by the existing run book to `result/runs/<stamp>/run.csv` and to the per-test CSV attachment. ReportPortal remains a live sink.

**Testing**:
- Offline: a unit test walks `tests/**/test_*.py` with `ast` and fails if any `test_*` docstring lacks the four labels. A second unit test checks `validation_step` row shape, re-raise, fail marking, and skip marking, with the RP listener stubbed.
- Disabled parity: `pytest tests/ui/fleet_dashboard/ -q` (no `--reportportal`) at 100%.
- Enabled spot check (stack from feature 008, `RP_API_KEY` set): one function from `tests/e2e/test_chart_drilldown.py` and one from `tests/sanity/authorities_status_dashboard/` or `tests/sanity/hosen_status_dashboard/` with `--reportportal`.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal. ReportPortal UI at `http://127.0.0.1:8080` from `docker-compose.reportportal.yml`. The offline audit does not need the portal or the stack.

**Project Type**: Internal validation framework. The change is test documentation plus the existing run-report / ReportPortal bridge.

**Performance Goals**: N/A. One extra CSV row and, when the flag is on, one INFO log per phase. No new waits.

**Constraints**:

- Do not change assertion expressions, expected values, selectors, waits, golden YAML, SQL, or page-object methods.
- Do not edit `core/`, `pages/`, `db/`, or suite `conftest.py` files.
- Do not edit `pytest.ini` values. Description needs no new ini key.
- Do not call `reportportal_client` from `tests/` or from `reports/`. The only new RP call is `rp_logger.info` inside the root `conftest.py`, gated by `_reportportal_enabled`, exceptions swallowed.
- Do not use `reportportal_client.steps.step`. That API creates nested items and is a different UI surface from ALL LOGS.
- Preserve the teardown timing line and the `validation-steps.csv` attachment. Do not re-log every CSV row at teardown.
- English section labels and English step sentences. Hebrew only as quoted tokens the test already uses. English-only comments in new code.
- `validation_step` must not swallow exceptions. Catch `BaseException` only to mark a product failure, then re-raise. Treat `pytest.skip.Exception` as not failed.
- Do not switch git branches. Do not edit feature 056, 055, or 008 spec documents.
- Wrapping existing statements is allowed. Reordering them is not. Fixture phases are stepped inside the test-module fixture, not by moving code into a page object.

**Scale/Scope**:

| Path | Tests | Docstrings today | Change |
|------|------:|------------------|--------|
| `tests/e2e/test_chart_drilldown.py` | 7 | 7 one-line | First. Structured docstring plus steps around probe, expand, label read, and DB compare. `unit_chart_ready` steps its own phases. |
| `tests/sanity/**` (9 files) | 50 | 50 one-line | Second. One docstring per test. Steps around apply filters, idle wait, UI read, and golden/DB compare. Private helpers stay as they are. |
| `tests/e2e/` other 7 files | 38 | 38 one-line | Third. Same wrapper. Existing `get_current_report()` / `log_assertion` calls stay. |
| `tests/ui/**` (16 files) | 30 | 30 one-line | Third. Smoke tests usually have one phase. |
| `tests/unit/**` (13 files) | 76 | 72 missing, 4 one-line | Last. Four-section docstring. One step when the body is a single action. |
| `reports/test_run_report.py` | — | — | Add `log_step`, fail marking, and `validation_step`. No RP import. |
| `conftest.py` (repo root) | — | — | Register one listener that INFO-logs the step sentence when RP is on. |
| `tests/unit/test_run_report_timing.py` and a new audit module | — | — | Contract tests for the wrapper and the four labels. |
| `core/`, `pages/`, `db/`, `pytest.ini`, golden YAML | — | — | None. |

201 `test_*` functions, 46 files. None of the docstrings are structured today.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. No Layer 0 or Layer 2 change. The bridge stays in the root `conftest.py`, which already owns run-report fixtures.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. The new helper takes a sentence string and does not embed dashboard labels, locators, or SQL. Hebrew tokens stay inside test docstrings and step sentences at the call site.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS, with a mandatory gate. Page-object navigation surfaces are not changed. `tests/ui/fleet_dashboard/` is edited only to wrap existing calls and replace docstrings, so `pytest tests/ui/fleet_dashboard/ -q` MUST stay 100% green. Assertion text MUST stay identical.
- **Page object discipline (IV)**: PASS. No new locators. Tests keep calling page objects. The step wrapper does not replace a page-object call.
- **Warehouse as source of truth (V)**: PASS. No SQL is added or edited. UI-vs-DB and UI-vs-golden comparisons keep their current expected values. The step named "query and compare" only labels the existing call.
- **Observability (VI)**: PASS and strengthened. HTML, Hebrew CSV, JUnit XML, screenshots, traces, the timing line, and the CSV attachment all remain. Description and ALL LOGS gain the text the user asked for. A logging failure is swallowed so a dead ReportPortal cannot flip a result.
- **Extract shared behavior only (VII)**: PASS. The wrapper extends `TestRunReport`, which is already the single step collector. No new API under `core/` or `tests/helpers/`.

**Post-design re-check**: PASS. Phase 1 adds no page, SQL, YAML, or `core/` surface. The listener is report-agnostic and registered from `conftest.py`. Nested RP steps were rejected in research, so the design does not pull `reportportal_client` into tests.

## Project Structure

### Documentation (this feature)

```text
specs/057-rp-test-descriptions/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── test-description-and-steps.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
reports/test_run_report.py          # EDIT: log_step, mark failed, validation_step
conftest.py                         # EDIT: one RP listener on step entry
tests/e2e/test_chart_drilldown.py   # EDIT first: docstrings + step wrappers
tests/sanity/**/test_*.py           # EDIT second
tests/e2e/test_*.py                 # EDIT third (except drilldown)
tests/ui/**/test_*.py               # EDIT third
tests/unit/**/test_*.py             # EDIT last, plus the audit and wrapper tests
core/                               # NOT touched
pages/                              # NOT touched
db/                                 # NOT touched
pytest.ini                          # NOT touched
data/**                             # NOT touched
```

**Structure Decision**: Keep step storage on `TestRunReport` and keep the
ReportPortal call in the root `conftest.py` listener. Test modules only import
`validation_step` from `reports.test_run_report`. That preserves feature 008's
rule that test bodies never call the RP client, and it keeps `reports/` free
of a ReportPortal import. Docstring text is the description; the agent already
publishes it.

## Complexity Tracking

No constitution violations require justification.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — docstring path, why log lines rather than nested steps, skip vs fail, scope inventory.
- [data-model.md](./data-model.md) — description sections, step row, listener, exception rules.
- [contracts/test-description-and-steps.md](./contracts/test-description-and-steps.md) — wrapper signature and the four labels.
- [quickstart.md](./quickstart.md) — audit command, fleet smoke, one live ReportPortal spot check.

# Implementation Plan: Unify Text Normalization and YAML Sanity Comparison

**Branch**: `083-unify-sanity-comparison` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Current execution context**: Work continues on `087-improve-project-navigation`, which contains the saved changes from features 084–086 and the authorities status regression fixes. No branch switch is required. Features 084–086 were implemented before this feature's code migration. Keep the original `baseline.json` unchanged. For tests whose baseline result was an error, compare with `result/083-original/`; also record differences against the current pre-migration state so that earlier approved changes are distinguished from regressions introduced here.

**Input**: Feature specification from `specs/083-unify-sanity-comparison/spec.md` and the planning request to move normalization to `core/text.py`, use `sanity_yaml.compare.assert_matches`, record a baseline, list behavioral differences, and stop for review after a Hosen pilot.

## Summary

Record per-test baseline results before any code change, then confirm the behavioral differences between local helpers and the shared engine. Move normalization into `core/text.py` and extend `tests/helpers/sanity_yaml/compare.py::assert_matches` with optional generic rules that preserve each dashboard's existing comparisons. Migrate `hosen_status` as a pilot and stop for user review. After approval, migrate the remaining dashboards one at a time, then consolidate shared readers and perform a final full verification.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: Existing Playwright and PyYAML dependencies; Python standard library. No new packages.

**Storage**: Existing YAML reference files under `data/`, unchanged. Baseline and verification records in this feature directory.

**Testing**: pytest; offline differential unit tests; live Playwright sanity and smoke tests.

**Target Platform**: Windows workstation, PowerShell, Chromium against the Power BI portal.

**Project Type**: Internal dashboard validation framework.

**Performance Goals**: No additional browser operations. Offline normalization and comparison remain linear in the size of the input apart from existing row matching.

**Constraints**:

- First implementation action is recording the baseline.
- List behavioral differences before replacing local helpers.
- Preserve what every test validates and match baseline results per test.
- Stop after the Hosen pilot until the user approves continuation.
- Out of scope: page object splitting, error handling, and renames.
- `core/` contains no dashboard-specific knowledge and does not import tests or pages.
- Use public interfaces across modules.

**Scale/Scope**: Nine YAML-based dashboard suites: Hosen, authorities, Marsal, credit consumption, public inquiries, fleet, alerts analysis, status picture, and rescue capabilities. BiDi definitions also occur in core readers, page objects, and the database parity helper.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Constitution version: 1.4.0.

- **Layered portal**: PASS. Portal navigation and page-object structure remain unchanged.
- **Zero domain leakage**: PASS. `core/text.py` contains generic text operations. Dashboard-specific fields remain in dashboard tests.
- **Test contract**: PASS. Existing public APIs remain available. Fleet smoke tests run when shared readers or navigation-related normalization changes.
- **Extract shared only**: PASS. The user explicitly requests `core/text.py` and a single comparison engine. Add only options required by existing consumers.
- **Warehouse truth**: PASS. Database queries and YAML reference data remain unchanged.
- **Observability**: PASS. Existing HTML, CSV, manifest, screenshot, and trace reporting remains unchanged.
- **Refactoring preserves validation (VIII)**: PASS. Baseline precedes changes; every step compares individual results and records differences.
- **Failed reads (IX, NON-NEGOTIABLE)**: PASS for this change. No new fallback or skip is introduced. Existing error handling and skips are preserved because the user excluded error handling; correcting pre-existing behavior is separate work.
- **Dashboard-agnostic core (X, NON-NEGOTIABLE)**: PASS. Normalization options describe text operations only.
- **Shared logic and public interfaces (XI)**: PASS. One normalization module and one comparison engine; public imports only.
- **Incremental delivery (XII)**: PASS. Each step below has independent verification, with a mandatory pilot review.

## Delivery Steps

| Step | Scope | Depends on | Verification |
|------|-------|------------|--------------|
| 1 | Record the full per-test baseline and preserve original source. No code changes. | None | Every collected test has a saved result in `baseline.json`. |
| 2 | Recheck `behavioral-differences.md` against all dashboards and capture original offline outcomes. | 1 | Every local helper is documented; captured cases cover matching and mismatching inputs. |
| 3 | Move normalization to `core/text.py`, leaving a re-export at the old location. | 2 | Existing engine tests and normalization cases match original outputs; rescue sanity results match baseline. |
| 4 | Extend the shared engine and loader only as needed for Hosen, and migrate Hosen's four sanity tests and its page-object normalization. | 3 | Offline differential tests, Hosen sanity and UI tests, rescue sanity tests, and fleet smoke tests match baseline. |
| 5 | **STOP for review.** Present the pilot diff, removed helpers, preserved differences, and test results. | 4 | Explicit user approval recorded in `verification.md`. No further migration occurs while waiting. |
| 6 | Migrate authorities status, including the existing split page object in `pages/authorities_status/common.py`, `screen1.py`–`screen7.py`, and the extracted JavaScript under `pages/authorities_status/js/`. | 5 | Authorities sanity and UI tests and offline cases match baseline or the documented pre-pilot comparison; the facade and screen module boundaries remain unchanged. |
| 7 | Migrate Marsal, including its page object. | 6 | Marsal sanity and UI tests and offline cases match baseline. |
| 8 | Migrate credit consumption, including its page object. | 7 | Credit sanity and UI tests and offline cases match baseline. |
| 9 | Migrate public inquiries, including its page object. | 8 | Public inquiries sanity and UI tests and offline cases match baseline. |
| 10 | Migrate fleet, including its page object and fleet UI validation normalization. | 9 | Fleet sanity, UI, and affected end-to-end tests match baseline; fleet smoke is 100% green. |
| 11 | Migrate alerts analysis, including duplicate normalization in its page objects. | 10 | Alerts sanity and UI tests and offline cases match baseline. |
| 12 | Migrate status picture, including its page object. | 11 | Status picture sanity and UI tests and offline cases match baseline. |
| 13 | Migrate remaining normalization in rescue capabilities; retain its existing comparison calls. | 12 | Rescue sanity, schema, and UI tests match baseline. |
| 14 | Migrate shared core readers, database parity helper, and any remaining consumers. | 13 | Unit tests, parity tests, and fleet smoke tests match baseline; fleet smoke is 100% green. |
| 15 | Final duplication audit and full regression run. | 14 | Full results match baseline; no duplicate helpers or cross-module private imports remain in the migrated code. |

Before each later dashboard, recheck its entries in `behavioral-differences.md` and capture any missing original offline cases. Add shared options only as that dashboard requires them. If a dashboard is large, such as authorities, split its migration into smaller verified changes while finishing that dashboard before starting another.

## Project Structure

### Documentation (this feature)

```text
specs/083-unify-sanity-comparison/
├── plan.md
├── research.md
├── behavioral-differences.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── normalization.md
│   └── comparison-and-loading.md
├── baseline.json          # Created first during implementation
├── verification.md        # Updated after each implementation step
└── tasks.md               # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/
├── text.py                         # New single normalization module
└── components/                     # chart, kpi, slicer, visual, visual_table
pages/
├── hosen_status/page.py            # Pilot
├── authorities_status/
│   ├── page.py                     # Existing facade; unchanged
│   ├── common.py                   # _BIDI, plain, fold_quotes, _FORMAT_CHARS, load_script
│   ├── screen1.py ... screen7.py   # Existing screen modules importing public common helpers
│   └── js/{common,screen1..screen7}/ # Extracted browser scripts with BiDi patterns
├── marsal/page.py
├── credit_consumption/credit_consumption_page.py
├── public_inquiries/page.py
├── fleet_dashboard/main_dashboard_page.py
├── alerts_analysis/population_page.py
├── status_picture/status_picture_page.py
└── rescue_capabilities/page.py
tests/
├── helpers/
│   ├── sanity_yaml/
│   │   ├── normalize.py            # Re-export from core.text
│   │   ├── compare.py              # Single assert_matches engine
│   │   ├── loader.py               # Shared YAML loading
│   │   └── test_engine.py
│   └── db_parity_engine.py
├── sanity/                         # Nine dashboard suites
├── ui/fleet_dashboard/dashboard_validation.py
└── unit/
    ├── test_sanity_comparison_unification.py
    └── data/sanity_comparison_cases.json
```

**Structure Decision**: Put generic normalization in `core/text.py` so all layers can use it. Keep YAML comparison and loading in the existing generic `tests/helpers/sanity_yaml/` package. Keep dashboard-specific rule values, navigation, and business calculations with each dashboard.

## Implementation Details

1. **Baseline**: Run the full suite and save node IDs and statuses from the run manifest. Keep errors separate from failures. Do not treat an interrupted run as a complete baseline.
2. **Differences**: Use the initial inventory in `behavioral-differences.md`. Before replacing any helper, confirm the inventory and save original offline outcomes.
3. **Normalization**: Move existing functions without changing defaults. Add public configurable normalization for trim-only text, selected quote folding, whitespace folding, and selected BiDi removal.
4. **Comparison**: Add optional keyword-only `rules` to `assert_matches`. The default path remains unchanged. Configure one traversal for ignored fields, nulls, value comparison, mapping keys, and row matching.
5. **Loading**: Add `load_yaml` for reading a complete document with unchanged exceptions. Preserve `load_dashboard` for existing callers.
6. **Cleanup**: Delete replaced local helpers. Update all callers to public shared functions. Retain only dashboard-specific business logic and navigation.
7. **Browser scripts**: Generate BiDi character classes from `core/text.py` and insert them into existing scripts without changing Playwright arguments. For authorities status, replace BiDi character classes in `pages/authorities_status/js/**/*.js` with placeholders and render them through the existing public `load_script` in `pages/authorities_status/common.py`, using the public renderer from `core/text.py`. Preserve each script's distinct character set, including additional zero-width and formatting characters. Migrate `_BIDI`, `plain`, `fold_quotes`, and `_FORMAT_CHARS` in `common.py`, keeping the public names used by `screen1.py`–`screen7.py`. Preserve the facade, module boundaries, inheritance, and the explicit read failures introduced by features 084–086 and their regression fixes.
8. **Review**: After step 4, end the implementation turn and request review. Apply any requested pilot changes and reverify before continuing.

## Rollback

Each dashboard migration is independently reversible. Restore only the files changed in the failed step, retaining the original baseline. If a shared change causes a regression, restore that shared change and the dependent dashboard changes together. Do not overwrite unrelated working-tree changes.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Additional shared module `core/text.py`, beyond the layers enumerated by the constitution | The user explicitly requires normalization in `core/text.py`, accessible to pages, core, and tests. | Keeping normalization only under `tests/helpers/` would make core and pages depend on tests. |
| Optional compatibility rules in the comparison engine | Existing dashboards compare different fields and use different numeric, text, and row-matching rules. | Using current defaults for every dashboard would change validation, including ignoring Hosen titles that are currently checked. |

## Post-Design Constitution Check

- **I, II, X**: PASS. The contracts keep `core/text.py` independent and generic. Dashboard tests supply their own fields and rule values.
- **III, VIII**: PASS. Default comparison behavior is unchanged; custom rules preserve local behavior. Baseline and differential checks gate every step.
- **IV**: PASS. This feature preserves the current page-object structure, including the existing authorities status split, and tests continue to use page objects.
- **V, VI**: PASS. No changes to warehouse access, reference data, or reporting.
- **VII**: PASS. Shared helpers are generic. Fleet-specific integrity checks remain in the fleet suite.
- **IX**: PASS. The migration introduces no hidden read failures. Pre-existing error handling remains unchanged under the user's explicit scope exclusion.
- **XI**: PASS. All new cross-module imports use public names. The compatibility module only re-exports existing public functions.
- **XII**: PASS. The delivery sequence is incremental and stops after the Hosen pilot for review.

No unresolved clarification or unjustified constitution violation remains.

# Research: Unify Text Normalization and YAML Sanity Comparison

## R1. Location of normalization

- **Decision**: Move the implementation from `tests/helpers/sanity_yaml/normalize.py` to `core/text.py`, as requested. `core/text.py` imports only the Python standard library.
- **Rationale**: Pages, core readers, and tests can all import it. `core/__init__.py` already describes `core` as containing shared non-domain code.
- **Compatibility**: Keep `tests/helpers/sanity_yaml/normalize.py` as a re-export of the same public objects, because renaming is out of scope. It contains no implementation. New and migrated code imports `core.text` directly.
- **Alternatives considered**: Importing test helpers from pages reverses the dependency direction. Deleting the old module would remove an existing import path.

## R2. Single comparison engine

- **Decision**: Extend `tests.helpers.sanity_yaml.compare.assert_matches` with an optional keyword-only `rules` argument. A frozen `ComparisonRules` object describes generic traversal, value, and row-matching behavior. Omitting it preserves the current engine exactly.
- **Rationale**: Directly switching local tests to the default engine would change validation. For example, the default engine ignores `title`, while Hosen screens 2–4 explicitly verify titles.
- **Alternatives considered**: Adopting default behavior everywhere violates baseline preservation. Moving each dashboard's complete comparison function into `compare.py` would retain duplicate algorithms in one file. Naming rules after dashboards would spread domain knowledge into the generic engine.

## R3. Preserving normalization variants

- **Decision**: Add one configurable public normalization function and public character sets to `core/text.py`. Keep `plain`, `numeric_text`, `parse_number`, and `numbers_equal` with their current default behavior.
- **Rationale**: Existing consumers differ in quote folding, whitespace handling, input conversion, and which BiDi characters they remove.
- **Alternatives considered**: Applying `plain` to every consumer changes results. Keeping local copies violates the single-source requirement.

## R4. Browser-side normalization

- **Decision**: Generate JavaScript regular-expression character classes in `core/text.py` and insert them into existing Playwright script strings using placeholder replacement.
- **Rationale**: Browser scripts currently repeat BiDi definitions. Placeholder replacement works for raw strings and avoids converting every script into an f-string, which would require escaping JavaScript braces.
- **Alternatives considered**: Moving all browser-side filtering into Python could change which elements are selected and would require broader page changes.

## R5. YAML loading

- **Decision**: Add a public generic `load_yaml(path)` to `tests/helpers/sanity_yaml/loader.py` that opens the file as UTF-8 and returns `yaml.safe_load` output without changing exceptions. Callers select their existing root keys. Keep `load_dashboard(path)` and its existing validation unchanged.
- **Rationale**: Hosen uses `hosen_dashboard`, credit consumption and public inquiries use their own roots, and fleet, alerts, and status picture read the document root. Error handling is out of scope.
- **Alternatives considered**: Routing every file through `load_dashboard` would fail for other roots and change missing-file errors.

## R6. Baseline recording

- **Decision**: The first implementation action records a fresh baseline by running the full pytest suite. Store per-test results from `result/runs/<stamp>/manifest.json`, which contains `nodeid` and `status`, in `specs/083-unify-sanity-comparison/baseline.json`.
- **Rationale**: No dedicated baseline was found during planning. Changing shared readers can affect smoke, UI, end-to-end, and unit tests. `result/` is ignored by Git, so the saved baseline needs a persistent copy.
- **Alternatives considered**: Combining historical runs could mix different code versions and environments. Recording only sanity tests would miss regressions in other callers.

## R7. Offline equivalence checks

- **Decision**: Before changing code, save the original source files and their Git revision. Capture offline outcomes for original helpers into a fixture file before replacing them. Compare migrated calls against those saved outcomes.
- **Rationale**: Live tests cover only the values currently displayed. Offline cases expose differences in nulls, duplicates, tolerances, and text handling.
- **Alternatives considered**: Relying only on live results could hide a weakened assertion when the current dashboard data happens to match.

## R8. Pilot and review

- **Decision**: Migrate `hosen_status` first, including its four sanity test files and the duplicate normalization in `pages/hosen_status/page.py`. Then stop until the user explicitly approves continuation.
- **Rationale**: Hosen contains several distinct comparison rules across four screens, making it a useful test of the shared design.
- **Alternatives considered**: Migrating all shared readers before the pilot would increase the scope reviewed at the pilot and affect every dashboard earlier.

## R9. Public interfaces

- **Decision**: Expose new shared operations under public names. Move duplicated Hosen lookup and emptiness checks into shared public functions. Do not import private functions across modules.
- **Rationale**: Constitution principle XI requires public interfaces. Adding public entry points does not rename retained interfaces.
- **Alternatives considered**: Importing existing private helpers would violate the constitution.

## R10. Error handling and existing skips

- **Decision**: Preserve existing exception types, skip conditions, and read behavior. Do not introduce new fallbacks or skips.
- **Rationale**: The user excluded error handling and requires the same baseline results. Existing failures and skips remain a separate follow-up.
- **Alternatives considered**: Correcting existing skipped reads during this migration would change baseline results.

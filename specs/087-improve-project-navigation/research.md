# Research: Improve Project Navigation

## 1. Approval before renaming

- **Decision**: Present [name-mapping.md](name-mapping.md) to the user and record explicit approval in that file before any rename, move, or removal. The accompanying `name-mapping.json` contains the same file and test mappings for automated comparison; the Markdown file is the document submitted for approval.
- **Rationale**: The planning request requires approval before renaming. A file-level mapping also exposes collisions and deletions that a directory-only list would hide.
- **Alternatives considered**: Treating completion of planning as approval was rejected because the user explicitly requested a separate approval gate.

## 2. Canonical identifiers and page names

- **Decision**: Use the 13 identifiers in FR-002. Every dashboard and the portal use `pages/<id>/page.py`. Additional descriptive screens use `<screen>_page.py`; numbered screens may use `screen1.py`, `screen2.py`, and so on. Merge Status Picture into Alerts Analysis because both are screens of the same portal product.
- **Rationale**: Most page folders already use these descriptive names. `page.py` is already the main file for 11 dashboards. Fleet uses `fleet`, matching its existing data, database client, and report identifier.
- **Alternatives considered**: Keeping short data aliases such as `reshuyot` and `hasbara` would preserve inconsistent naming. Using `fleet_dashboard` would retain a redundant suffix. Keeping Status Picture separate would give one portal dashboard two identifiers.

## 3. Git operations and working-tree preservation

- **Decision**: Move every tracked file with `git mv -- <old> <new>`, creating destination directories first. Move files individually when a destination directory already exists. Update references in the same step. Snapshot the current working tree, including modified and untracked source files, under ignored `result/` before starting.
- **Rationale**: The working tree contains substantial uncommitted work. `git mv` moves the current file and preserves its history. Staging a rename must not lead to committing unrelated work.
- **Collision handling**: `pages/credit_consumption/page.py` only re-exports `CreditConsumptionPage`. After approval, verify its contents, remove that re-export with `git rm`, and use `git mv` to move `credit_consumption_page.py` to `page.py`. Never use `git mv -f`. Remove only the two other listed empty package initializers after confirming they are empty.
- **Ignored probe**: `result/_probe_credit_titles.py` is ignored by Git, so `git mv` cannot move it. Move it with a normal filesystem move to `scripts/probes/_probe_credit_titles.py`, add that exact path to `.gitignore` and `.dockerignore`, and keep it untracked. If implementation finds any other untracked source file, record it and obtain approval before moving it; do not stage it automatically.
- **Alternatives considered**: Copying and deleting tracked files loses the direct rename operation. Tracking the local probe would change its version-control and container-exclusion status.

## 4. Reference updates

- **Decision**: Update dotted Python imports, string-based mock targets, slash and backslash paths, pathlib segment expressions, Docker and Compose commands, current documentation, and governance references. Use explicit mappings and longest-match replacement. Preserve test function names, fixture names, class names, YAML content, and historical records.
- **Rationale**: Several tests construct paths from separate pathlib segments. Fleet and Alerts identifiers are also common words, so global word replacement would alter unrelated behavior.
- **Depth changes**: Files moving from `tests/e2e/` to `tests/e2e/fleet/` and tests moving to `tests/unit/` or another suite must recompute repository-root paths. Prefer deriving the root from the destination depth and verify that every referenced data file exists.
- **Alternatives considered**: Permanent compatibility modules would leave multiple locations for the same item, contrary to FR-021.

## 5. Test classification and fixtures

- **Decision**: Classify tests by the source used for their assertions:
  - `tests/unit/`: offline framework and reference-data checks.
  - `tests/ui/<id>/`: browser loading, freshness, interactions, and UI consistency.
  - `tests/sanity/<id>/`: comparisons with golden YAML.
  - `tests/e2e/<id>/`: live database checks and UI-to-database comparisons.
  - `tests/helpers/`: reusable support without collected tests.
- **Mixed files**: Transfer the individual functions listed in the mapping. Preserve decorators, markers, docstrings, and assertions. Do not import moved test functions back into the original module, because pytest could collect them twice.
- **Drilldown**: Keep all seven fleet drilldown functions in end-to-end tests. Each uses the database-backed `unit_chart_ready` fixture or a database client, and their skip conditions depend on database results.
- **Fixtures**: Move `tests/e2e/conftest.py` to `tests/e2e/fleet/conftest.py` so fleet fixtures do not load for Alerts Analysis end-to-end tests. Move `alerts_db` to `tests/e2e/alerts_analysis/conftest.py`, and import the existing Alerts `dashboard` fixture there from `tests/ui/alerts_analysis/conftest.py`. For the credit export UI test, import `credit_consumption_dashboard` from `tests/sanity/credit_consumption/conftest.py`, following the existing fixture-import pattern.
- **Packages**: Preserve existing `__init__.py` files. Add an empty `__init__.py` to newly created dashboard test directories to give same-named test modules distinct package names.
- **Fleet gate**: Moving fleet UI checks into `tests/ui/fleet/` adds tests to the directory used as the fleet regression gate. Require the entire resulting directory to pass, including all six original smoke tests.
- **Alternatives considered**: Classifying only by pytest markers is inaccurate because `sanity` marks both smoke and golden tests, and some UI-only tests carry `data`. Keeping mixed files intact would leave overlapping folder purposes.

## 6. Reporting based on test paths

- **Decision**: Add one public path-parsing function to `reports/rp_bundle.py` and use it from both the report bundle and the reporting pytest plugin. For `tests/<suite>/<id>/<file>`, recognize the directory immediately after `ui`, `sanity`, or `e2e` as the dashboard. Unit tests and helpers do not derive a dashboard from this position.
- **Transition**: Before the first test-folder rename, make the parser recognize both legacy `*_dashboard` directories and the new positional layout. Strip the legacy suffix only for directories that still use the old convention. A transitional parser must distinguish old and new paths using the approved mapping or the legacy suffix. After all moves, remove legacy recognition.
- **Details**: Normalize backslashes and remove the `::` test suffix first. Use the last `tests` segment only if needed to handle parent directories; preserve existing behavior for normal paths. A file directly under a suite, such as `tests/ui/sample.py`, has no dashboard.
- **Portal**: Moving portal navigation to `tests/ui/portal/` attributes those tests to `portal`. Record this expected report-location change in verification.
- **Alternatives considered**: Retaining `_dashboard` suffixes conflicts with the specified exact identifiers. A hardcoded dashboard list in shared reporting would duplicate dashboard knowledge.

## 7. Splitting the root conftest into pytest plugins

- **Decision**: Create `tests/plugins/` and register its plugins once through `pytest_plugins` in the root `conftest.py`.
  - `tests/plugins/reporting.py`: run-directory initialization, launch metadata, ReportPortal messages, CSV reporting, and session finalization.
  - `tests/plugins/diagnostics.py`: active-page resolution, failure screenshots, trace stopping, and `pytest_runtest_makereport`.
  - `tests/plugins/browser.py`: browser and authentication fixtures, video, and the `--video` option.
- **Registration**:
  ```python
  pytest_plugins = [
      "tests.plugins.reporting",
      "tests.plugins.diagnostics",
      "tests.plugins.browser",
      "tests.helpers.sanity_yaml.plugin",
  ]
  ```
- **Dependencies**: Diagnostics and browser plugins may import public functions from reporting; browser may import public functions from diagnostics. Reporting imports neither. Rename only cross-module helpers to public names. Keep module-local helpers private.
- **State**: Keep `RUN_DIR`, `VIDEOS_DIR`, and the active pytest configuration in the reporting plugin only. Other plugins call a public reporting function to obtain artifact directories. Preserve the logger name `conftest` for ReportPortal step messages.
- **Hook order**: The existing `pytest_configure` must run before ReportPortal, pytest-html, and JUnit configuration so that launch metadata and default output paths are set in time. Verify this order after extraction. If necessary, mark the reporting configuration hook with `tryfirst=True` and recheck. Preserve the existing `tryfirst` wrapper on `pytest_runtest_makereport`.
- **Size**: The root file becomes a short registration module, well below 330 lines. Do not re-export moved hooks or fixtures from the root.
- **Tests**: Redirect `tests/unit/test_failure_screenshot.py` and `tests/unit/test_load_budget.py` to the new owners. The screenshot tests currently patch `SCREENSHOTS_DIR`, which is absent from the current root conftest. Record baseline results and preserve existing assertions; do not fix unrelated failures as part of this change.
- **Alternatives considered**: Adding `-p` options to `pytest.ini` also loads plugins globally, but root registration keeps the project entry point visible. Registering plugins in nested conftest files is unsupported by pytest 9. Keeping duplicate root implementations would violate the single-source rule.

## 8. Existing collection error

- **Decision**: Before renaming, record the unmodified collection result. Then fix the existing rescue plugin registration as a separate, verified step and record the complete baseline.
- **Observed during planning**: With pytest 9.1.1, `python -m pytest --collect-only -q tests` exited with code 2, collected 652 tests, and reported one error. `tests/sanity/rescue_capabilities_dashboard/conftest.py` defines `pytest_plugins`, which pytest 9 no longer supports in non-root conftest files.
- **Expected rescue tests**: The rescue data defines five parameterized screen cases, and the schema file defines one additional test. This suggests six additional tests and a total of 658, but the actual complete baseline must be established by a successful collection.
- **Fix**: After the mapping approval, move that registration to the root `conftest.py`. Verify that the original 652 tests remain collected and that the rescue tests are now included. Preserve `--sanity-tag` behavior.
- **Rationale**: A partial collection cannot establish that the before and after counts are equal.
- **Alternatives considered**: Ignoring the rescue directory would omit existing tests. Downgrading pytest would leave an unsupported registration in place.

## 9. Collection comparison

- **Decision**: Run full collection before and after with the same interpreter and no marker or keyword filters. Save node IDs, markers, and fixture names using a temporary pytest plugin stored outside the repository. Compare total counts and the one-to-one mapped node IDs after every delivery step.
- **Rationale**: Equal counts alone can hide one lost test and one duplicated test. Structured output is independent of pytest's collection display format.
- **Acceptance**: Both complete collections exit with code 0, have no collection errors, contain the same number of tests, and map exactly one-to-one. Preserve markers and fixture availability.
- **Alternatives considered**: Counting test function definitions misses parametrized cases and collection errors.

## 10. Scripts and probes

- **Decision**: Move `db.py` to `scripts/import_excel_to_sql.py` and the local probe to `scripts/probes/_probe_credit_titles.py`. Add the repository root to `sys.path` in each script before project imports, because running a script directly places only the script's directory on the import path. Document `python -m scripts.import_excel_to_sql` and direct execution from the repository root.
- **Probe imports**: The local probe currently imports private helpers from the credit page. Preserve its behavior during relocation; if those imports are changed, expose public aliases in the owning module without duplicating logic. Do not execute the database import or live probe merely to verify relocation; use import and path checks with mocked external operations.
- **Excluded**: `browser_session.py`, `reports/`, and `core/` are reusable runtime components. `.specify/` and `.cursor/` contain specification tooling. Generated probe output remains under `result/`.
- **Alternatives considered**: Moving all executable modules would disrupt reusable imports.

## 11. Documentation and constitution

- **Decision**: Rewrite the README introduction and add a 13-row dashboard table. Classify by actual expected-value sources. Add `tests/README.md` describing the five test folders.
- **Current classification**:
  - Fleet: active database and golden YAML.
  - Alerts Analysis: active golden YAML; database comparison disabled.
  - Authorities Status, Credit Consumption, Hosen Status, Marsal, Public Inquiries, and Rescue Capabilities: active golden YAML.
  - Life Saving Guidelines, Mass Events, Maya System, Power Outages, and Public Shelters: UI, smoke, or freshness checks only.
- **Constitution**: Constitution 1.4.0 explicitly names `pages/fleet_dashboard/main_dashboard_page.py` and old fixture locations. Amend it to 1.5.0 as part of the approved migration, preserving all behavioral principles, and propagate path changes to templates and documentation. Include this amendment in the approval request.
- **Feature 086**: If the Authorities Status split happens first, its proposed files already follow the naming convention. Refresh and reapprove the mapping if any inventory changes affect it.
- **Alternatives considered**: Leaving the constitution unchanged would make the renamed fleet page violate a documented location rule.

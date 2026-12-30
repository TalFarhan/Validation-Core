# Implementation Plan: Improve Project Navigation

**Branch**: `087-improve-project-navigation` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/087-improve-project-navigation/spec.md`, plus the planning request: "Produce an old-to-new name mapping and get approval before renaming. Use git mv. Split conftest.py into pytest plugins. Verify that test collection finds the same number of tests before and after."

## Summary

Reorganize the project around one identifier per dashboard, use `page.py` for every main page, and place tests according to their purpose. The proposed file-level [old-to-new mapping](name-mapping.md) requires explicit user approval before any rename. Move tracked files with `git mv`, split the root `conftest.py` into pytest plugins, consolidate scripts and probes under `scripts/`, and update the README with each dashboard's actual validation sources. Compare full test collections before and after every migration step.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: pytest >=8.0 (9.1.1 in the current environment), Playwright, pytest-html, optional pytest-reportportal, PyYAML, Git

**Storage**: Existing YAML and JSON reference files, raw spreadsheets, and SQL Server; no data changes

**Testing**: pytest collection comparison, existing unit tests, dashboard sanity, UI, and end-to-end tests, and the fleet regression gate

**Target Platform**: Windows and Linux

**Project Type**: Browser-based dashboard validation framework

**Performance Goals**: No additional browser operations or test execution overhead; root `conftest.py` reduced from 660 lines to at most 330

**Constraints**: Explicit approval before renaming; preserve existing uncommitted work, test behavior, markers, fixtures, reporting, and dashboard isolation; no permanent compatibility aliases

**Scale/Scope**: 13 dashboards and the portal; 104 tracked file moves, 3 redundant-file removals, 1 local probe move, and 12 test functions transferred between test categories

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Constitution version: 1.4.0. The constitution currently prescribes the old Fleet page and fixture locations. The migration includes an approved amendment to those location references before the affected files move. All behavioral principles remain unchanged.

| Principle | Initial check | Post-design check |
| --- | --- | --- |
| I. Layered portal | PASS, subject to location amendment | PASS. Page objects retain their inheritance and behavior. Step 4 updates prescribed paths before moves. |
| II. Zero domain leakage | PASS | PASS. Plugins and reporting remain generic; fleet end-to-end fixtures move into the fleet directory. |
| III. Existing tests are the contract | PASS | PASS. Callers are updated in the same step; fleet gate runs after affected changes. |
| IV. Page object discipline | PASS | PASS. Page objects remain under `pages/`; `browser_session.py` stays in place. |
| V. Warehouse truth | PASS | PASS. Database clients, SQL, and reference values are unchanged. |
| VI. Observability | PASS | PASS. Reporting recognizes the new paths, and diagnostic artifacts are preserved. |
| VII. Extract shared only | PASS | PASS. Plugins separate existing responsibilities; dashboard-specific helpers stay with their dashboard. |
| VIII. Refactoring preserves validation | PASS | PASS. Collection and individual results are compared against the baseline. |
| IX. Failed reads | PASS | PASS. Read and error paths are unchanged; missing moved files fail explicitly. |
| X. Dashboard-agnostic core | PASS | PASS. No dashboard knowledge is added to `core/`. |
| XI. Shared logic and public interfaces | PASS | PASS. Each implementation has one owner; cross-plugin calls use public names; reporting path parsing is shared. |
| XII. Incremental delivery | PASS | PASS. Each step below has its own verification. |

Initial gate: conditionally satisfied by requiring the constitution amendment before affected renames. Post-design gate: satisfied with the same prerequisite.

## Delivery Steps

Approved execution order: file moves and import updates are completed and committed first, including the whole-file reclassifications. The 12 split tests are then transferred and committed, followed by the `conftest.py` split in a separate commit. Every step is checked with a full collection that includes `rescue_capabilities`. The acceptance criterion is no new failures compared with the 087 baseline.

| Step | Scope | Depends on | Verification |
| --- | --- | --- | --- |
| 1 | Present [name-mapping.md](name-mapping.md) and wait for explicit user approval. Record the decision. | None | Approval record is complete. No files have moved. |
| 2 | Snapshot the working tree, including uncommitted changes. Record initial collection and offline test results. | 1 | Snapshot contains current source; initial collection output and errors are saved. |
| 3 | Move the existing rescue `--sanity-tag` plugin registration from its nested conftest to root `conftest.py`. Record the complete baseline collection. | 2 | Full collection exits successfully; previously collected tests remain, and rescue tests are included. Check `--sanity-tag`. |
| 4 | Amend the constitution's prescribed locations and add the naming convention; update related templates. | 3 | Constitution and templates describe the approved layout and preserve behavioral principles. |
| 5 | Extract reporting into `tests/plugins/reporting.py`. | 4 | Full collection matches baseline; offline tests pass as before; one run directory and manifest are produced. |
| 6 | Extract diagnostics into `tests/plugins/diagnostics.py` and redirect its unit tests. | 5 | Full collection and diagnostic unit tests match baseline. |
| 7 | Extract browser sessions into `tests/plugins/browser.py`. | 6 | Full collection matches baseline; root conftest is at most half its baseline size; `--video` remains available. |
| 8 | Unify reporting path parsing and support both old and new test-folder layouts during migration. | 7 | Existing paths and proposed paths produce the expected dashboard, launch name, and artifact directory. |
| 9 | Move Fleet pages and tests, including grouping end-to-end tests under `tests/e2e/fleet/`. | 8 | Collection comparison, related unit tests, and fleet regression gate. |
| 10 | Move Alerts Analysis data and tests; merge Status Picture into Alerts Analysis. | 9 | Collection comparison and related unit tests; both screens retain their fixtures. |
| 11 | Move Credit Consumption page, data, and tests, removing the redundant re-export. | 10 | Collection comparison and credit-related unit tests. |
| 12 | Move Authorities Status data and tests. | 11 | Collection comparison and related unit tests. |
| 13 | Move Hosen Status data and tests. | 12 | Collection comparison and data-path check. |
| 14 | Move Marsal data and tests. | 13 | Collection comparison and data-path check. |
| 15 | Move Public Inquiries data and tests. | 14 | Collection comparison and related unit tests. |
| 16 | Move Rescue Capabilities data and tests. | 15 | Collection comparison and `--sanity-tag` check. |
| 17 | Move Power Outages tests and update Docker and Compose commands. | 16 | Collection comparison; container commands point to existing tests. |
| 18 | Move Life Saving Guidelines, Mass Events, Maya System, and Public Shelters tests, one dashboard at a time. | 17 | Collection comparison after each dashboard. |
| 19 | Rename the portal main page and move portal navigation tests to UI. | 18 | Collection comparison and portal import check. |
| 20 | Reclassify mixed fleet tests into UI, unit, and end-to-end folders. | 19 | Collection comparison; fleet regression gate has no new failures compared with the 087 baseline. |
| 21 | Reclassify the remaining Alerts Analysis, Credit Consumption, Rescue Capabilities, and helper tests. | 20 | Collection comparison; disabled Alerts database test remains skipped; helpers contain no collected tests. |
| 22 | Move the database import utility and local diagnostic probe to `scripts/`. | 21 | Import and resolved-path checks without modifying the database; local probe remains ignored. |
| 23 | Remove transitional legacy report-path parsing. | 22 | Reports for all moved tests still identify the correct dashboard and category. |
| 24 | Finish the README, test-folder documentation, and other current documentation. | 23 | Check all dashboard rows, validation sources, links, commands, and remaining old-path references. |
| 25 | Run final collection and regression verification. | 24 | Final collection has the same count and a one-to-one mapping to the baseline; no new failures compared with the 087 baseline; result differences are documented. |

Each move step updates all active references in that same step and updates the README paths needed to keep documented commands usable. If a step fails, restore only that step from its snapshot, preserving earlier steps and unrelated work.

## Project Structure

### Documentation (this feature)

```text
specs/087-improve-project-navigation/
├── plan.md
├── spec.md
├── research.md
├── name-mapping.md          # Submitted for user approval
├── name-mapping.json        # Machine-readable equivalent for verification
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── project-layout.md
│   └── pytest-plugins.md
├── checklists/
│   └── requirements.md
├── verification.md          # Created during implementation
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

```text
conftest.py                  # Registers global pytest plugins
README.md
core/                        # Unchanged generic framework
browser_session.py           # Unchanged shared browser session
pages/
├── <id>/
│   ├── page.py
│   └── <screen>_page.py
├── portal/page.py
└── secondary_auth.py
data/
├── <id>/
├── portal/
└── raw/
db/clients/<id>.py
scripts/
├── import_excel_to_sql.py
└── probes/
    └── _probe_credit_titles.py   # Local and ignored
tests/
├── README.md
├── plugins/
│   ├── reporting.py
│   ├── diagnostics.py
│   └── browser.py
├── unit/
├── ui/<id>/
├── sanity/<id>/
├── e2e/<id>/
└── helpers/
```

**Structure Decision**: Keep the existing top-level separation between pages, data, database clients, and tests, and apply the same dashboard identifier within each. Keep global test plugins under `tests/plugins/`, outside `core/`, because they coordinate test execution and reporting.

## Migration and Verification Details

### Approval and Git

- The user-facing approval document is [name-mapping.md](name-mapping.md). Planning, task generation, or silence does not constitute approval.
- Before moving files, compare the working tree with the approved mapping. Request approval again if the mapping must change.
- Use `git mv -- <old> <new>` for every tracked move. Create parent directories beforehand and move individual files when merging directories.
- For Credit Consumption, verify and remove only the redundant re-export at `pages/credit_consumption/page.py`, then move the implementation to that path. Do not use forced overwrites.
- The ignored local probe cannot be moved with `git mv`; move it on disk and preserve its ignored status.
- Do not commit unless the user requests a commit.

### References and fixtures

- Update imports, mock targets, pathlib expressions, documentation, Docker, and Compose in the same step as each move.
- Recompute paths relative to `__file__` when directory depth changes.
- Preserve fixture names and scopes. Import existing fixtures into destination test modules or conftest files where a test changes category.
- Preserve reference data byte-for-byte, including internal keys containing older dashboard names.

### Collection

- During planning, collection found 652 tests and one error caused by the rescue suite's nested `pytest_plugins`. Resolve this before recording the complete baseline, as described in [research.md](research.md).
- Save full node IDs, markers, and fixtures before and after. Require successful collection with zero errors.
- Compare both the total number of collected tests and the one-to-one correspondence of individual tests after every step.
- Use the procedure in [quickstart.md](quickstart.md).

## Complexity Tracking

No unresolved constitution violations. The prescribed Fleet and fixture paths will be amended before those files are renamed, as part of the user's approval of the mapping.

# Data Model: Improve Project Navigation

This feature changes repository organization. Dashboard reference data and database contents remain unchanged.

## Dashboard

| Field | Type | Rules |
| --- | --- | --- |
| identifier | string | Unique lowercase words separated by underscores; one of the 13 identifiers in FR-002 |
| display_name | string | Existing portal catalog title; unchanged |
| main_page | path | `pages/<identifier>/page.py` |
| screens | list of paths | Additional screens within the same dashboard directory |
| data | optional path | `data/<identifier>/` when data exists |
| database_client | optional path | `db/clients/<identifier>.py` when a client exists |
| tests | list of paths | `tests/<category>/<identifier>/` |
| validation_sources | set | Database, golden YAML, both, or neither |

The portal is a shared navigation surface identified as `portal`. Status Picture and Population are screens of `alerts_analysis`.

## Location Mapping

| Field | Type | Rules |
| --- | --- | --- |
| old | path | Existing file path relative to the repository root |
| new | path or null | Final path; null only for the three approved redundant-file removals |
| action | enum | `keep`, `git mv`, `git rm`, `local move`, or `split` |
| tracked | boolean | Whether Git tracks the source |
| note | string | Collision, merge, or version-control details |

Each source appears once. Each final destination has one source file, except that explicitly listed test functions may be transferred into a newly created test file. No destination may overwrite an unrelated file.

### Approval state

`Pending` → `Approved` → `Migration in progress` → `Completed`

A requested revision returns the mapping to `Pending`. Rejection leaves all files unchanged. Any change to an approved mapping requires renewed approval before the affected move.

## Test Category

| Category | Location | Contents |
| --- | --- | --- |
| Unit | `tests/unit/` | Offline checks |
| UI | `tests/ui/` | Browser behavior without database or golden-data comparison |
| Sanity | `tests/sanity/` | Golden YAML comparisons |
| End-to-end | `tests/e2e/` | Live database checks |
| Helpers | `tests/helpers/` | Reusable support; no collected tests |

## Collected Test

| Field | Type | Rules |
| --- | --- | --- |
| nodeid | string | Pytest node ID, including parameter ID |
| markers | list | Existing markers, preserved across moves |
| fixtures | list | Fixtures required by the test; must remain available |

The baseline and final collections have equal counts. Applying the approved file mapping and individual test-split mapping to each baseline node ID produces exactly one final node ID. Execution results are recorded separately as passed, failed, or skipped.

## Script or Probe

| Field | Type | Rules |
| --- | --- | --- |
| path | path | Under `scripts/`; diagnostic probes under `scripts/probes/` |
| purpose | string | Maintenance, data preparation, or diagnosis |
| modifies_data | boolean | Disclosed in documentation |
| tracked | boolean | Preserve existing tracking status for local probes |
| output | path | Generated output remains under `result/`, or the existing database destination for imports |

## Test Setup Plugin

| Field | Type | Rules |
| --- | --- | --- |
| module | string | Unique module registered once by root `conftest.py` |
| responsibility | string | Reporting, diagnostics, browser sessions, or sanity filtering |
| fixtures and hooks | list | Each existing fixture and hook has exactly one owner |

## Validation Source Entry

Each README dashboard row records database validation and golden YAML validation independently. Each source is active, disabled, or absent. Unused reference files are noted separately and do not count as active validation.

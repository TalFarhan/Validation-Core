# Implementation Plan: ReportPortal Launch Readability — Path-Driven Naming & Attributes

**Branch**: `feature/reportportal-integration` (git checkout `054-authorities-screen2-sanity`; spec directory `055-reportportal-launch-enrichment`) | **Date**: 2026-11-29 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/055-reportportal-launch-enrichment/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.
`.specify/feature.json` is repointed to this directory. Planning does not switch the git checkout.
Spec documents under `specs/054-authorities-screen2-sanity/` and `specs/008-reportportal-integration/`
are not edited.

## Summary

Make ReportPortal launches self-describing by deriving the launch name and launch
attributes from the test paths of the current run, computed in the root
`conftest.py` before the ReportPortal agent creates its launch.

The existing opt-in integration (feature 008) wires `pytest-reportportal` with a
static `rp_launch = Validation-Core UI Suite` and `rp_launch_attributes =
env:local suite:ui` in `pytest.ini`. This slice keeps those as the base and, when
`--reportportal` is on, enriches them:

- **Attributes** — preserve `suite:ui` and `env:local`, then add
  `dashboard:<name>` and `type:<suite_type>` derived from the run's target paths,
  de-duplicated. Multiple dashboards or an unresolvable path yield `dashboard:all`.
- **Name** — when the run targets exactly one dashboard under one suite type,
  set a readable name such as `Authorities Status Dashboard - Sanity`. For the
  full suite or a multi-dashboard run, keep `Validation-Core UI Suite`. An
  explicit `--rp-launch` / `RP_LAUNCH` / explicit `rp_launch` CLI option always
  wins.

The resolution is report-agnostic: dashboard and suite-type tokens are read from
path segments (`tests/<suite_type>/<dashboard>_dashboard/`), with no hardcoded
per-dashboard table and no domain labels in `conftest.py`. The change is confined
to the root `conftest.py` plus documentation. `core/`, page objects, and every
suite `conftest.py` are untouched. All existing artifacts (HTML, CSV, JUnit XML,
screenshots, traces) and live streaming are unchanged, and any enrichment error
is swallowed so outcomes never change.

### Key timing fact driving the design

The `pytest-reportportal` 5.x agent (installed: `pytest-reportportal>=5.4`):

1. Builds its `AgentConfig` — snapshotting `rp_launch` and `rp_launch_attributes`
   via `find_option(...)` — inside **its own** `pytest_configure`, storing it on
   `config._reporter_config`.
2. **Starts the launch** at `pytest_sessionstart` via
   `config.py_test_service.start_launch()`.

`pytest_sessionstart` runs **before** collection, so `pytest_collection_modifyitems`
is too late to influence launch-level name/attributes. Therefore the metadata is
computed from the run's **target path arguments** (`config.args`) at configure
time, before the agent reads them. See [research.md](./research.md) for the exact
hook ordering and the two viable injection points.

## Technical Context

**Language/Version**: Python 3.11 (repository `conftest.py`, stdlib only for this slice).

**Primary Dependencies**: `pytest`, `pytest-reportportal>=5.4` (already pinned in
`requirements.txt`). No new dependency. Standard library `os`/`pathlib` for path
and environment inspection.

**Storage**: N/A. Launch metadata is computed in-process and handed to the RP
agent; nothing is persisted by this feature. Configuration source of truth stays
`pytest.ini` (`rp_launch`, `rp_launch_attributes`).

**Testing**: Manual/dry verification is the acceptance gate for this slice:
- Disabled parity: `pytest tests/ui/fleet_dashboard/ -q` (no `--reportportal`)
  — zero behavioral change.
- Enabled single-dashboard: `pytest tests/sanity/authorities_status_dashboard/ -m sanity --reportportal`
  — launch name `Authorities Status Dashboard - Sanity`, attributes include
  `dashboard:authorities_status` and `type:sanity`.
- Enabled full suite: `pytest --reportportal` — name stays `Validation-Core UI Suite`,
  `dashboard:all`.
- A stack-free dry check prints the computed name/attributes (see quickstart) so
  readability is confirmable without the containers.

**Target Platform**: Windows workstation (PowerShell / `powershell`), Chromium
against the organizational Power BI portal; ReportPortal stack from
`docker-compose.reportportal.yml` (feature 008).

**Project Type**: Internal validation framework. The change is run/observability
wiring in the repository-root `conftest.py`.

**Performance Goals**: N/A. Metadata is computed once per run at configure time;
the path scan is O(number of CLI path args).

**Constraints**:

- Do not edit `core/portal` or `core/components`. Do not import a report page or
  SQL client into the root `conftest.py` (Constitution II).
- Do not edit any suite `conftest.py`, any page object, `ReportShell`, or `Slicer`.
- Do not edit `pytest.ini`'s RP values as the mechanism — the base
  (`suite:ui`, `env:local`, `Validation-Core UI Suite`) stays declared there and
  is read, preserved, and enriched at runtime. (A comment update in `pytest.ini`
  pointing to the enrichment is allowed but optional.)
- No hardcoded per-dashboard name/attribute map. Resolution is algorithmic from
  path segments. No Hebrew or domain labels in `conftest.py`.
- Enrichment runs only when `--reportportal` is enabled; disabled runs compute
  nothing (reuse the existing `_reportportal_enabled` helper).
- Any enrichment failure is swallowed (try/except), mirroring the existing
  screenshot/trace/RP push hooks; the launch still starts with its configured
  defaults and no test outcome changes.
- Respect an explicit launch name from `--rp-launch`, the `RP_LAUNCH` env var, or
  an explicit `rp_launch` CLI option — never override it.
- English-only inline comments.
- Do not switch git branches. Do not edit feature 008 or 054 spec documents.
- Preserve every existing artifact: HTML, Hebrew CSV, JUnit XML, failure
  screenshots, Playwright traces, and live `--reportportal` streaming.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `conftest.py` (repo root) | EDIT | Add path→metadata helpers and one injection hook that sets the launch name/attributes before the RP launch starts. Existing `pytest_configure`, fixtures, and failure hooks keep their behavior. |
| `pytest.ini` | OPTIONAL EDIT | Comment note only: base `rp_launch`/`rp_launch_attributes` are enriched at runtime. Values unchanged. |
| `docs/COVERAGE_CATALOG.md` or feature docs | OPTIONAL EDIT | Note the launch-naming/attribute convention for readers. No KPI/SQL rows change. |
| `requirements.txt` | UNCHANGED | `pytest-reportportal>=5.4` already present. |
| `core/` | NONE | Report-agnostic; not touched or imported. |
| page objects / suite `conftest.py` | NONE | No page-object or fixture contract changes. |
| `docker-compose.reportportal.yml` | UNCHANGED | Stack definition from feature 008 stays as-is. |
| `specs/008-...`, `specs/054-...` | NONE | Closed/other features. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. No Layer 0/Layer 2 change. The work is run-wiring
  in the root `conftest.py`, which already owns run/report fixtures per the
  constitution's Architecture Constraints.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is neither edited
  nor imported. The root `conftest.py` imports no report page and no SQL client.
  The enrichment reads **directory-name strings** from the run's path args as run
  metadata; it does not embed Hebrew labels, locators, KPI titles, or a
  per-dashboard table. A derived label like `Authorities Status Dashboard` is
  observability text generated from the path, not a domain locator.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. No page-object
  or navigation surface changes. The plan includes a mandatory gate to run
  `tests/ui/fleet_dashboard/` at 100% both with the flag off and with it on.
- **Page object discipline (IV)**: PASS. No locators or page APIs are touched.
- **Warehouse as source of truth (V)**: N/A for this slice. No SQL, no `db`
  client, no UI↔DB assertions are added or changed.
- **Observability (VI)**: PASS and strengthened. HTML, Hebrew CSV, JUnit XML,
  screenshots, traces, and live `--reportportal` streaming are all preserved; the
  launch becomes more readable. Enrichment errors are swallowed so run evidence
  and outcomes are never lost.
- **Extract shared behavior only (VII)**: PASS. No new generic API under `core/`
  or `tests/helpers/`. The helpers live privately in the root `conftest.py`
  beside the existing RP helpers (`_reportportal_enabled`, `_push_*`).

**Post-design re-check**: PASS. Phase 1 added no `core/` edit, no page/SQL import,
no per-dashboard table, and no page-object contract change. The only runtime
surface is the root `conftest.py`; the only data source is path strings.

## Project Structure

### Documentation (this feature)

```text
specs/055-reportportal-launch-enrichment/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── reportportal-launch-enrichment.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
conftest.py                               # EDIT: path→metadata helpers + launch-enrichment hook
pytest.ini                                # base rp_launch / rp_launch_attributes (values unchanged)
requirements.txt                          # pytest-reportportal>=5.4 (unchanged)
docker-compose.reportportal.yml           # RP stack (unchanged)
core/                                     # NOT touched or imported
pages/<report>/, tests/**/conftest.py     # NOT touched
docs/COVERAGE_CATALOG.md                  # optional convention note
```

**Structure Decision**: Extend the existing root `conftest.py` reporting layer in
place, beside the feature-008 helpers. Introduce small private, report-agnostic
functions that (a) resolve dashboard/suite-type tokens from the run's path args
and (b) build the launch name and attribute list, plus one hook that applies them
to the RP agent before the launch starts. No new module, no `core/` touch, no
page-object or suite-fixture change.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified.

No violations. The feature is confined to run/observability wiring in the root
`conftest.py`, uses only the standard library and the already-pinned RP agent,
adds no generic `core/` API, and reads path strings rather than importing any
report. The table is intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| (none) | — | — |

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — RP agent hook ordering, launch-start timing,
  `find_option` precedence, explicit-override detection, injection-point choice,
  and path-token resolution rules.
- [data-model.md](./data-model.md) — the launch-metadata entities, token
  derivation, attribute-merge and name-generation rules, and the decision table.
- [contracts/reportportal-launch-enrichment.md](./contracts/reportportal-launch-enrichment.md)
  — the `conftest.py` function contracts and the observable launch contract.
- [quickstart.md](./quickstart.md) — files to touch, the dry-run check, and the
  enabled/disabled verification commands.

## Implementation notes for `/speckit-tasks`

- Reuse the existing `_reportportal_enabled(config)` helper as the on/off gate;
  do not add a second flag check.
- Compute metadata from `config.args` (the resolved path arguments; falls back to
  `testpaths = tests` when no path is given). Treat a file path as its parent
  dashboard directory.
- Token rules: suite type = first segment after `tests/`; dashboard = a segment
  ending in `_dashboard` with the suffix stripped. Collect the **sets** of
  dashboards and suite types across all path args.
- Name generation is algorithmic: title-case the dashboard token words, append
  `Dashboard`, then ` - ` + title-cased suite type (e.g. `authorities_status` +
  `sanity` → `Authorities Status Dashboard - Sanity`). No lookup table.
- Single dashboard + single suite type → custom name + `dashboard:<name>` +
  `type:<suite_type>`. Otherwise → keep `Validation-Core UI Suite` and
  `dashboard:all`; add `type:<suite_type>` only when exactly one suite type.
- Preserve and de-duplicate base attributes (`suite:ui`, `env:local`) read from
  the configured value; append derived attributes; keep stable order.
- Explicit-name detection: `os.getenv("RP_LAUNCH")` set, OR
  `config.getoption("rp_launch")` is not `None`. If explicit, do not set a name
  (attributes may still be enriched).
- Injection point (primary): set `config.option.rp_launch` and
  `config.option.rp_launch_attributes` inside the existing root `pytest_configure`
  (runs before the RP plugin's `pytest_configure`, so `AgentConfig` picks up the
  values via `find_option`). Alternative (robust against an `RP_LAUNCH_ATTRIBUTES`
  env override and ordering): mutate `config._reporter_config.rp_launch` /
  `.rp_launch_attributes` in a `pytest_sessionstart` hookwrapper (pre-yield) that
  runs after the agent built its config and before `start_launch()`. Pick one in
  tasks; research.md records the trade-off.
- Wrap the whole enrichment in try/except and no-op when
  `_reportportal_enabled(config)` is false.
- English-only comments. Do not import any `pages/` or `db/` module.
- Done when: fleet smoke passes with the flag off and on; a single-dashboard
  enabled run shows the custom name + `dashboard:`/`type:` attributes; the full
  suite keeps `Validation-Core UI Suite` + `dashboard:all`; `--rp-launch` wins;
  and HTML/CSV/JUnit/screenshots/traces are unchanged.
```

# Feature Specification: ReportPortal Launch Readability — Path-Driven Naming & Attributes

**Feature Branch**: `feature/reportportal-integration` (spec directory `055-reportportal-launch-enrichment`)

**Created**: 2026-11-29

**Status**: Draft

**Audience**: Validation / QA Automation engineers who read ReportPortal launches.
This feature extends the opt-in ReportPortal integration delivered in
`specs/008-reportportal-integration/`. It is additive run/observability wiring
and is normative under Constitution v1.3.0 Principle VI (Observability of
Validation Runs). It MUST NOT weaken the "disabled by default, zero behavioral
change" contract of feature 008.

**Input**: User description: "Improve ReportPortal launch readability by
automatically enriching launch attributes and launch naming based on the tests
being executed. Inspect the target test paths in `conftest.py`, add descriptive
`rp_launch_attributes` (preserving `suite:ui`/`env:local`) such as
`dashboard:<name>` and `type:<suite_type>`, and set a clear `rp_launch` name for
single-dashboard runs while keeping `Validation-Core UI Suite` for the full
suite and respecting any explicit `--rp-launch`. Keep all existing reporting
behavior (HTML, CSV, JUnit XML, screenshots, traces, live `--reportportal`
streaming) intact, and verify with a dry run."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Readable, path-aware launch names (Priority: P1)

A Validation engineer runs the sanity tests for a single dashboard with
ReportPortal enabled. Instead of a generic `Validation-Core UI Suite` entry, the
launch appears in the ReportPortal UI with a clear, human-readable name derived
from the test path (for example `Authorities Status Dashboard - Sanity`), so the
run is immediately identifiable in a crowded launch list.

**Why this priority**: A distinguishable launch name is the core readability ask
and the smallest slice that delivers value on its own.

**Independent Test**: Run one dashboard's sanity path with `--reportportal` and
confirm the launch name in the UI reflects that dashboard and suite type; run
the whole `tests` tree and confirm the name stays `Validation-Core UI Suite`.

**Acceptance Scenarios**:

1. **Given** a run targets exactly one dashboard directory under a single suite
   type, **When** the launch is created, **Then** the launch name is a clear
   human-readable name for that dashboard and suite type.
2. **Given** a run targets the full `tests` tree (or more than one dashboard),
   **When** the launch is created, **Then** the launch name stays
   `Validation-Core UI Suite`.
3. **Given** the engineer passes `--rp-launch "My Run"` (or sets `RP_LAUNCH` /
   the `rp_launch` ini explicitly on the CLI), **When** the launch is created,
   **Then** that explicit name is used unchanged and no path-derived name is
   applied.

---

### User Story 2 - Descriptive, filterable launch attributes (Priority: P1)

The same engineer filters ReportPortal launches by dashboard and suite type. The
launch carries path-derived attributes (`dashboard:<name>`, `type:<suite_type>`)
in addition to the existing generic attributes (`suite:ui`, `env:local`), so
launches can be grouped and filtered without reading each name.

**Why this priority**: Attribute-based filtering is the second explicit ask and
is independently valuable even without the custom name.

**Independent Test**: Run a single dashboard sanity path with `--reportportal`
and confirm the launch attribute set contains the preserved base attributes plus
the correct `dashboard:` and `type:` attributes.

**Acceptance Scenarios**:

1. **Given** a single-dashboard run, **When** the launch is created, **Then**
   its attributes include `dashboard:<that_dashboard>` and `type:<suite_type>`
   alongside the existing `suite:ui` and `env:local`.
2. **Given** a run that spans more than one dashboard, **When** the launch is
   created, **Then** the dashboard attribute is `dashboard:all` (the base
   attributes are still preserved).
3. **Given** a run whose paths do not resolve to any dashboard directory (e.g.
   the full `tests` tree), **When** the launch is created, **Then** the base
   attributes are preserved and the dashboard attribute is `dashboard:all`.

---

### User Story 3 - No regression to existing reporting (Priority: P1)

A DevOps-minded engineer confirms that enabling the enrichment changes nothing
about the existing outputs: the timestamped HTML report, Hebrew CSV run book,
JUnit XML backup, failure screenshots, Playwright traces, and live
`--reportportal` streaming all behave exactly as before. With ReportPortal
disabled, there is zero behavioral change.

**Why this priority**: The enrichment must not jeopardize the observability
contract (Constitution VI) or the "opt-in, zero-change-when-off" guarantee of
feature 008.

**Independent Test**: Run a suite with the flag OFF and confirm identical
artifacts to today; run with the flag ON and confirm the same artifacts plus the
enriched launch, with no change to pass/fail outcomes.

**Acceptance Scenarios**:

1. **Given** ReportPortal is NOT enabled, **When** a run executes, **Then** no
   launch metadata is computed or sent and every existing artifact is produced
   exactly as today.
2. **Given** ReportPortal is enabled but the enrichment logic raises internally,
   **When** a run executes, **Then** the error is swallowed, the launch still
   starts with the configured defaults, and no test outcome changes.
3. **Given** any run, **When** it completes, **Then** HTML, CSV, JUnit XML,
   screenshots, and traces are produced exactly as before this feature.

---

### Edge Cases

- **Multiple dashboards, one suite type** (e.g. two `tests/sanity/*_dashboard`
  paths) → `dashboard:all`, a single `type:sanity`, name stays
  `Validation-Core UI Suite`.
- **Multiple suite types** (e.g. a `tests/sanity/...` path and a `tests/ui/...`
  path) → base attributes preserved, `dashboard:all`, and the type attribute
  reflects the mixed run without inventing a false single type.
- **No path argument** (`pytest -m sanity`) → paths resolve to the `tests` root
  only; treated as the full suite: `dashboard:all`, generic name.
- **Explicit override present** via `--rp-launch`, `RP_LAUNCH` env, or an
  explicit `rp_launch` on the CLI → the custom name wins; attribute enrichment
  still preserves the base attributes.
- **Explicit `RP_LAUNCH_ATTRIBUTES` env override** → that explicit attribute set
  is honored as-is; documented as the one source that bypasses merge.
- **A file path inside a dashboard directory** (e.g. a single
  `test_screen2_sanity.py`) → resolves to its parent dashboard directory.
- **Duplicate attributes** (e.g. `suite:ui` already present) → attributes are
  de-duplicated; no attribute appears twice.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST derive launch metadata by inspecting the target
  test paths of the current run in the root `conftest.py`, computing the metadata
  before the ReportPortal launch is created.
- **FR-002**: The system MUST preserve the existing base launch attributes
  configured in `pytest.ini` (`suite:ui`, `env:local`) and MUST add path-derived
  attributes to them rather than replace them, de-duplicating the result.
- **FR-003**: For a run targeting exactly one dashboard, the system MUST add a
  `dashboard:<dashboard_name>` attribute (e.g.
  `dashboard:authorities_status`). For a run spanning more than one dashboard or
  not resolving to a dashboard, it MUST use `dashboard:all`.
- **FR-004**: For a run targeting exactly one suite type, the system MUST add a
  `type:<suite_type>` attribute (e.g. `type:sanity`). It MUST NOT assert a single
  suite type when the run spans more than one.
- **FR-005**: For a run targeting exactly one dashboard under a single suite
  type, the system MUST set `rp_launch` to a clear human-readable name derived
  from the dashboard and suite type (e.g. `Authorities Status Dashboard -
  Sanity`).
- **FR-006**: For a full-suite run (or a run spanning multiple dashboards), the
  system MUST keep the configured `rp_launch` default (`Validation-Core UI
  Suite`).
- **FR-007**: If the user explicitly supplies a launch name (`--rp-launch`, the
  `RP_LAUNCH` environment variable, or an explicit `rp_launch` CLI option), the
  system MUST respect it unchanged and MUST NOT apply a path-derived name.
- **FR-008**: The enrichment MUST take effect only when ReportPortal is enabled
  for the run (`--reportportal`). When ReportPortal is disabled, the system MUST
  NOT compute or apply any launch metadata, matching feature 008's opt-in
  contract.
- **FR-009**: All existing observability outputs (timestamped HTML report,
  Hebrew CSV run book, JUnit XML backup, failure screenshots, Playwright traces)
  and live `--reportportal` streaming MUST continue to be produced exactly as
  today (Constitution VI).
- **FR-010**: Any failure inside the enrichment logic MUST be swallowed and MUST
  NOT change test pass/fail outcomes nor prevent the launch from starting with
  its configured defaults, mirroring the existing screenshot/trace/RP hooks.
- **FR-011**: `core/` MUST NOT be modified or imported for this feature, and the
  root `conftest.py` MUST NOT import a report page object or SQL client. Path
  parsing operates on directory-name strings only, as run metadata.
- **FR-012**: The dashboard/suite-type resolution MUST be report-agnostic
  (derived algorithmically from path segments), with no hardcoded per-dashboard
  mapping table and no Hebrew/domain labels in `conftest.py`.
- **FR-013**: All new/changed code MUST contain inline comments in English only.
- **FR-014**: A dry run (or quick enabled run) MUST demonstrate that the launch
  name and attributes render cleanly in ReportPortal (or in the computed values
  surfaced by a `--collect-only`-style check when the stack is unavailable).

### Key Entities

- **Launch metadata**: The computed `rp_launch` name (string) and
  `rp_launch_attributes` (list of `key:value` strings) for one run, derived from
  the run's target test paths.
- **Dashboard token**: The dashboard directory name under a suite type (e.g.
  `authorities_status` from `tests/sanity/authorities_status_dashboard/`), with
  the `_dashboard` suffix removed.
- **Suite-type token**: The first path segment under `tests/` (e.g. `sanity`,
  `ui`, `e2e`).
- **Explicit override**: A user-provided launch name/attribute set via CLI
  option or environment variable that short-circuits path-derived values.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic and is NOT
  touched by this feature. No dashboard labels enter `core/`.
- **AC-002**: This feature touches only the root `conftest.py` (run/reporting
  wiring) and project documentation. It MUST NOT modify domain page objects,
  `ReportShell`, `Slicer`, or any suite's `conftest.py`.
- **AC-004**: Public test-facing page-object APIs are unaffected; no page-object
  contract changes.
- **AC-006**: No report SQL or report page is added or imported; path parsing
  reads directory names only.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A single-dashboard sanity run with the flag on shows a launch whose
  name identifies that dashboard and suite type (e.g. `Authorities Status
  Dashboard - Sanity`).
- **SC-002**: That same launch's attributes contain `suite:ui`, `env:local`, the
  correct `dashboard:<name>`, and `type:<suite_type>`, with no duplicates.
- **SC-003**: A full-suite run keeps the launch name `Validation-Core UI Suite`
  and uses `dashboard:all`.
- **SC-004**: With `--rp-launch "X"`, the launch name is exactly `X`.
- **SC-005**: With ReportPortal disabled, run artifacts and outcomes show zero
  diff versus today; the fleet smoke suite (`tests/ui/fleet_dashboard/`) passes
  at 100% both with the flag off and with it on against a live stack
  (Constitution III).
- **SC-006**: A reviewer finds no `core/` changes, no page/SQL imports in the
  root `conftest.py`, no hardcoded per-dashboard table, and English-only inline
  comments in all new code.

## Assumptions

- The opt-in ReportPortal wiring from `specs/008-reportportal-integration/`
  (pytest-reportportal >= 5.4, `pytest.ini` RP block, the `_reportportal_enabled`
  helper and failure/log hooks in the root `conftest.py`) is present and is the
  foundation this feature extends.
- The ReportPortal agent builds its launch configuration during its own
  `pytest_configure` and creates the launch at `pytest_sessionstart`, before
  pytest collection — so launch-level name/attributes must be computed from the
  run's target path arguments, not from collected items.
- Test directories follow the repository convention
  `tests/<suite_type>/<dashboard>_dashboard/`, which is sufficient to derive the
  dashboard and suite-type tokens from path strings.
- A verification run may use the computed values via a dry check when the
  ReportPortal stack is not reachable; a full visual confirmation uses a live
  stack as provisioned in feature 008.

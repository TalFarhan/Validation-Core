# Phase 1 Data Model: ReportPortal Launch Readability

This feature has no persisted storage. The "data model" is the small set of
in-process values computed from the run's target paths and the rules that turn
them into a launch name and attribute list. All values are plain Python
strings/lists; nothing is written to disk by this feature.

## Entities

### LaunchMetadata (computed, in-memory)

| Field | Type | Description |
|-------|------|-------------|
| `launch_name` | `str` or `None` | Path-derived launch name, or `None` to leave the configured `rp_launch` untouched (full suite, multi-dashboard, or explicit override). |
| `attributes` | `list[str]` | Final `key:value` attribute list: preserved base + derived, de-duplicated, stable order. |

### Inputs

| Input | Source | Notes |
|-------|--------|-------|
| `path_args` | `config.args` | Resolved positional path args; falls back to `testpaths = tests` when none given. |
| `base_attributes` | configured `rp_launch_attributes` | From ini (`["env:local", "suite:ui"]`) or option/env; preserved verbatim. |
| `explicit_name` | `RP_LAUNCH` env or `config.getoption("rp_launch")` | When present → treat name as user-owned (do not derive). |
| `rp_enabled` | `_reportportal_enabled(config)` | Master gate; when false, no metadata is computed. |

### Derived tokens

| Token | Derivation | Example |
|-------|-----------|---------|
| `suite_type` | first path segment after `tests/` | `tests/sanity/...` → `sanity` |
| `dashboard` | next segment ending `_dashboard`, suffix stripped | `authorities_status_dashboard` → `authorities_status` |
| `dashboards` | set of all `dashboard` tokens across `path_args` | `{authorities_status}` |
| `suite_types` | set of all `suite_type` tokens across `path_args` | `{sanity}` |

## Rules

### Attribute merge (FR-002, FR-003, FR-004)

1. Start from `base_attributes` (preserve `env:local`, `suite:ui`).
2. Add the dashboard attribute:
   - `len(dashboards) == 1` → `dashboard:<the one>`
   - otherwise → `dashboard:all`
3. Add the type attribute:
   - `len(suite_types) == 1` → `type:<the one>`
   - otherwise → omit (do not assert a false single type; tasks may instead add
     one attribute per distinct type).
4. De-duplicate while preserving first-seen order (an already-present attribute is
   not repeated).

### Name generation (FR-005, FR-006, FR-007)

- If `explicit_name` is present → `launch_name = None` (leave configured value).
- Else if `len(dashboards) == 1` **and** `len(suite_types) == 1` →
  `launch_name = "<Title Dashboard Words> Dashboard - <Title SuiteType>"`
  (e.g. `Authorities Status Dashboard - Sanity`).
- Else → `launch_name = None` (keep `Validation-Core UI Suite`).

### Title-casing

- Split the dashboard token on `_`, capitalize each word, join with spaces,
  append ` Dashboard`.
- Suite type: capitalize (e.g. `sanity` → `Sanity`, `ui` → `Ui`; tasks may
  special-case `ui` → `UI` for polish — cosmetic only).

## Decision table

| Run target (paths) | `dashboards` | `suite_types` | `launch_name` | dashboard attr | type attr |
|--------------------|-------------|---------------|---------------|----------------|-----------|
| `tests/sanity/authorities_status_dashboard/` | `{authorities_status}` | `{sanity}` | `Authorities Status Dashboard - Sanity` | `dashboard:authorities_status` | `type:sanity` |
| `tests/sanity/.../test_screen2_sanity.py` | `{authorities_status}` | `{sanity}` | `Authorities Status Dashboard - Sanity` | `dashboard:authorities_status` | `type:sanity` |
| `tests/ui/fleet_dashboard/` | `{fleet}` | `{ui}` | `Fleet Dashboard - UI` | `dashboard:fleet` | `type:ui` |
| two `tests/sanity/*_dashboard` paths | 2 items | `{sanity}` | `None` (keep generic) | `dashboard:all` | `type:sanity` |
| `tests/sanity/...` + `tests/ui/...` | ≥1 | 2 items | `None` | `dashboard:all` | omitted |
| `tests` (or `pytest -m sanity`) | `{}` | `{}` or coarse | `None` | `dashboard:all` | omitted |
| any, with `--rp-launch "X"` | — | — | `None` (name=`X` wins) | per rules above | per rules above |

In every row the base `env:local` and `suite:ui` attributes are preserved.

## Invariants

- The metadata is computed only when `rp_enabled` is true.
- The attribute list never drops a base attribute and never contains duplicates.
- A `None` `launch_name` means "do not touch the configured `rp_launch`".
- No value is read from or written to a report page, SQL client, or `data/<report>/`.

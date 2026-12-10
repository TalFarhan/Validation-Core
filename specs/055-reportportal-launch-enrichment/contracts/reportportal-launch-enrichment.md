# Contract: ReportPortal Launch Enrichment

This feature exposes no public API to tests or page objects. Its contracts are
(1) the private helper surface inside the root `conftest.py` and (2) the
observable launch contract seen in ReportPortal. Both are described so
`/speckit-tasks` and reviewers can verify them precisely.

## 1. `conftest.py` helper contract (private, report-agnostic)

All helpers live in the repository-root `conftest.py`, beside the existing
feature-008 RP helpers (`_reportportal_enabled`, `_push_screenshot_to_reportportal`,
`_push_logs_to_reportportal`). English-only comments. No imports from `pages/`,
`db/`, or `core/`.

### `_run_target_paths(config) -> list[str]`
- **Input**: pytest `config`.
- **Returns**: the resolved positional path args (`config.args`); when empty,
  the configured `testpaths` (`["tests"]`).
- **Pure**: no side effects.

### `_resolve_tokens(paths) -> tuple[set[str], set[str]]`
- **Input**: list of path strings.
- **Returns**: `(dashboards, suite_types)` — sets of derived tokens.
- **Rules**: `suite_type` = first segment after a `tests` segment; `dashboard` =
  the following segment when it ends with `_dashboard`, suffix stripped. Separator
  agnostic (`/` and `\`). A file path uses its directory chain.
- **Pure**: no side effects.

### `_build_launch_metadata(config) -> tuple[str | None, list[str]]`
- **Input**: pytest `config`.
- **Returns**: `(launch_name_or_None, attributes)` per
  [data-model.md](../data-model.md) rules.
- **Reads**: configured base attributes, and explicit-name signals
  (`os.getenv("RP_LAUNCH")`, `config.getoption("rp_launch")`).
- **Pure w.r.t. config**: computes values; does not mutate `config`.

### Injection hook (one of the two, chosen in tasks)
- **Primary** — inside the existing `pytest_configure(config)`: when
  `_reportportal_enabled(config)`, call `_build_launch_metadata`, then set
  `config.option.rp_launch` (only if a name was derived) and
  `config.option.rp_launch_attributes = attributes`. Must run before the RP
  plugin's `pytest_configure` (guaranteed by load order).
- **Alternative** — `@pytest.hookimpl(hookwrapper=True) def pytest_sessionstart(session)`:
  before `yield`, when `getattr(config, "_rp_enabled", False)` and
  `hasattr(config, "_reporter_config")`, set `config._reporter_config.rp_launch`
  (if derived) and `config._reporter_config.rp_launch_attributes = attributes`.
- **Both**: wrapped in try/except that swallows all errors; no-op when RP disabled.

### Behavioral guarantees
- When RP is disabled → none of the above executes; `config` is untouched.
- On any internal error → swallowed; the launch proceeds with configured defaults.
- Existing `htmlpath`/`xmlpath` setup, fixtures, and failure hooks are unchanged.

## 2. Observable launch contract (ReportPortal UI / API)

Given `--reportportal` enabled and a healthy stack:

| Scenario | Launch name | Launch attributes (contain) |
|----------|-------------|-----------------------------|
| `pytest tests/sanity/authorities_status_dashboard/ --reportportal` | `Authorities Status Dashboard - Sanity` | `env:local`, `suite:ui`, `dashboard:authorities_status`, `type:sanity` |
| `pytest tests/ui/fleet_dashboard/ --reportportal` | `Fleet Dashboard - UI` | `env:local`, `suite:ui`, `dashboard:fleet`, `type:ui` |
| `pytest --reportportal` (full suite) | `Validation-Core UI Suite` | `env:local`, `suite:ui`, `dashboard:all` |
| `pytest <two dashboards> --reportportal` | `Validation-Core UI Suite` | `env:local`, `suite:ui`, `dashboard:all`, `type:sanity` |
| `pytest ... --rp-launch "Nightly Smoke" --reportportal` | `Nightly Smoke` | base + derived per rules |

Negative contract:

| Scenario | Expectation |
|----------|-------------|
| No `--reportportal` | No launch, no metadata computed; HTML/CSV/JUnit/screenshots/traces identical to today. |
| RP endpoint unreachable | Run completes, all local artifacts produced, outcomes unchanged (reporting error swallowed). |
| Enrichment raises internally | Swallowed; launch starts with configured `rp_launch`/`rp_launch_attributes`. |

## 3. Non-goals (explicitly out of contract)

- No per-test (`rp_tests_attributes`) tagging is added.
- No change to `pytest.ini` values, `requirements.txt`, or
  `docker-compose.reportportal.yml` behavior.
- No `core/`, page-object, or suite-`conftest.py` change.
- No hardcoded per-dashboard name/attribute table.

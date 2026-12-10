# Phase 0 Research: ReportPortal Launch Readability

All NEEDS CLARIFICATION items from the Technical Context are resolved below. Each
item records the decision, the rationale, and the alternatives rejected. Findings
were verified against the installed `pytest-reportportal` agent
(`pytest-reportportal>=5.4`, under the active Python 3.11 site-packages).

## R1 — When does the RP agent read the launch name/attributes, and when is the launch created?

- **Decision**: Compute launch metadata from the run's **target path arguments**
  at `pytest_configure` time (before the agent reads them), not from collected
  items.
- **Rationale**: Inspection of the installed agent (`pytest_reportportal/plugin.py`)
  shows:
  - `pytest_configure(config)` builds `AgentConfig(config)` and stores it on
    `config._reporter_config`. `AgentConfig.__init__` snapshots
    `rp_launch = find_option(config, "rp_launch")` and
    `rp_launch_attributes = normalize_attributes(find_option(config, "rp_launch_attributes"))`.
  - `pytest_sessionstart(session)` calls `config.py_test_service.start_launch()`
    — this is where the launch is actually created.
  - pytest's hook order is `pytest_configure` → `pytest_sessionstart` →
    `pytest_collection*` → `pytest_runtestloop`. So the launch is created
    **before collection**.
- **Consequence**: `pytest_collection_modifyitems` (and anything that depends on
  collected `items`) runs **after** the launch already exists, so it cannot set
  launch-level name/attributes. The only reliable data source available before
  launch start is the CLI/`testpaths` path arguments (`config.args`).
- **Alternatives rejected**:
  - *Use `pytest_collection_modifyitems`* — too late; launch already created.
    (The user's prompt allowed "if supported"; it is not supported for
    launch-level data in this agent.)
  - *Use `rp_tests_attributes` / per-item attributes to describe the run* —
    those tag individual test items, not the launch; they do not make the launch
    name/attribute list readable in the launch list.

## R2 — How does `find_option` resolve each setting (precedence)?

- **Decision**: Treat precedence as **env `NAME.upper()` → `config.option.<name>`
  (if not `None`) → `config.getini(name)` → default**, and use it to (a) detect
  explicit overrides and (b) know that setting `config.option.*` before the agent
  configures will be honored.
- **Rationale**: `AgentConfig.find_option` source:
  1. `getenv(option_name.upper())` (e.g. `RP_LAUNCH`, `RP_LAUNCH_ATTRIBUTES`);
  2. `getattr(config.option, option_name, None)` when not `None`;
  3. `config.getini(option_name)`;
  4. `default`.
- **Verified facts**:
  - `rp_launch` is registered via `add_shared_option(name="rp_launch",
    default="Pytest Launch")`, which calls `parser.addini("rp_launch",
    default="Pytest Launch")` **and** `group.addoption("--rp-launch",
    dest="rp_launch")` with **no argparse default**. So `config.option.rp_launch`
    is `None` unless `--rp-launch` is passed, and the active value normally comes
    from the ini (`pytest.ini` → `Validation-Core UI Suite`).
  - `rp_launch_attributes` is an ini of `type="args"` (returns a list) plus a CLI
    `--rp-launch-attributes` (`nargs="+"`, dest `rp_launch_attributes`). So the
    configured base `env:local suite:ui` arrives as a list `["env:local",
    "suite:ui"]` from the ini.
  - `normalize_attributes` only splits strings; a list passes through unchanged
    and is otherwise used as-is.
- **Alternatives rejected**:
  - *Assume `config.option.rp_launch` defaults to `"Pytest Launch"`* — false; the
    CLI arg has no default, so it is `None` unless passed. Relying on a wrong
    default would make override-detection incorrect.

## R3 — How to detect an explicit launch-name override?

- **Decision**: Consider the name explicit when `os.getenv("RP_LAUNCH")` is set
  **or** `config.getoption("rp_launch")` is not `None`. When explicit, do not set
  a path-derived name (attributes may still be enriched).
- **Rationale**: Those are exactly the two higher-precedence sources in
  `find_option` above the ini. An explicit `--rp-launch`/`RP_LAUNCH` is a
  deliberate user choice (FR-007).
- **Alternatives rejected**:
  - *String-compare against `"Validation-Core UI Suite"`* — brittle; a user could
    legitimately pass that exact string, and the ini default could change.

## R4 — Where to inject the computed metadata?

- **Decision (primary)**: Set `config.option.rp_launch` and
  `config.option.rp_launch_attributes` inside the **existing root
  `pytest_configure`**. Because the root `conftest.py` is registered after the
  entry-point RP plugin, its `pytest_configure` runs **before** the agent's, so
  the agent's `AgentConfig` reads the values we set (via `find_option` step 2,
  `config.option.*`). This is the approach the existing code already relies on for
  `htmlpath`/`xmlpath` ("this conftest's `pytest_configure` runs before the
  built-in junitxml plugin's").
- **Decision (robust alternative, recorded for `/speckit-tasks`)**: Mutate the
  already-built `config._reporter_config.rp_launch` and `.rp_launch_attributes`
  in a `pytest_sessionstart` **hookwrapper** (code before `yield`), which runs
  after the agent's `pytest_configure` and before its `start_launch()`. This
  bypasses `find_option` entirely, so it is deterministic even if
  `RP_LAUNCH_ATTRIBUTES` env is set (env would otherwise win over
  `config.option.*`).
- **Rationale / trade-off**:
  - The primary approach uses only **public** option attributes and matches the
    user's stated "during `pytest_configure`" preference; its one edge is that an
    `RP_LAUNCH_ATTRIBUTES` **env** override would supersede our option (acceptable,
    since an explicit env override is a deliberate user choice).
  - The alternative touches the agent's private `config._reporter_config` but is
    immune to env/ini/option precedence and to plugin load-order assumptions.
  - Either way, guard with `_reportportal_enabled(config)` (and, for the
    alternative, `getattr(config, "_rp_enabled", False)` plus `hasattr`) and wrap
    in try/except.
- **Alternatives rejected**:
  - *Edit `pytest.ini` statically per run* — not dynamic; cannot react to the path
    of a given run.
  - *Set an `RP_LAUNCH` env var from conftest* — opaque, process-global side
    effect; worse than setting the config object.

## R5 — Resolving dashboard and suite-type tokens from paths (report-agnostic)

- **Decision**: Parse `config.args` (resolved path arguments; falls back to
  `testpaths = tests`). For each path, normalize separators and locate the `tests`
  segment:
  - **suite type** = the segment immediately after `tests/` (e.g. `sanity`, `ui`,
    `e2e`).
  - **dashboard** = the next segment when it ends with `_dashboard`, with the
    `_dashboard` suffix removed (e.g. `authorities_status_dashboard` →
    `authorities_status`). A file path uses its parent directory chain.
  - Collect the **set** of dashboards and the **set** of suite types across all
    args.
- **Rationale**: The repository convention is
  `tests/<suite_type>/<dashboard>_dashboard/` (verified across the existing suite
  `conftest.py` locations: `tests/sanity/authorities_status_dashboard/`,
  `tests/ui/fleet_dashboard/`, etc.). Deriving tokens algorithmically keeps
  `conftest.py` report-agnostic and avoids a hardcoded per-dashboard table
  (FR-012).
- **Name generation**: title-case the dashboard token's underscore-separated
  words, append `Dashboard`, then ` - ` + title-cased suite type
  (`authorities_status` + `sanity` → `Authorities Status Dashboard - Sanity`),
  matching the user's example.
- **Alternatives rejected**:
  - *Hardcoded `{dir: "Pretty Name"}` map* — violates FR-012 / Constitution II
    spirit (domain labels drifting into run wiring) and needs maintenance per new
    dashboard.
  - *Inspect collected items for module paths* — unavailable before launch start
    (R1).

## R6 — Multi-dashboard / multi-type / no-path behavior

- **Decision**:
  - More than one dashboard **or** zero resolvable dashboards → `dashboard:all`
    and keep the generic `Validation-Core UI Suite` name.
  - Exactly one suite type → add `type:<suite_type>`; more than one → do not add a
    single false `type:` (omit, or add each distinct type; tasks may choose, with
    "omit a single false type" as the safe default).
  - No path argument (e.g. `pytest -m sanity`) → `config.args` resolves to
    `["tests"]`; treated as full suite → `dashboard:all`, generic name.
- **Rationale**: Readability must not assert a specificity the run does not have
  (FR-003/FR-004, edge cases in the spec).
- **Alternatives rejected**:
  - *Pick the "first" dashboard when several are present* — misleading in the
    launch list; `dashboard:all` is honest.

## R7 — Preserving existing behavior and failure isolation

- **Decision**: Gate all enrichment on `_reportportal_enabled(config)`; when off,
  compute nothing. Wrap enrichment in try/except that swallows errors (mirroring
  `_push_screenshot_to_reportportal` / `_push_logs_to_reportportal`). Do not touch
  `htmlpath`/`xmlpath`, fixtures, or failure hooks.
- **Rationale**: Feature 008's contract is "opt-in, zero change when off, reporting
  never fails a test" (Constitution VI; spec FR-008/FR-010). Attributes and name
  are cosmetic metadata; a bug in derivation must never redden a run or drop an
  artifact.
- **Alternatives rejected**:
  - *Let derivation errors propagate* — could fail `pytest_configure`/sessionstart
    and abort the run; unacceptable for observability wiring.

## Summary of resolved unknowns

| Unknown | Resolution |
|--------|------------|
| Correct hook for launch-level metadata | `pytest_configure` (data from path args), not `collection_modifyitems` (R1) |
| Config precedence & override detection | env → option → ini → default; explicit = `RP_LAUNCH` env or non-`None` `rp_launch` option (R2, R3) |
| Injection mechanism | set `config.option.*` in root `pytest_configure` (primary); or mutate `config._reporter_config` in `sessionstart` wrapper (robust) (R4) |
| Token derivation | algorithmic from `tests/<suite_type>/<dashboard>_dashboard/`; no lookup table (R5) |
| Multi/zero cases | `dashboard:all`, generic name, no false single `type:` (R6) |
| Safety | enabled-gate + swallow-all try/except; artifacts untouched (R7) |

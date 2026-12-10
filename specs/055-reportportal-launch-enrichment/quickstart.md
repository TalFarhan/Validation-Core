# Quickstart: ReportPortal Launch Readability

## Files to touch

| File | Change |
|------|--------|
| `conftest.py` (repo root) | Add `_run_target_paths`, `_resolve_tokens`, `_build_launch_metadata`, and the launch-enrichment injection (inside the existing `pytest_configure`, or a `pytest_sessionstart` hookwrapper). Gate on `_reportportal_enabled`; swallow errors. |
| `pytest.ini` | *(optional)* Comment note that base `rp_launch`/`rp_launch_attributes` are enriched at runtime. Values unchanged. |
| `docs/COVERAGE_CATALOG.md` | *(optional)* Note the launch-naming/attribute convention. |

Do **not** touch `core/`, any page object, any suite `conftest.py`,
`requirements.txt`, or `docker-compose.reportportal.yml`.

## Dry check (no ReportPortal stack required)

Confirm the computed metadata without bringing up containers. A tiny inline probe
of the helpers (run from the repo root):

```powershell
python -c "import conftest, pytest; c=pytest.Config  # helpers are importable from conftest"
```

Or, preferred during tasks, add a temporary throwaway script that imports the
helpers and prints `_resolve_tokens([...])` / `_build_launch_metadata(fake_config)`
for the decision-table paths in `data-model.md`, then delete it. The acceptance is
that the printed `(launch_name, attributes)` match the decision table (e.g.
`("Authorities Status Dashboard - Sanity", ["env:local","suite:ui","dashboard:authorities_status","type:sanity"])`).

## Disabled-parity verification (must be unchanged)

```powershell
pytest tests/ui/fleet_dashboard/ -q
```

Expect: identical behavior and artifacts to today (no launch, HTML + Hebrew CSV +
JUnit XML produced). Fleet smoke MUST be 100% green (Constitution III).

## Enabled verification (live stack from feature 008)

Bring the stack up per `specs/008-reportportal-integration/` and set `RP_API_KEY`,
then:

```powershell
# Single dashboard → custom name + dashboard/type attributes
pytest tests/sanity/authorities_status_dashboard/ -m sanity --reportportal

# Full suite → generic name + dashboard:all
pytest --reportportal

# Explicit override wins
pytest tests/sanity/authorities_status_dashboard/ -m sanity --reportportal --rp-launch "Nightly Smoke"
```

In the ReportPortal UI confirm:
- Single-dashboard launch shows `Authorities Status Dashboard - Sanity` with
  attributes `env:local`, `suite:ui`, `dashboard:authorities_status`, `type:sanity`.
- Full-suite launch shows `Validation-Core UI Suite` with `dashboard:all`.
- Override run shows `Nightly Smoke`.
- Failure screenshots and logs still attach; HTML/CSV/JUnit still written.

## Done when

- Fleet smoke passes with the flag off and on.
- Single-dashboard enabled run shows the custom name and `dashboard:`/`type:` attrs.
- Full suite keeps `Validation-Core UI Suite` + `dashboard:all`.
- `--rp-launch` is respected unchanged.
- HTML, Hebrew CSV, JUnit XML, screenshots, and traces are unchanged.

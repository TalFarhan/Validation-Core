# Quickstart: Verify Unified Sanity Comparison

Run from the repository root in PowerShell. These commands are for implementation; planning does not execute the migration.

## 1. Record the Baseline

Before changing any code or tests:

```powershell
.\venv\Scripts\python.exe -m pytest --collect-only -q
.\venv\Scripts\python.exe -m pytest
```

Read the run directory from `result/latest.txt`. Save every test's `nodeid` and `status` from that run's `manifest.json` to `specs/083-unify-sanity-comparison/baseline.json`, together with the commit, working-tree state, command, and timestamp.

Check that all collected tests are present. If collection fails or the run is interrupted, resolve or rerun the affected portion before migration and document it. Existing test failures and skips are valid baseline results. Never overwrite the recorded baseline during migration.

Preserve a copy of the original source under `result/083-original/` for offline comparison, including any uncommitted source changes.

## 2. Confirm Behavioral Differences

Review [behavioral-differences.md](behavioral-differences.md). Capture original offline results before replacing helpers. Store captured inputs and outcomes in `tests/unit/data/sanity_comparison_cases.json`, and add `tests/unit/test_sanity_comparison_unification.py` to compare the shared implementation with those outcomes.

## 3. Verify the Hosen Pilot

```powershell
.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/unit/test_sanity_comparison_unification.py
.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard tests/ui/hosen_status_dashboard
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard tests/ui/fleet_dashboard
```

Compare each existing node ID with `baseline.json`. New unit tests are listed separately. Record results in `specs/083-unify-sanity-comparison/verification.md`.

Stop and present the pilot diff and verification results. Wait for explicit user approval before migrating another dashboard.

## 4. Verify Each Later Dashboard

After approval, run the offline tests and the migrated dashboard's sanity and UI tests. Compare results with the same baseline. Complete and verify one dashboard before starting the next.

When shared core readers change, also run:

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit tests/helpers/sanity_yaml tests/ui/fleet_dashboard
```

## 5. Final Verification

```powershell
.\venv\Scripts\python.exe -m pytest
git diff --check
git status --short
```

- Compare the full set of original node IDs and statuses with the baseline.
- Search Python and embedded browser scripts for escaped and literal BiDi characters, including `200e`, `200f`, `202a`–`202e`, and `2066`–`2069`. Remaining literals are allowed in `core/text.py` and as test input data.
- Use an AST check to find remaining local loading, normalization, and comparison helpers, and cross-module imports of private functions.
- Confirm that YAML reference files are unchanged and that page objects remain in their original files.

## Handling Differences

List every changed pass/fail/skip/error result with its node ID and explanation. Fix migration regressions and rerun the affected step. If an external condition caused the difference, rerun under comparable conditions. Do not rewrite the baseline or change golden data. If the fleet smoke suite already failed in the baseline, report the conflict with the constitution's 100% smoke gate and request a decision before declaring completion.

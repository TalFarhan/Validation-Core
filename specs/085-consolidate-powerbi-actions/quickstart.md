# Quickstart: Verify Consolidated Power BI Actions

Run commands from the repository root in PowerShell. Run live browser suites sequentially because they share the authenticated browser session.

## 1. Reconcile the comparison

Read [comparison.md](comparison.md). Confirm that its entries match the current working tree, including uncommitted changes. Add any newly found implementation before migrating that action.

## 2. Record the baseline

```powershell
New-Item -ItemType Directory -Force result | Out-Null
.\venv\Scripts\python.exe -m pytest tests --ignore=tests/sanity/rescue_capabilities_dashboard --junitxml=result/085-baseline-main.xml
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard --junitxml=result/085-baseline-rescue.xml
```

The rescue suite is run separately because its `conftest.py` defines `pytest_plugins`, which previously caused a full-suite collection error.

Merge both results into `specs/085-consolidate-powerbi-actions/baseline.json`, recording each test identifier and its passed, failed, error, or skipped status. If a run is interrupted, mark the baseline incomplete and run the missing tests before changing code.

## 3. Record behavior before each helper migration

Add characterization cases for the next helper to `tests/unit/test_shared_powerbi_actions.py`. Use fake browser objects to call the existing dashboard actions and record returned values, interaction sequences, and errors. Run these cases before changing that helper.

Cover every variation listed for that helper in `comparison.md`, including:

- Missing, hidden, nested, and duplicate visuals; Hebrew and English labels.
- Present and absent overlays, and dismissal failures.
- Enter, Tab, sequential typing, hidden inputs, and replaced inputs.
- Zero, negative, percentage, currency, gauge, and empty KPI values.
- Required read failures, which must fail the test.
- Secondary authentication present, absent, and failing, using fake pages only.

After migration, keep calling the same dashboard-level behavior, updating only the invocation if an internal method was removed.

## 4. Verify each delivery step

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit --junitxml=result/085-step-offline.xml
.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard --junitxml=result/085-step-fleet-smoke.xml
```

Then run the sanity and UI directories for every dashboard affected by the step. For example:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard --junitxml=result/085-authorities.xml
.\venv\Scripts\python.exe -m pytest tests/ui/mass_events_dashboard tests/ui/life_saving_guidelines_dashboard tests/ui/maya_system_dashboard tests/ui/public_shelters_dashboard tests/ui/power_outages_dashboard --junitxml=result/085-secondary-auth.xml
```

Corresponding directories exist under `tests/sanity/` and `tests/ui/`; use the directories that exist for each dashboard. Run rescue sanity tests separately. Include `tests/e2e/` when fleet or shared navigation behavior changes.

Record the comparison in `specs/085-consolidate-powerbi-actions/verification.md`. For each difference, list the test, previous result, current result, and explanation. Fix regressions or rerun under comparable conditions. Start the next dependent step only when results match the baseline. Fleet smoke tests must pass at 100%.

## 5. Check public dependencies

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit/test_core_public_imports.py
```

This test scans all of `pages/` for private core functions obtained directly, through aliases or re-exports, through module attributes, or through dynamic lookups. It also includes small self-test cases proving that each access form is detected.

## 6. Final verification

```powershell
.\venv\Scripts\python.exe -m pytest tests --ignore=tests/sanity/rescue_capabilities_dashboard --junitxml=result/085-final-main.xml
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard --junitxml=result/085-final-rescue.xml
.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard --junitxml=result/085-final-fleet-smoke.xml
git diff --check
git status --short
```

Compare every baseline test with the final results. Report newly added tests separately. Confirm that every inventory entry is verified or has a documented reason for remaining specialized, that `core/` contains no new dashboard-specific knowledge, and that HTML reports, CSV logs, screenshots, and traces are still produced.

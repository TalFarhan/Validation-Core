# Quickstart: Verify the Authorities Status Split

Run these commands from the repository root in PowerShell. Live dashboard tests require the existing portal authentication; offline unit tests do not.

## 1. Record the baseline

Before moving code:

1. Confirm that `pages/authorities_status/page.py` matches the SHA-256 recorded in [method-mapping.md](method-mapping.md).
2. Save a copy of the current working-tree file outside the repository, for example under `$env:TEMP\authorities-split-baseline\`. Include any other files that later steps may edit, such as the two unit-test files.
3. Run the existing tests and save individual results.

```powershell
$baseline = Join-Path $env:TEMP "authorities-split-baseline"
New-Item -ItemType Directory -Force -Path $baseline | Out-Null
Copy-Item pages/authorities_status/page.py (Join-Path $baseline "page.py")
Copy-Item tests/unit/test_page_reader_errors.py (Join-Path $baseline "test_page_reader_errors.py")
Copy-Item tests/unit/test_shared_powerbi_actions.py (Join-Path $baseline "test_shared_powerbi_actions.py")
(Get-FileHash pages/authorities_status/page.py -Algorithm SHA256).Hash.ToLower()

python -m pytest tests/unit tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard tests/ui/fleet_dashboard --junitxml="$baseline/baseline.xml"
```

Record the individual results in `specs/086-split-authorities-status-screens/baseline.json`.

## 2. Verify the common extraction

```powershell
python -m pytest tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard tests/ui/fleet_dashboard
```

## 3. Verify each screen migration

After moving Screen N, run its sanity test, the existing unit tests, and the Authorities Status smoke test. For Screen 1:

```powershell
python -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/ui/authorities_status_dashboard tests/unit/test_page_reader_errors.py tests/unit/test_shared_powerbi_actions.py tests/unit/test_core_public_imports.py
```

Repeat with `test_screen2_sanity.py` through `test_screen7_sanity.py` after the corresponding screen moves. If the moved screen supplies a documented cross-screen dependency, also rerun the tests for the screens that use it.

Compare each result with the baseline and record it in `verification.md` before starting the next screen.

## 4. Review the resulting structure

- Confirm every definition in [method-mapping.md](method-mapping.md) exists once in its assigned module.
- Compare moved method bodies with the saved baseline, allowing only the documented changes for public helper names and JavaScript loading.
- Compare each loaded JavaScript asset with the original decoded string.
- Confirm `AuthoritiesStatusPage` contains only its class declaration and documentation.
- Confirm imports are acyclic and cross-module imports use public names.
- Confirm sanity tests, UI tests, and golden data are unchanged.

These are one-time review activities; do not add them as new tests.

## 5. Run final regression

```powershell
python -m pytest tests/unit tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard tests/ui/fleet_dashboard --junitxml="$baseline/final.xml"
```

Expected result: every existing test has the same individual result as the baseline, and the fleet smoke suite passes at 100%. List and explain any difference. If live tests cannot run, record the step as unverified and do not treat offline tests as a substitute for the live screen tests.

## Rollback

Before each migration step, save the files that the step will change and note any files it will create. If the step regresses, restore only those saved files and remove only the files created by that step. Preserve unrelated working-tree changes.

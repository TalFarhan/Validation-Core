# Quickstart: Verify Project Navigation Changes

Run these commands in PowerShell from the repository root. Do not rename or move project files until the user has approved [name-mapping.md](name-mapping.md).

## 1. Check approval

Read the approval record in `name-mapping.md`. It must say `Approved`. Compare the current files with the mapping and check that every source exists. The only expected destination collision is the documented Credit Consumption re-export.

## 2. Record test collection

Create a temporary collection recorder outside the repository:

```powershell
$python = ".\venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$audit = Join-Path (Get-Location) "result\087-navigation"
New-Item -ItemType Directory -Force $audit | Out-Null

@'
import json, os

def pytest_collection_finish(session):
    data = []
    for item in session.items:
        data.append({
            "nodeid": item.nodeid,
            "markers": sorted({m.name for m in item.iter_markers()}),
            "fixtures": sorted(getattr(item, "fixturenames", [])),
        })
    with open(os.environ["NAV_COLLECTION_OUT"], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
'@ | Set-Content -Encoding utf8 (Join-Path $audit "nav_collect.py")

$env:PYTHONPATH = "$audit;$(Get-Location)"
```

Define this function in the same PowerShell session:

```powershell
function Collect-Tests([string]$Label) {
    $env:NAV_COLLECTION_OUT = Join-Path $audit "$Label.json"
    if (Test-Path $env:NAV_COLLECTION_OUT) {
        Remove-Item $env:NAV_COLLECTION_OUT
    }
    & $python -m pytest --collect-only -q tests -p nav_collect
    if ($LASTEXITCODE -ne 0) {
        throw "Collection failed for $Label"
    }
    if (-not (Test-Path $env:NAV_COLLECTION_OUT)) {
        throw "Collection output missing for $Label"
    }
}
```

1. Save the output and exit code of the initial, unmodified collection. During planning, this collected 652 tests and failed because the rescue conftest registered a plugin outside the root.
2. After approval, move only that rescue plugin registration to the root conftest.
3. Run `Collect-Tests "before"`. This must succeed and include the rescue tests.
4. Run offline tests and save their individual results:

```powershell
& $python -m pytest tests/unit tests/helpers/sanity_yaml/test_engine.py tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py --junitxml="$audit\before-offline.xml"
```

Also record baseline results for live suites when the portal and database are available. Use the same environment and data for subsequent comparisons.

## 3. Verify each migration step

After each approved step:

```powershell
Collect-Tests "after"
```

Compare collections:

```powershell
@'
import json, os, sys
from pathlib import Path

audit = Path("result/087-navigation")
before = json.loads((audit / "before.json").read_text(encoding="utf-8"))
after = json.loads((audit / "after.json").read_text(encoding="utf-8"))
mapping = json.loads(Path("specs/087-improve-project-navigation/name-mapping.json").read_text(encoding="utf-8"))

files = {r["old"]: r["new"] for r in mapping["files"]}
splits = {
    (s["old"], test): s["new"]
    for s in mapping["splits"]
    for test in s["tests"]
}

def candidates(nodeid):
    path, sep, rest = nodeid.partition("::")
    func = rest.split("[", 1)[0].split("::")[-1]
    target = splits.get((path, func), files.get(path, path))
    result = [nodeid]
    if target and target != path:
        result.append(target + sep + rest)
    return result

actual = {r["nodeid"]: r for r in after}
errors = []
matched = set()
final = "--final" in sys.argv

for row in before:
    options = candidates(row["nodeid"])
    if final:
        options = [options[-1]]
    found = [n for n in options if n in actual]
    if len(found) != 1:
        errors.append(f"{row['nodeid']}: expected one match, found {found}")
        continue
    n = found[0]
    if n in matched:
        errors.append(f"Duplicate match: {n}")
    matched.add(n)
    if row["markers"] != actual[n]["markers"]:
        errors.append(f"Markers changed: {row['nodeid']} -> {n}")
    if row["fixtures"] != actual[n]["fixtures"]:
        errors.append(f"Fixtures changed: {row['nodeid']} -> {n}")

if len(before) != len(after):
    errors.append(f"Count changed: {len(before)} -> {len(after)}")
if len(actual) != len(after):
    errors.append("Duplicate node IDs in final collection")
for n in sorted(set(actual) - matched):
    errors.append(f"Unexpected test: {n}")

print(f"Before: {len(before)}; after: {len(after)}")
if errors:
    print("\n".join(errors))
    sys.exit(1)
print("Collection matches one-to-one.")
'@ | Set-Content -Encoding utf8 (Join-Path $audit "compare_collection.py")

& $python (Join-Path $audit "compare_collection.py")
```

For the final check, add `--final` to require every test to be at its final destination.

Run the affected offline tests after each step. When a dashboard's pages or navigation change, run the fleet regression gate at its current location.

## 4. Final verification

```powershell
Collect-Tests "after"
& $python (Join-Path $audit "compare_collection.py") --final

& $python -m pytest tests/unit --junitxml="$audit\after-offline.xml"
& $python -m pytest tests/ui/fleet/
(Get-Content conftest.py).Count
& $python -m pytest --trace-config --collect-only -q tests/unit/test_load_budget.py
git status --short
git diff --cached --name-status -M
git check-ignore scripts/probes/_probe_credit_titles.py
```

Expected results:

- Full collection succeeds, and the before and after counts are equal.
- Every collected test maps to exactly one final test with the same markers and fixtures.
- Root `conftest.py` has at most 330 lines, or at most half of the line count recorded immediately before implementation.
- Reporting, browser, diagnostics, and sanity-filter plugins are each loaded once.
- Tracked moves appear as renames or as corresponding staged deletions and additions. The local probe remains ignored.
- The fleet regression gate and the full suite have no new failures compared with the 087 baseline.

## 5. Manual checks

1. For each dashboard, start from the README and open its main page, data, and tests.
2. Confirm the README identifies Fleet as database and golden YAML, Alerts Analysis as golden YAML with a disabled database check, and the five smoke-only dashboards as having neither.
3. Check every local README link and every test-folder description.
4. Search active code, container configuration, and current documentation for old paths listed in the mapping.
5. Confirm reference data files are byte-for-byte unchanged after moving.
6. Import the relocated scripts without executing database imports or live browser probes, and verify their resolved input and output paths.
7. Check report manifests for a single-dashboard run and a mixed run. Confirm dashboard attribution and that screenshots, traces, CSV, HTML, and optional video are still produced.
8. Collect one dashboard's tests and confirm that unrelated dashboard pages and database clients are not imported by global test setup.
9. List and explain every difference in individual test results.

Clean up the temporary environment variables when finished:

```powershell
Remove-Item Env:NAV_COLLECTION_OUT -ErrorAction SilentlyContinue
Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
```

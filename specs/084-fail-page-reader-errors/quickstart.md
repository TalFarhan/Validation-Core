# Quickstart: Verify Explicit Page Reader Failures

## 1. Review the inventory

Read [inventory.md](inventory.md) before changing code. Confirm that the current source still matches the listed handlers. Reconcile any differences before starting the affected increment.

## 2. Record the baseline

From the repository root in PowerShell:

```powershell
.\venv\Scripts\python.exe -m pytest tests --junitxml=result/084-baseline.xml
```

Copy the resulting per-test outcomes and the path of the printed `manifest.json` into `specs/084-fail-page-reader-errors/baseline.json`. Record passed, failed, error, and skipped outcomes separately. If the run is interrupted, mark the baseline incomplete and rerun the missing suites. Preserve unrelated working-tree changes.

## 3. Run offline checks

Implementation adds `tests/unit/test_page_reader_errors.py`. Run it after each increment:

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit tests/helpers/sanity_yaml --junitxml=result/084-offline.xml
```

The new tests use fake browser objects and must cover:

1. A successful read, including zero, false, empty text, and an empty collection.
2. A transient Playwright timeout followed by a successful retry.
3. Persistent browser failure, which raises with the reader, target, and original cause.
4. A parsing error, which fails without retrying.
5. A closed browser, which fails without being treated as optional UI.
6. An unreadable row, which fails the complete collection.
7. An absent optional overlay or spinner, which continues, and a present spinner that never disappears, which fails.
8. Cleanup failure, which preserves the original read error.
9. Callers that previously skipped or omitted checks, which now fail.
10. Existing callers of `BasePage.retry_with_backoff`, which retain their behavior.

## 4. Run dashboard checks in delivery order

```powershell
# Authorities status
.\venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard tests/ui/authorities_status_dashboard --junitxml=result/084-authorities.xml

# Hosen status
.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard tests/ui/hosen_status_dashboard --junitxml=result/084-hosen.xml

# Fleet
.\venv\Scripts\python.exe -m pytest tests/sanity/fleet_dashboard tests/ui/fleet_dashboard tests/e2e --junitxml=result/084-fleet.xml

# Fleet smoke gate after shared or navigation changes
.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard --junitxml=result/084-fleet-smoke.xml
```

For each remaining dashboard, run its corresponding directories under `tests/sanity/` and `tests/ui/`. After shared-core changes, run all dependent dashboard suites.

## 5. Compare results and record findings

Compare each run with the baseline by pytest node ID. Write the comparison to `specs/084-fail-page-reader-errors/verification.md`.

For every newly failing test, add an entry to `specs/084-fail-page-reader-errors/findings.md` containing:

- Test ID and delivery step.
- Previous and current result.
- Reader, target, and original error.
- Whether it is an exposed read failure, a regression introduced by the change, or an environment problem.
- Links to the report, screenshot, and trace.
- Open or resolved status.

Also record tests that changed from skipped to failed. Leave newly failing tests failing. Fix implementation regressions in the changed error handling; do not weaken assertions, edit reference data, or add skips.

## 6. Final checks

Run the full suite again:

```powershell
.\venv\Scripts\python.exe -m pytest tests --junitxml=result/084-final.xml
git diff --check
git status --short
```

Rescan `pages/` and `core/` and reconcile every remaining broad handler with the inventory. Confirm that no source file was split, moved, or renamed, and that the existing HTML, CSV, screenshot, and trace artifacts are still produced.

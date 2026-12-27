# Contract: Project Layout and Commands

## Naming

| Content | Contract |
| --- | --- |
| Main dashboard page | `pages/<id>/page.py` |
| Additional screen | `pages/<id>/<screen>_page.py` or `pages/<id>/screen<N>.py` |
| Dashboard data | `data/<id>/` |
| Database client | `db/clients/<id>.py` |
| Browser tests | `tests/{ui,sanity,e2e}/<id>/test_*.py` |
| Offline tests | `tests/unit/test_*.py` |
| Maintenance scripts | `scripts/` |
| Diagnostic probes | `scripts/probes/` |

The approved [name mapping](../name-mapping.md) defines every migration. Public page classes and methods retain their names and behavior.

## Test commands

Run from the repository root.

| Purpose | Command |
| --- | --- |
| Collect all tests | `python -m pytest --collect-only -q tests` |
| Fleet regression gate | `python -m pytest tests/ui/fleet/` |
| Dashboard golden tests | `python -m pytest tests/sanity/<id>/` |
| Dashboard database tests | `python -m pytest tests/e2e/<id>/` |
| Offline tests | `python -m pytest tests/unit/` |
| Existing marker selection | `python -m pytest -m sanity`, `-m data`, `-m regression`, or `-m db_parity` |
| Video | `python -m pytest --video ...` |
| Sanity tag | `python -m pytest --sanity-tag <tag> ...` |
| ReportPortal | `python -m pytest --reportportal ...` |

Existing markers and skip conditions remain unchanged.

## Script commands

| Command | Contract |
| --- | --- |
| `python scripts/import_excel_to_sql.py` | Import `data/raw/*.xlsx` into SQL Server, replacing the corresponding tables, as root `db.py` did |
| `python -m scripts.import_excel_to_sql` | Equivalent module invocation |
| `python scripts/probes/_probe_credit_titles.py` | Local diagnostic probe; writes `result/_probe_credit_titles.json` |

Both scripts resolve the repository root independently of their new directory depth.

## Reporting

For a test under `tests/<category>/<id>/`, where category is `ui`, `sanity`, or `e2e`:

- The dashboard identifier is `<id>`.
- Diagnostic artifacts are stored under `result/runs/<stamp>/<id>/<screen>/<test>/`.
- A run targeting one dashboard and one category retains the launch name `<Dashboard> Dashboard - <Category>`.
- ReportPortal attributes retain `dashboard:<id>` and `type:<category>`.
- Explicit `RP_LAUNCH`, `--rp-launch`, and explicit report output options retain their existing precedence.

## README

The README contains one row per dashboard with:

1. Portal display name.
2. Canonical identifier.
3. Database validation status.
4. Golden YAML validation status.
5. Links to existing pages, data, and tests.

It also documents project structure, test categories, setup, execution, scripts, adding a dashboard, and the requirement to update the README when these change. Link to the approved mapping for users who have saved commands using old paths.

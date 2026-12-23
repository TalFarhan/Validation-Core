# Quickstart: Marsal Category Row Pair Read

Checkout stays on the current branch. Implementation ran on `fix/marael` and did not switch branches. The feature directory is `specs/081-marsal-row-pair-read`.

## What this slice changes

- `pages/marsal/page.py` — pair an untitled category card with the number painted on that card, and keep a chart row on its own bar.

`core/`, `data/marsel/db_sanity.yaml`, `yaml_screen.py`, and the Marsal sanity test stay as they are.

## Gate

```powershell
.\.venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/ -m sanity -v
```

The passing run is `result/runs/20261223_131516`. `שינוע` reads `0`. The six category values match `0`, `5`, `0`, `0`, `0`, `0`. The golden comparison finishes.

## Fleet smoke

`core/` has no diff. Fleet smoke is not required.

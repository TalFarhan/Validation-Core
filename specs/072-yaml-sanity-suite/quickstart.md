# Quickstart: YAML Sanity Suite

Planning does not run these commands. They are the gates for implementation.

From the repo root, with the project virtualenv:

```powershell
.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -v
```

That command does not open a browser. It checks the walker and
`data/rescue/db_sanity.yaml`.

After `label` captions are in the golden file:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -v
```

One tab:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k mihaletz_02 -v
```

One tag, once a block sets `tags`:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity --sanity-tag screen_1 -v
```

Rescue freshness, because the page class is edited:

```powershell
.\venv\Scripts\python.exe -m pytest tests/ui/rescue_capabilities_dashboard/ -m sanity -v
```

A data failure includes the YAML path, `expected`, `actual`, and
`context` (screen, tab, applied filters). A schema failure names the
YAML path and the rule and does not include a UI value.

Session prerequisites are the same as the other sanity suites:
`LOGIN_URL`, `AUTH_FILE`, `MANUAL_LOGIN`, and `HEADLESS`.

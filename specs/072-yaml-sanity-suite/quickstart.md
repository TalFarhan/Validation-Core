# Quickstart: YAML Sanity Suite

Planning does not run these commands. They are the gates for implementation.

From the repo root, with the project virtualenv:

```powershell
.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -v
```

That command does not open a browser. It checks the walker and
`data/rescue/db_sanity.yaml`.

The browser gate expects the contracted view shape: `views.drilldown`,
`views.total`, and representation `percentage: 1`. Labels are already
in the file.

After that shape is restored:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -v
```

One tab:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k mihaletz_02 -v
```

This amendment, after the Smart Filter edit in
`pages/rescue_capabilities/page.py`, runs the five nodes once. It does
not run the full-screen command above, the one-tab command, or the
freshness command below.

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k "summary_cards or tabs-saar or tabs-mihaletz_02 or graph_1_2026 or graph_2_2027" -v
```

Pass means all five nodes get past filter application. The district
chip is `מחוז דרום`, then the sub-district chip is `נפת הבשור`, and
the canvas is no longer the unfiltered `17,243`. If a node fails,
stop. Report the stage line and the clicked box. Do not invent a
selector in that run. A filter failure uses `actual=missing` with
`stage` of `input`, `option`, or `chip`. `stage=option` includes the
clicked shell box as `x,y,width,height`.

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

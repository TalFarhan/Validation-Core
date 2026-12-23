# Contract: Load budget

Page, session, and report appearance. Not a click budget.

## Settings

```text
LOAD_TIMEOUT_MS = int(environment or "120000")
DEFAULT_TIMEOUT          unchanged
DASHBOARD_LOAD_SLA_MS    unchanged
```

## Session context

```text
context.set_default_navigation_timeout(LOAD_TIMEOUT_MS)
context.set_default_timeout(DEFAULT_TIMEOUT)
```

`page.goto` for the portal, the catalog URL, and the report URL therefore waits the load budget. A locator click that omits `timeout` still waits `DEFAULT_TIMEOUT`.

## Steps that use the load budget

| Step | Where | Failure |
|---|---|---|
| Portal, catalog, or report navigation | `page.goto` via the context navigation timeout | `LoadTimeoutError` |
| Catalog search box visible, including after the catalog URL | `ReportShell._open_all_products_catalog` | `LoadTimeoutError` |
| Catalog result visible | `ReportShell` catalog search | `LoadTimeoutError` |
| Dashboard iframe, when the caller does not pass a shorter timeout | `ReportShell._wait_for_dashboard_iframe` | `LoadTimeoutError` when the caller is a load step that cannot continue |
| Report-ready locator after navigation | `ReportShell.navigate` | `LoadTimeoutError` |
| SSO popup appearance and popup document load | `ReportShell` auth | `LoadTimeoutError` when the popup never loads |
| Report render (spinner gone) | `PortalPage.assert_dashboard_loaded` | Existing dashboard failure, caused by the load timeout |

The catalog search-box wait must not use `min(DEFAULT_TIMEOUT, 20000)`.

## Steps that do not use the load budget

| Step | Budget |
|---|---|
| "Already open?" iframe and ready probes that pass 400, 1000, 1500, or 3000 | The passed value |
| Login button `click` | 5000 |
| Catalog search click, fill, and Enter | Action budget |
| Right-click, menu, show-as-table click, grid read | Action budget (`VisualTable._timeout`) |
| Date textbox Enter | Action budget, short press timeout |
| Fleet SLA comparison | `DASHBOARD_LOAD_SLA_MS` |

`reload_and_measure_ready_ms` keeps short polls. It may give up at the load budget, then the test still compares elapsed time to the unchanged SLA.

## Failure text

```text
[LOAD_TIMEOUT] <description> — לא הופיע בזמן (תקציב=<ms>, צעדים=<steps>ms). ...
```

The description names the step (`portal navigation`, `catalog`, `session`, or `report ready`). The message does not contain `right_click_target`, `context_menu`, `show_as_table_click`, or `read_grid`.

## Out of scope

Domain pages that set `self.timeout = 120_000` are not migrated and are not raised further.

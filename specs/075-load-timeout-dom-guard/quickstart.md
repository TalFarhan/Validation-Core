# Quickstart: Load Budget and Interaction Guard

Planning only. Implementation is `/speckit-tasks` then `/speckit-implement`.

## What changes

Portal, catalog, session, and report-ready waits use a 120 second load budget. Clicks, menus, date Enter, and grid reads stay on the 30 second action budget. A chart right-click stays inside the visual, below its title. An in-bounds `rect.tooltip-overlay` can be worked around only when the menu then shows exact `הצג כטבלה` or `Show as a table`. A replaced date field or grid is resolved again. A visible chart that fails names the step, the selector, and the cause.

## Gates

From the repository root. Unit tests do not need the portal:

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit/test_load_budget.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py -q
.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q
```

When a portal session is available:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/test_portal_navigation.py -m sanity -v
.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard/test_screen2_sanity.py tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v
```

`tests/unit/test_load_budget.py` and `tests/unit/test_visual_table_hit.py` do not exist until implementation. The bounds file and the live tests exist today.

## How to read a failure

| Message | Meaning | Next edit |
|---|---|---|
| `[LOAD_TIMEOUT]` and portal, catalog, session, or report ready | The page did not arrive inside 120 seconds. | Environment or the load setting. Do not lengthen a click. |
| `right_click_target` | The plot was outside the visual, hidden, or only a chart mark was under the pointer. | The hit rule or the host selection. Do not raise the action budget. |
| `context_menu` | The menu did not offer exact `הצג כטבלה` or `Show as a table`. The hit label says what was under the pointer. | The click point. Do not read rows from that menu. |
| `show_as_table_click` | The item was clicked and the table did not take its place. | The menu confirmation. |
| `read_grid` | No live `grid` / `table` / `treegrid` after one re-resolve. | The grid lookup. Do not return `[]`. |
| `title: ""` or `ui=''` on a chart that is on screen | The old swallow is still in place. | The Hosen read must raise the step above. |

Screen 2 and Screen 3 still match `data/hosen/db_sanity.yaml` when the read succeeds. That file is not part of the edit. The fleet SLA value is not part of the edit.

## Checkout

The git branch stays `test/rescue-dashborad`. The spec directory is `specs/075-load-timeout-dom-guard`. Spec 074 is the earlier chart-read guard and is not part of this edit.

# Quickstart: Chart Show-as-a-Table Read Guard

Planning only. Implementation is `/speckit-tasks` then `/speckit-implement`.

## What changes

`VisualTable.read_rows` checks that the right-click target is visible and inside the intended visual, confirms `הצג כטבלה` / `Show as a table`, and confirms a grid before reading rows. A miss logs the step, the selector, and the cause, and raises. Hosen `final_resilience_score` uses a plot inside its chart host and no longer stores a failed read as an empty title.

## Gates

From the repository root:

```powershell
.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_rows.py tests/unit/test_visual_table_bounds.py -q
.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v
.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q
```

The unit file `tests/unit/test_visual_table_bounds.py` does not exist until implementation. The other two paths exist today.

## How to read a failure

A bad open names one step:

| Step | Meaning |
|---|---|
| `right_click_target` | The `svg`, `canvas`, or visual body was hidden, had no box, or sat outside the intended visual. Nothing was right-clicked. |
| `context_menu` | The menu did not offer a visible, enabled `הצג כטבלה` or `Show as a table`. |
| `show_as_table_click` | The item was clicked and the table did not take its place. |
| `read_grid` | No `grid` / `table` / `treegrid` with a data cell appeared before row collection. |

The same line is in the log and in the assertion. `graphs.final_resilience_score.title: ui=''` means the old catch is still in place.

Screen 3 still matches `data/hosen/db_sanity.yaml` when the chart opens. That file is not part of the edit.

## Checkout

The git branch stays `test/rescue-dashborad`. The spec directory is `specs/074-chart-table-read-guard`. Spec 073 is the Marsal dropdown and is not part of this work.

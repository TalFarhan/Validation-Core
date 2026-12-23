# Data Model: Marsal Dependent Filter Settle

No new stored entity. The golden file remains `data/marsel/db_sanity.yaml`. This slice decides when a sidebar filter is ready to bind and how a failed bind is reported.

## Filter entry (unchanged)

Each item of `dashboard.right_sidebar.filters` is a mapping:

| Key | Role |
|-----|------|
| `id` | Path segment in `dashboard.right_sidebar.filters[<id>]`. The reported failure is `sub_district`. |
| `label` | Visible caption. The page matches this text. It is not the combobox accessible name. Current labels stay `מחוז`, `נפה`, `רשות`, `דסקים`, `סטטוס בקשה`, `סטטוס צורך`. |
| `selected_value` | Value `Slicer.select` applies when the dropdown does not already show it. District stays `מחוז דן`. `sub_district` stays `הכל`. `null` skips the entry. |

The page never loads this file. The sanity helper loads `dashboard` and passes the block into `apply_dashboard_filters`. No key is added. Live field names are not YAML fields.

## Caption and dropdown (unchanged lookup)

| Fact | Rule |
|------|------|
| Caption | Visible `span.textRun` whose folded text equals the YAML `label` |
| Dropdown | Visible `div.slicer-dropdown-menu[role="combobox"][data-testid="slicer-dropdown"]` in the nearest ancestor with exactly one such control |
| Accessible name | That dropdown's live `aria-label`, passed to `Slicer` as `role_name` |
| Date control | `aria-label="SlicerDate"` is not a filter dropdown |

## Filter readiness

| Field | Meaning |
|---|---|
| Label visible | A visible caption for the YAML `label` |
| Dropdown visible | The paired filter dropdown is visible and has a non-empty `aria-label` |
| Actionable | The caption and dropdown can be bound: `_filter_dropdown_name` returns a live name, and the combobox for that name can be located |
| Budget | `self.timeout` (`DEFAULT_TIMEOUT`) |
| Idle | Spinner hidden and report ready locator visible. Idle is not readiness. |

State of one filter bind:

1. **Refreshing** — a previous filter or the date range has changed, and the dependent dropdown may be hidden or unpaired.
2. **Ready** — caption and dropdown are visible and actionable. `_slicer_for` may bind.
3. **Bound** — `Slicer` is constructed with the live `aria-label`.
4. **Rejected** — the deadline ends with no live name. Raise the existing anchor and keep the last error.

## Lookup attempt

| Field | Meaning |
|---|---|
| Attempt | One pass of the existing caption-to-dropdown walk |
| Miss | Empty name, hidden dropdown, multi-dropdown ancestor, or evaluate error |
| Last error | The most recent miss, kept for debugging |
| Success | Non-empty live `aria-label` |

## Pointer after select

| Field | Meaning |
|---|---|
| Open list | Dropdown listbox after `Slicer.select` |
| Hover | Pointer still on the visual, which can show the Power BI toolbar |
| Dismissed | Escape has closed the list, and the mouse is on a neutral point off the visual |

## Relationships

- One date-range apply can refresh the first sidebar filter.
- One district apply can refresh the next sidebar filter.
- One ready filter produces one live `aria-label` for `Slicer`.
- One successful select is followed by one pointer dismissal before the next bind.
- `_read_filter_values` binds the same filters after apply and uses the same retrying `_slicer_for`.

# Data Model: Marsal Filter Dropdown

**Date**: 2026-12-16 | **Source**: `data/marsel/db_sanity.yaml` key `dashboard.right_sidebar.filters`

The page never loads this file. The sanity helper loads `dashboard` and passes the block into `apply_dashboard_filters`. This pass does not change any leaf. It names the filter entries and the two DOM nodes that locate each one.

## Filter entry (unchanged)

Each item of `dashboard.right_sidebar.filters` is a mapping:

| Key | Role |
|-----|------|
| `id` | Path segment in `dashboard.right_sidebar.filters[<id>]`. District is `district`. |
| `label` | Visible caption. District is `מחוז`. The page matches this text. It is not the combobox accessible name. |
| `selected_value` | Value `Slicer.select` applies when the dropdown does not already show it. District is `מחוז דן`. `null` skips the entry. The current file has a string on every entry. |

The six ids, in YAML order, are `district`, `sub_district`, `authority`, `desks`, `request_status`, `need_status`. Their labels stay `מחוז`, `נפה`, `רשות`, `דסקים`, `סטטוס בקשה`, `סטטוס צורך`.

No key is added. `MahoznamePQR` is not a YAML field.

## Caption

| Fact | Rule |
|------|------|
| Element | Visible `span.textRun` |
| Text | Folded text equals the folded YAML `label`. The match is exact. `מחוז` does not match `מחוז דן` or `מחוזות`. |
| Fold | The page's existing `_fold` / `_quote_variants` |
| Several matches | Keep the span whose ancestor contains exactly one filter dropdown |

## Filter dropdown

The dropdown is not a YAML field.

| Fact | Rule |
|------|------|
| Element | `div.slicer-dropdown-menu` |
| Role | `combobox` |
| Test id | `data-testid="slicer-dropdown"` |
| Where | Nearest ancestor of the caption that contains exactly one visible dropdown of this kind |
| Accessible name | That element's `aria-label`, passed to `Slicer` as `role_name` |
| District | The live `aria-label` is `MahoznamePQR`. The page reads it. |
| Date control | `aria-label="SlicerDate"` is not a filter dropdown |

An ancestor that contains more than one filter dropdown is not this container. The caption then has no dropdown, and the filter raises the anchor.

## State of one filter apply

1. `selected_value` is a string. Otherwise the entry is skipped.
2. The caption and its one dropdown are resolved. Otherwise the method raises `dashboard.right_sidebar.filters[<id>]: העוגן לא נמצא ולכן הבלוק לא נבדק`.
3. The combobox is visible under the discovered accessible name. Otherwise the same anchor is raised.
4. When the shown text does not contain `selected_value`, `Slicer.select` sets it, Escape is pressed, and the dashboard idle wait runs.

`date_range`, `brand`, KPI values, and the rest of `dashboard` stay on their current readers. Their leaves are outside this model.

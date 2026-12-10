# Data Model: Marsal Dashboard YAML Sanity

**Date**: 2026-12-08 | **Source**: `data/marsel/db_sanity.yaml` key `dashboard`

The page never loads this file. The helper loads it and passes the mapping
into `apply_dashboard_filters` and `read_dashboard`. Leaf values stay in the
file. This document names keys, types, and which fields are locators,
measures, or presence checks. It does not copy the golden numbers.

## File fix

`charts_panel` is a sequence. `bottom_action` is moved out of that sequence
to a sibling key under `dashboard`. After the move:

- `dashboard.charts_panel` is a list of six visual mappings.
- `dashboard.bottom_action` is one mapping: `id`, `label`, `type`.
- No leaf value changes.

## Locator keys (not compared)

`title`, `label` (when it names a control or visual), `id`, `chart_type`,
`type`, `direction`, `theme`, `table_columns`.

`dashboard.title` and `dashboard.direction` are metadata. Opening the report
uses `MarsalPage.navigate` and the existing catalog term. The walk does not
assert `title` or `direction`.

## Measure keys (compared as numbers)

`value`, `total`, `percentage`.

Thousand separators, spaces, and a trailing `%` are ignored.
`percentage` is numeric. `0` is a real value.

## Other compared leaves

- `brand.name`, `brand.subtitle`: visible text, quotes folded.
- `date_range.start_date`, `date_range.end_date`: text read back from the two inputs.
- `filters[].selected_value`: text read back from the control. `null` is absent from the compare.
- `has_info_icon`: boolean.
- The string `X`, if a leaf is ever `X`: non-empty, and not `NaN` or `Error`.

## Row identity

On a row inside `items`, `breakdown`, `metrics`, or `data`, the identity is
every key other than `value`, `total`, or `percentage`. The current file uses
`category`, `source`, `owner`, `label`, `sub_resource`, `desk_type`,
`segment`, and `week`. `week` is numeric. The helper does not hardcode this
list; it takes whatever keys the row has.

Extra rows returned by the UI do not fail. A golden identity that is absent
fails as a missing anchor.

## `dashboard` children

### `right_sidebar`

| Key | Shape | Read |
|-----|--------|------|
| `brand` | `name`, `subtitle` | Visible text. Both compared. |
| `reset_filters_button` | `label` | Visible control. Not clicked. `label` not compared. |
| `date_range` | `label`, `start_date`, `end_date` | Applied before the read, start then end. Values read back. `label` locates. |
| `filters` | list of `id`, `label`, `selected_value` | Applied in list order after the dates. `id` and `label` locate. `selected_value` read back. `null` skipped. |
| `navigation_buttons` | list of `id`, `label` | Each label is a visible control. Not clicked. |

Current filter order, by `id`: `district`, `sub_district`, `authority`,
`desks`, `request_status`, `need_status`. All six `selected_value` leaves
are strings. None is `null`.

### `top_kpis` (list)

| `id` | Dispatch |
|------|----------|
| `total_supplied_resource_items` | `metric_card` with `value`. `KPI` by `title`. Compare `value`. |
| `requests_urgency` | `chart_type` only. Presence: title visible, visual non-empty. No invented points. |
| `resource_categories_summary` | `items`. No `title`. Each row identity is `category`. Compare `value`. |
| `total_org_collaborations` | `metric_card` with `value` and `theme`. `KPI` by `title`. Compare `value`. Skip `theme`. |

### `requests_status_panel`

| Key | Dispatch |
|-----|----------|
| `total_requests_in_system` | `title` locates. Compare `total`. `breakdown` rows identity `source`, measure `value`. |
| `handled_requests` | `title` locates. Compare `value` and `percentage`. `metrics` rows identity `label`, measure `value`. |
| `handled_by_owner` | `items` rows identity `owner`, measures `value` and `percentage`. |
| `status_counters` | List of cards. `title` locates. Compare `value`, and `percentage` when the item has it. |
| `requests_by_authority_map` | `chart_type` only (`filled_map`). Presence. No invented municipalities. |
| `completion_outcomes` | List of cards. `title` locates. Compare `value`. `has_info_icon: true` requires a visible info control inside the card. |

### `charts_panel` (list of six)

| `id` | Dispatch |
|------|----------|
| `resources_by_category` | `data` and `table_columns`. `VisualTable.read_rows` by `title`. Row identity `category`, measure `total`. |
| `most_consumed_resources_weekly` | `data`, no `table_columns`, `chart_type` treemap. `Chart.read` by `title`, then `VisualTable.read_rows` if the categories do not cover the golden identities. Identity `sub_resource`, measure `value`. |
| `total_demanded_resources` | `data` and `table_columns`. `VisualTable.read_rows`. Identity `sub_resource`, measure `total`. |
| `assignment_to_desks` | `data` and `table_columns`. `VisualTable.read_rows`. Identity `desk_type`, measure `total`. |
| `requests_by_segmentation` | `data`, no `table_columns`. `Chart.read`, then `VisualTable.read_rows` on a miss. Identity `segment`, measure `total`. |
| `requests_count_by_week` | `data`, no `table_columns`, `chart_type` line. `Chart.read`, then `VisualTable.read_rows` on a miss. Identity `week` (numeric), measure `value`. |

`table_columns` is the header pair used to pick cells. It is not compared
as its own list. The reader places cell text under the golden row's identity
key and measure key.

### `bottom_action`

`id`, `label`, `type`. Visible control matched by `label`. Not clicked.
`type` is not compared.

## Dict returned by `read_dashboard`

Same keys as `dashboard`, minus pure metadata the walker does not echo
(`title`, `direction`, `theme`, `table_columns`, `chart_type`, `id` except
where needed to identify a list item). List items keep their `id` so the
path can name them.

Presence-only visuals (`requests_urgency`, `requests_by_authority_map`) are
present without a `data` list. A button node is present only after the
control is visible. A missing node is omitted. The helper treats an omitted
data node, an omitted button, and a missing golden row as a missing anchor.

Filter and date leaves are the strings read from the controls, not a copy
of the golden file made without looking.

## State

This slice has no multi-step UI state machine. The only order is:

1. Report open (`navigate`).
2. Spinner hidden.
3. `start_date` applied, spinner hidden.
4. `end_date` applied, spinner hidden.
5. Each filter in list order, spinner hidden after each, previous selections still shown.
6. One read.
7. One compare.

Reset, navigation buttons, and `bottom_action` are not transitions. No
destination screen is in the block.

## Validation rules

- A golden `null` is not applied and not compared.
- A golden number that the UI paints as empty, `NaN`, `Error`, or a different number fails. The YAML leaf stays.
- A missing anchor does not invent a zero.
- Quote folding applies to identity match and to string compare. It does not change the file.

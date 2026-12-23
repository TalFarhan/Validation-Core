# Data Model: Load Budget and Interaction Guard

No persisted store. These are the values the session, the shell, and the visual reader pass. Golden YAML is an input the Hosen tests already load. This slice does not change its shape.

## Load budget

Time for a page, session, or report to appear.

| Field | Rule |
|---|---|
| Setting | `LOAD_TIMEOUT_MS` |
| Default | 120000 milliseconds |
| Override | Environment variable `LOAD_TIMEOUT_MS` |
| Consumers | Session navigation timeout. Catalog search-box and catalog-result waits. Iframe wait when no shorter probe was passed. `navigate` report-ready wait. SSO popup load and auth-popup wait. Portal report-render wait. |
| Failure | `LoadTimeoutError`. The message starts with `[LOAD_TIMEOUT]`. |

`DEFAULT_TIMEOUT` and `DASHBOARD_LOAD_SLA_MS` are not fields of this budget.

## Action budget

Time for one click, menu, date commit, or grid read.

| Field | Rule |
|---|---|
| Setting | `DEFAULT_TIMEOUT` |
| Current local value | 30000 milliseconds in `.env` |
| Consumers | `context.set_default_timeout`. `BasePage.timeout`. `VisualTable._timeout` unless the caller passed `timeout_ms`. Date `press("Enter")`. |
| Not a consumer | `LOAD_TIMEOUT_MS` |

A short probe (400, 1000, 1500, 3000, or 5000 milliseconds) is a separate explicit timeout. It is not stretched to either budget.

## Click target

The locator that may receive the right-click.

| Field | Rule |
|---|---|
| Kind | `svg`, `canvas`, chart host, or visual body |
| Box | Positive width and height, inside the intended visual, slack 8px (`target_within_bounds`) |
| Vertical place | Below that visual's title. The page enforces this when it picks the plot. Samples stay inside the chosen box. |
| Source | The host locator. Not a document-wide `svg, canvas` search. |

## Hit sample

One point inside the click target.

| Field | Rule |
|---|---|
| `kind` | `clear`, `covered`, `child`, `outside`, or `none` from the existing hit probe |
| `hit` | Tag and up to three class tokens, such as `rect.tooltip-overlay` |
| Action | `click` when `clear`. `overlay` when `covered` and `hit` contains `tooltip-overlay`. `reject` for `child`, `outside`, `none`, or any other cover. |

A `reject` sample has no click. An `overlay` sample may be clicked only when its box is inside the target.

## Show-as-table command

| Field | Rule |
|---|---|
| Labels | Exact `הצג כטבלה`, then exact `Show as a table` |
| Ready | Visible and enabled |
| Proof | The menu after the right-click contains that item. Any other menu is `context_menu` and names the hit. |

## Live control

A node that Power BI may replace during the action.

| Field | Rule |
|---|---|
| Date textbox | Hosen geographic input for one caller-supplied label. Resolved immediately before click, fill, Enter, and the value check. |
| Grid | `role=grid`, `role=table`, or `role=treegrid`, attached and visible, with the existing data-cell rule. |
| Re-resolve | Once, inside the action budget. The next read uses the new node. |
| Second failure | Date: label, shown value, and cause. Grid: step `read_grid`, selector `grid\|table\|treegrid`, and the detach cause. |

## Chart result

| Situation | Result |
|---|---|
| Title not on screen | Empty chart object (`title: ""`) is still the absent section |
| Title visible, open or read failed | Raised read failure. Not `""` and not `title: ""` |
| Grid confirmed and no data rows | `[]` from `read_rows`. Not a blank title |

## Read failure

| Field | Rule |
|---|---|
| Step | `right_click_target`, `context_menu`, `show_as_table_click`, or `read_grid` |
| Target | Locator or selector inspected, plus the hit label when a probe ran |
| Cause | The underlying error |
| Log | `step`, `name`, `target`, `cause` at ERROR on `core.components.visual_table` |
| Type | `AssertionError` whose message is `format_read_failure` |

## Load failure

| Field | Rule |
|---|---|
| Steps | Portal or report `page.goto`, catalog ready, session popup load, report ready |
| Type | `LoadTimeoutError` |
| Not a chart step | The message does not use `right_click_target`, `context_menu`, `show_as_table_click`, or `read_grid` |

## Relationships

- The session applies the load budget to navigation and the action budget to everything else.
- `ReportShell` uses the load budget only for the load failure steps. Probes stay explicit.
- `HosenPage` picks the click target and the date textbox. `VisualTable` receives the target and optional bounds and does not learn the title or the date label.
- A read failure never becomes a chart result. A load failure never becomes a read failure.

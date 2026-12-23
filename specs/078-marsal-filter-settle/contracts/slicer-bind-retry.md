# Contract: Filter dropdown lookup retry

**Surface**: `MarsalPage._filter_dropdown_name` and `MarsalPage._slicer_for` on `pages/marsal/page.py`.

## `_filter_dropdown_name(caption) -> str`

Keep the spec 073 walk:

1. Find a visible `span.textRun` whose folded text equals `caption`.
2. Walk ancestors to the first container with exactly one visible filter dropdown.
3. Return that dropdown's live `aria-label`, stripped with the page plain-text helper.
4. Skip `SlicerDate`.

Change the timing:

- Repeat that walk until a non-empty name is found or `self.timeout` ends.
- Use a short poll inside the deadline. Do not use one long fixed sleep.
- On a miss, record the last error and try again.
- Return `""` only after the deadline.

## `_slicer_for(slicer_id, role_name) -> Slicer`

1. Retry until `_filter_dropdown_name(role_name)` returns a live name, within `self.timeout`.
2. Build `Slicer` with `SlicerDefinition(id=slicer_id, role_name=live_name, kind="dropdown")`.
3. Keep `wait_for_dashboard_idle` as the settle hook.
4. If the deadline ends with an empty name, raise the existing anchor for `slicer_id` and chain the last error.

Do not pass the Hebrew YAML `label` to `Slicer` as `role_name`.

## Callers

| Caller | When |
|---|---|
| `apply_dashboard_filters` | Before operating each non-null sidebar filter |
| `_read_filter_values` | When reading each non-null sidebar filter after apply |

## Out of scope

- `core/components/slicer.py`
- `BasePage.retry_with_backoff` / `LoadTimeoutError`
- Hardcoded field names
- Editing `data/marsel/db_sanity.yaml`

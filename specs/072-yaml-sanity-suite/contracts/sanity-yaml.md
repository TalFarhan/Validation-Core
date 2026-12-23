# Contract: Sanity YAML schema

**File**: `data/rescue/db_sanity.yaml`  
**Checker**: `tests/helpers/sanity_yaml/schema.py`  
**Caller**: `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py`

The checker does not open a browser and does not import a page object.

## Accept

- Root is a mapping with `dashboard`.
- `dashboard` is a mapping. Each value is a screen mapping.
- Each screen has `title` as a non-empty string.
- `view_code`, when present, is a string.
- `filters`, when present, is a mapping. Each entry is a mapping with
  `value`. `value` is a string, a number, or `null`. `label` is a
  non-empty string when `value` is not `null`.
- `tabs`, when present, is a mapping. Each tab has `label` (non-empty
  string) and `has_table` (boolean).
- `has_table: false` and a `table` key on that tab is a schema error.
- `has_table: true` requires `table.rows` as a list of mappings.
- `table.views`, when present, is a mapping of `composed_path` or
  `summary` views. `composed_path` has `parts` (non-empty list of
  strings), `join` (string), and `path_field` (string). `summary` has
  `label` (string) and `aggregate: copy_when_single`.
- `parts` names exist on the source row.
- `overrides`, when present, is a mapping.
- `legend`, when present, is a list of strings.
- `representation_table`, when present, is a list of mappings with
  `event`.
- `tags`, when present, is a list of strings.
- Leaves may be `null`, `"X"`, a boolean, a number, or a string.

## Reject

- `dashboard` missing or not a mapping.
- Empty `title`.
- A non-null filter value without `label`.
- A tab without `label` or without `has_table`.
- Placeholder text other than `"X"` (`TODO`, `?`, `TBD`, and any other
  standalone token the schema list does not include).
- `aggregate` other than `copy_when_single`.
- A `composed_path` part that is not a field on the source row.

## Result

Success returns the loaded `dashboard` mapping plus a list of
placeholder records `{path, kind}` where `kind` is `skip` or
`presence`. Failure raises with `schema: <path>: <rule>` and no UI
actual.

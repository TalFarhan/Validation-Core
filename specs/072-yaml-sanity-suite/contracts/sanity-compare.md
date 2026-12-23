# Contract: Sanity comparison

**Checker**: `tests/helpers/sanity_yaml/compare.py`  
**Normalizer**: `tests/helpers/sanity_yaml/normalize.py`

Inputs are the golden section, the UI reading, and a context object
`{screen, tab, filters}`. The function raises `AssertionError` on the
first mismatch. It does not import Playwright or a report page.

## Leaf rules

| Expected | Actual passes when |
|---|---|
| `null` or key absent on the golden side | Always. The leaf is not checked. |
| `"X"` | Trimmed text is non-empty and not `nan` or `error`. |
| `""` | Normalized text is empty. |
| bool | Same boolean. |
| int | Parsed integer is equal. Grouping commas, spaces, NBSP, and a trailing `%` are removed first. |
| float | Parsed number is within `0.01` absolute. |
| `"100%"` or any percent string | The numeric rules above, after the percent sign is removed. |
| other string | Normalized text is equal. |

Normalization trims, drops bidi marks `U+200E` `U+200F` `U+202A`
`U+202B` `U+202C`, maps gershayim to `"`, maps geresh to `'`, and
collapses whitespace. It does not reverse the string.

## Collections

- List of strings: each golden string is present. Extra actual entries
  are ignored.
- List of numbers under `data`: same length, same order, numeric rule.
- List of mappings: find the actual row with the same identity. Identity
  is `id` when set, otherwise the non-null string fields that are not
  measures. Measures are `value`, `total`, `percentage`, `count`,
  `score`, `unit_size`, `ready`, `not_ready`, `total_label`,
  `establishment_year`. Extra actual rows are ignored.

## Views

Before the walk, expand `table.views`:

- `composed_path`: copy the source leaves, join the named source
  fields with `join`, and set `path_field` to that string. Apply
  `overrides` after the copy, including `"X"` and `null`.
- `summary` with `copy_when_single`: copy the single source row, set
  the expected caption from `label`, apply `overrides`.

The expanded nodes are then ordinary leaves and rows.

`has_table: false` requires the reading to contain no row list.

## Skipped keys

`title`, `view_code`, `label` on a filter or tab, `id`, `kind`,
`parts`, `join`, `path_field`, `aggregate`, `overrides`, `tags`,
`chart_type`, `type`, `direction`, `theme`, `has_table`,
`card_titles`, `captions`, `columns`. A summary view's `label` is the
expected caption and is compared.

## Failure text

```text
<path>: expected=<expected> actual=<actual> context=screen=<screen> tab=<tab> filters=<filters>
```

When the UI section is absent, `actual=missing` and the message also
contains `reason=העוגן לא נמצא ולכן הבלוק לא נבדק`.

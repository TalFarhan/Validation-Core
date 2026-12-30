# Data Model: Unify Text Normalization and YAML Sanity Comparison

## YAML Reference Data

- **Source**: Existing YAML files under `data/`. These files are read-only for this feature.
- **Root**: `dashboard`, `hosen_dashboard`, `credit_consumption_dashboard`, `hasbara_dashboard`, `dashboard_sanity_checks`, or the document itself.
- **Content**: Nested mappings, lists, strings, numbers, Booleans, dates, and nulls.
- **Validation**: Each test reads the same root and sections as before. Shared loading does not mutate or rewrite the data.

## Normalization Rules

Defined in `core/text.py`.

| Field | Meaning |
|---|---|
| `bidi` | Tuple of directional characters to remove, selected from centrally defined sets. |
| `quotes` | Mapping or named generic quote-folding option. |
| `collapse_whitespace` | Whether internal whitespace becomes a single space. |
| `trim` | Whether surrounding whitespace is removed. |
| `input` | How `None` and non-string values are converted; callers with special preconditions retain those preconditions or select an existing generic option. |

Defaults reproduce the current `plain` function. Rules are immutable and contain no dashboard names.

## Comparison Rules

Frozen `ComparisonRules` in `tests/helpers/sanity_yaml/compare.py`, constructed by each dashboard's tests.

| Field | Meaning | Default |
|---|---|---|
| `path` | Initial path used in diagnostics and path-dependent row selection. | Empty string. |
| `text` | Normalization rules for scalar text. | Current shared `plain`. |
| `field_text` | Normalization overrides for named fields, including whether an override applies to descendants. | None. |
| `ignored_keys` | Expected keys excluded from comparison. | Current shared metadata set. |
| `null_mode` | Ignore expected null, require empty actual, or compare normally. | Ignore. |
| `value_mode` | Current shared comparison, exact Python equality, display text, or exact extracted numbers. | Current shared comparison. |
| `numeric` | Characters removed before numeric parsing and whether floats require strict conversion. | Current shared parsing. |
| `presence_token` | Whether `X` means any present value. | Enabled. |
| `expand_views` | Whether to expand `views` and check hidden tables. | Enabled. |
| `missing_fields` | Require presence or substitute a specified value for missing row fields. | Current shared behavior. |
| `empty_mode` | Conditions under which an empty actual mapping fails. | Current shared behavior. |
| `mapping_keys` | Optional normalization applied to both sides of mapping keys. | Exact keys. |
| `rows` | Row-matching rules described below. | Current shared row matching. |
| `lists` | Whether lists are traversed as rows or compared as scalar values. | Traverse. |
| `failure_mode` | Fail on first mismatch or collect mismatches. | First mismatch. |

Add options only when the pilot or a later dashboard needs them. Each option must be generic and covered by an offline test.

## Row-Matching Rules

| Field | Meaning |
|---|---|
| `strategy` | Current derived identity, fixed fields, first available candidate field, path-suffix selection, or fallback candidates. |
| `fields` | Ordered field names supplied by the caller. |
| `path_rules` | Mapping from path suffix to identity fields. |
| `key_normalization` | Normalization used for identity values, including optional numeric conversion. |
| `duplicates` | First or last matching row. |
| `nested` | Recurse into row fields or compare them as scalar values. |
| `string_lists` | Membership, object rows, or another existing mode. |
| `prefix_fields` | Fields where a nonempty expected string may match the beginning of the actual string. |

Relationships: one comparison call receives actual data, expected YAML data, diagnostic context, and optional comparison rules. Comparison rules refer to normalization rules and row-matching rules.

## Baseline Record

`specs/083-unify-sanity-comparison/baseline.json`:

| Field | Meaning |
|---|---|
| `recorded_at` | ISO timestamp. |
| `git_commit` | Commit at recording time. |
| `working_tree` | List of pre-existing uncommitted paths. |
| `command` | Test command used. |
| `runs` | Source run directories. |
| `tests` | Mapping from full pytest node ID to `passed`, `failed`, `skipped`, or `error`. |
| `counts` | Total per status. |

Validation: every collected test has one recorded result. The baseline is immutable after recording. Errors remain distinct from failures.

## Result Comparison

`specs/083-unify-sanity-comparison/verification.md` records, for each step:

- Step identifier and changed files.
- Commands and run directories.
- Tests compared and whether all results match.
- Every changed result: node ID, baseline status, new status, explanation, and resolution.
- Review status for the pilot.

## Migration Step

States: `pending` → `differences confirmed` → `migrated` → `verified`.

The Hosen pilot then enters `awaiting review`. It becomes `approved` only after explicit user approval. No later dashboard starts before approval. A mismatch moves a step to `blocked`; the step returns to `migrated` after correction and must be verified again.

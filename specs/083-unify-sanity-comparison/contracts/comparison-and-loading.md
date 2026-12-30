# Contract: Comparison and YAML Loading

## Comparison

```python
from tests.helpers.sanity_yaml.compare import ComparisonRules, RowRules, assert_matches

assert_matches(actual, expected, context)
assert_matches(actual, expected, context, rules=rules)
```

- The existing three-argument call retains its current behavior, including view expansion, tolerances, ignored keys, and failure messages.
- `rules` is an optional keyword-only frozen configuration. Dashboard tests define and pass their own configuration.
- All YAML-based sanity comparisons between observed data and reference data go through `assert_matches`. Scalar comparisons pass scalar values directly.
- The engine returns `None` on success and raises on failure. It never calls `pytest.skip`.
- Existing test-level visibility checks and skip decisions remain in the tests.
- Custom rules preserve the original exception type and identify the failing field or path. Default rules preserve existing messages.
- The engine does not mutate actual or expected input.
- One traversal implements mapping, list, and scalar comparison. Options vary individual operations; the engine must not contain a separate copied comparison algorithm per dashboard.

## Hosen Pilot Mapping

| Screen | Configuration |
|---|---|
| 1 | Trim-only text; compare all keys; extract integers; strict exact floats; rows keyed by `title`, with `authority` for paths ending in `resilience_scores`; last duplicate wins; scalar row fields. |
| 2 | Display-text comparison; expected null requires empty actual; fold quotes for `title` subtrees; rows keyed by table path; row fields do not fold quotes. |
| 3 | Display-text comparison; expected null requires empty actual; fold quotes for `title` and `authority`; rows keyed by `date` under `.data`, otherwise `title`; recurse into row fields. |
| 4 | Display-text comparison; expected null requires empty actual; rows keyed by `authority` with folded quotes; only the `authority` row field folds quotes. |

Pass the original diagnostic path through `rules.path`, because Hosen row selection depends on path suffixes.

## Shared Lookup Helpers

Add public `lookup(node, path)`, `has_data(value)`, and `is_empty(value)` to `tests/helpers/sanity_yaml/compare.py` for the identical helpers currently repeated in Hosen screens 2–4. Preserve their current behavior: missing lookup paths return `None`; zero is data; `None` and empty mappings, lists, and strings are empty.

## Loading

```python
from tests.helpers.sanity_yaml.loader import load_dashboard, load_yaml

document = load_yaml(path)
hosen = load_yaml(path)["hosen_dashboard"]
dashboard = load_dashboard(path)
```

- `load_yaml` opens the path with UTF-8 encoding and returns `yaml.safe_load` output. It propagates file, decoding, and YAML errors unchanged.
- `load_dashboard` retains its current signature, return value, and validation errors.
- Dashboard-specific checks after loading, such as fleet's required sections, remain with that dashboard.
- `core/` does not import or use this loader.

## Prohibited Usage

- Importing private functions or constants from another module.
- Creating local copies of shared normalization or comparison helpers.
- Changing YAML reference data to make a migrated test pass.

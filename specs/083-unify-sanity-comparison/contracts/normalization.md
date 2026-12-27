# Contract: `core/text.py`

## Dependencies

`core/text.py` uses only the Python standard library. It does not import `tests`, `pages`, `db`, or Playwright, and it contains no dashboard-specific terms.

## Public Interface

| API | Contract |
|---|---|
| `BIDI_MARKS` | Immutable tuple containing U+200E, U+200F, U+202A, U+202B, U+202C. |
| `RLM` | U+200F, for consumers that remove only the right-to-left mark. |
| Additional BiDi sets | One public immutable definition for each additional existing set, including the extended set used by some browser scripts. Add these when the consuming dashboard is migrated. |
| `strip_bidi(text, *, marks=BIDI_MARKS) -> str` | Removes only the selected characters. Does not trim, convert input, or change whitespace. Non-string input raises as the original string operation would. |
| `TextRules` | Frozen configuration for text normalization. |
| `normalize_text(raw, *, rules=...) -> str` | Applies the selected conversion, BiDi removal, quote folding, whitespace, and trimming rules. |
| `plain(raw) -> str` | Identical to current `tests.helpers.sanity_yaml.normalize.plain`. |
| `numeric_text(raw) -> str` | Identical to the current function. |
| `parse_number(raw) -> int \| float \| None` | Identical to the current function. |
| `numbers_equal(expected, actual) -> bool` | Identical to the current function. |
| `bidi_pattern(*, marks=BIDI_MARKS, extra=()) -> str` | Returns the escaped contents of a JavaScript character class for the selected characters. |
| `render_bidi_patterns(script, patterns)` | Replaces named placeholders in a browser script with generated character classes. Unknown unresolved placeholders are rejected. |
| `to_page_date(iso_date) -> str` | Converts `YYYY-MM-DD` to `DD/MM/YYYY`, preserving the current parsing errors. Added when alerts or status picture is migrated. |

## Compatibility

- `tests/helpers/sanity_yaml/normalize.py` re-exports `plain`, `numeric_text`, `parse_number`, and `numbers_equal` from `core.text`. The exported objects are identical.
- Migrated consumers import public names from `core.text`.
- Existing public page-object methods retain their names and behavior.
- Private page helpers that include additional behavior, such as collapsing doubled labels, may remain only for that additional behavior and must delegate common normalization to `core.text`. Helpers that only duplicate common normalization are deleted and their callers updated.

## Browser Scripts

Generate scripts at module initialization or when the script is built. Preserve the existing Playwright argument structure. Verify that each generated character class removes exactly the same characters as the original script. Do not change escaping in a way that turns a Unicode escape into literal text.

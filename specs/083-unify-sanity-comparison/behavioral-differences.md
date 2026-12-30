# Behavioral Differences: Local Helpers and the Shared Engine

**Status**: Rechecked against the current source before the Hosen pilot (T006). Each later dashboard is rechecked before its migration.

## Shared Reference Behavior

`tests/helpers/sanity_yaml/normalize.py`:

- `plain` converts `None` to `""`, converts other values to strings, removes U+200E, U+200F, U+202A, U+202B, and U+202C, converts Hebrew gershayim and geresh to ASCII quotes, collapses all internal whitespace, and trims.
- `numbers_equal` parses the first number, including a decimal part. Integers are exact. If either parsed value is a float, an absolute difference of up to 0.01 is accepted.

`tests/helpers/sanity_yaml/compare.py::assert_matches`:

- Expands `views` declarations and rejects rows when `has_table` is false.
- Ignores expected nulls and metadata keys such as `title`, `id`, `kind`, `type`, `columns`, and `direction`. Ignores `label` in some parent structures.
- Treats the string `X` as a requirement that the actual value is present and is not `nan` or `error`.
- Compares strings containing a trailing percent sign numerically when possible.
- Matches rows by `id`, otherwise by identifying string fields, otherwise by position. Uses the first matching row.
- Treats lists consisting entirely of strings as membership checks. Compares numeric lists under paths ending in `.data` by position and requires equal lengths.
- Ignores non-dictionary entries in other expected lists.
- Loads only the top-level `dashboard` mapping through `loader.load_dashboard`, with its own validation errors.

## Differences by Dashboard

| Dashboard / file | Local behavior | Difference from shared default | Required preservation |
|---|---|---|---|
| Hosen screen 1 | Removes BiDi marks and trims only. Integer comparison extracts the first integer; float comparison uses `float()` on the whole cleaned string. | Shared text also folds quotes and internal whitespace. Shared integer parsing reads decimals: actual `12.5`, expected `12` passes locally and fails in the shared engine. Shared floats accept tolerance and surrounding text. | Trim-only text, exact integer extraction, strict exact float conversion. |
| Hosen screen 1 | Rows match `title`, except paths ending in `categories` (`title`) or `resilience_scores` (`authority`). Last duplicate row wins. Nested row fields use scalar comparison. | Shared engine derives identity from each row and uses the first match. | Path-suffix row keys, last-match behavior, scalar row fields. |
| Hosen screen 2 | All values compare as display text. Expected null requires an empty actual cell. Only `title` and its descendants fold quotes. | Shared engine skips nulls, ignores `title` keys, parses numbers, and folds quotes everywhere. | Display-text equality, null-as-empty, title-only quote folding. |
| Hosen screen 2 | Rows match `authority` for `authorities_breakdown_table`, `creation_date` for `trends_by_date_table`, otherwise `title`. Row fields never fold quotes. | Shared identity and normalization differ. | Preserve row keys and unfolded row-field values. |
| Hosen screen 3 | Display-text comparison; null requires empty actual. Folds quotes for `title` and `authority`. Rows match `date` under `.data`, otherwise `title`; title identities fold quotes. Recurses into row fields. | Shared engine ignores `title`, treats numeric `.data` specially, and uses different identities. | Preserve field-specific folding, row identity, and recursion. |
| Hosen screen 4 | Display-text comparison; null requires empty actual. Rows always match `authority` with folded quotes. Only the `authority` row field folds quotes. Row fields are scalar. | Shared engine differs in nulls, identity, and quote handling. | Preserve these screen-specific rules. |
| Hosen screens 2–4 | Lists are always treated as object rows, including string lists. | Shared engine treats all-string lists as membership lists. | Keep object-row behavior. |
| Hosen all screens | Requires every expected dictionary key, including metadata and null keys. Nonempty expected dictionary fails if actual is empty. | Shared engine skips several keys and null values. | Compare every key; disable view expansion for this dashboard. |
| Authorities screen 1 | Trim-only text. Exact numeric comparison. Rows match `name` if the first golden row has `name`, otherwise `title`. Row fields are scalar. | Shared engine folds quotes and whitespace, allows float tolerance, and derives other row identities. | Preserve text, exact numbers, and row rules. |
| Authorities screens 2–3 | Same as screen 1, but row identity also considers `date`, `English_Date`, and `מחוז`; screen 3 also considers `רשות`. Row fields recurse. | Shared engine uses different identity and text rules. | Caller supplies ordered candidate fields; recurse into row fields. |
| Authorities screens 4–7 | Folds Hebrew quotes but preserves internal whitespace. Exact numeric comparison. Skips its own metadata set: `title`, `screen_number`, `view_mode`, `type`, `tab_name`, `active_tab`. | Shared engine skips a different, larger metadata set and collapses whitespace. | Supply the dashboard's ignored-key set and normalization. |
| Authorities screens 4–7 | Row identity is the tuple of a fixed ordered set of identity fields present in each row, including Hebrew field names. Last matching row wins. | Shared identity differs and uses the first match. | Supply identity fields from the dashboard test. |
| Marsal | Folds only Hebrew gershayim, not geresh. Preserves internal whitespace. Exact numeric comparison. | Shared engine folds both Hebrew quote characters, collapses whitespace, and allows float tolerance. | Double-quote-only folding and exact numbers. |
| Marsal | Skips `title`, `label`, `id`, `chart_type`, `type`, `direction`, `theme`, `table_columns`. Row identity includes numeric fields and converts numeric text to numbers; excludes only its own measure fields. First match wins. | Shared engine skips different keys, prioritizes `id`, and identifies rows mainly by strings. | Supply ignored keys, measures, and numeric identity normalization. |
| Marsal | A non-dictionary actual fails even when the expected dictionary contains only metadata. Non-list actual fails for a list. | Shared engine returns early for expected dictionaries without meaningful values. | Preserve Marsal's type checks. |
| Credit consumption | Nested KPI comparison uses Python equality without normalization. | Shared engine normalizes text and numbers and skips metadata and nulls. | Exact equality mode for nested values. |
| Credit consumption | Rows use composite keys. Values fold nonbreaking spaces and whitespace only when at least one side is a string; otherwise exact equality. Non-string values are returned unchanged by its folding helper. | Shared engine does not use the same composite keys and removes BiDi marks and folds quotes. | Composite-key matching and credit-specific folding. |
| Public inquiries | Trim-only text. Integer parsing removes commas, spaces, and U+00A0, but not U+202F. Floats use strict `float()`. | Shared engine removes U+202F and uses tolerant numeric parsing. | Preserve distinct integer and float parsing. |
| Public inquiries | Tree comparison handles dictionaries only; lists go to scalar comparison. An empty actual fails even if the expected dictionary is empty. | Shared engine handles lists and skips empty expected structures. | Preserve dictionary-only traversal and empty checks. |
| Public inquiries | Row comparison uses a caller-supplied key and does not ignore non-dictionary actual rows. | Shared engine ignores non-dictionary actual rows. | Preserve row indexing behavior. |
| Public inquiries feedback | Unique request IDs match by ID. Blank or repeated IDs fall back through phone plus survey time, request ID plus phone, then phone. A nonempty golden comment may be a prefix of the actual comment. Collects all mismatches. | Shared engine uses one identity, exact text, and fails on the first mismatch. | Add generic fallback matching, prefix fields, and aggregated failures. |
| Fleet | `normalize_label` folds Hebrew gershayim and curly double quotes, collapses whitespace, and does not remove BiDi marks. It requires a string. | Shared `plain` removes BiDi marks, folds single quotes, leaves curly quotes, and converts non-strings. | Preserve fleet label normalization. |
| Fleet | Chart labels are normalized into a dictionary; last duplicate wins. Values and KPI summaries use exact equality. Skips if no chart label matches. Ledger checks substring containment. | Shared engine compares dictionary keys exactly and normalizes values. | Preserve normalized mapping keys, exact values, skip condition, and containment. |
| Fleet | Loads the YAML document root and requires six sections. Retains fleet-specific integrity calculations. | Shared loader requires a `dashboard` mapping. | Load the root through shared loading; keep fleet integrity rules in the fleet suite. |
| Alerts analysis | Mapping keys are converted to strings, optionally normalized, then double quotes become single quotes. Hierarchy keys remove ASCII quotes. Date keys convert several formats to ISO dates. Values use exact equality. | Shared engine matches dictionary keys exactly and normalizes values. | Support normalized mapping keys and exact values. |
| Alerts analysis and status picture | Both define `to_page_date`, converting ISO dates to `DD/MM/YYYY`. Both load the whole YAML document. | Shared normalization has no date conversion; shared loader returns only `dashboard`. | One shared date conversion and root loading. |
| Status picture | Exact dictionary membership and exact equality. Ranking and tie checks are dashboard-specific. | Shared engine would normalize values and skip some keys. | Use exact shared comparison; retain ranking and tie logic locally. |
| Rescue capabilities | Already uses `assert_matches` and `load_dashboard`. | No intended difference. | Keep default engine behavior unchanged. |
| Portal navigation | Reads a YAML catalog to select navigation cases. | Not a dashboard golden-data comparison. | Leave its navigation checks unchanged; use shared loading only if needed to remove duplicate loading. |

## Page Objects and Shared Readers

| Location | Current behavior | Difference to preserve |
|---|---|---|
| Most Python BiDi lists | U+200E, U+200F, U+202A–U+202C | Same set as shared normalization. |
| Authorities browser scripts | Some remove U+200E, U+200F, U+202A–U+202E, and U+2066–U+2069; some also remove U+200B, U+200C, U+200D, and U+FEFF. Others use the standard five characters. | Generate each browser regular expression from the corresponding central set. |
| Authorities `_FORMAT_CHARS` | Removes zero-width and formatting characters plus U+2066–U+2069. | Preserve the exact set; centralize any BiDi subset. |
| Fleet page, fleet UI validation, core slicer | Several operations remove only U+200F. | Do not expand these operations to all BiDi characters. |
| Hosen page | Folds Hebrew quotes and two curly double quotes. | Differs from the Hosen test helper. |
| Rescue page | Collapses whitespace without folding quotes; separate quote helpers remove quotes. Browser script collapses only spaces, tabs, form feeds, and vertical tabs. | Preserve each variant. |
| Credit page | `_plain_cell` trims before removing BiDi marks and collapses doubled labels. `_fold_label` treats falsy input as empty. | Preserve operation order and doubled-label handling. |
| Public inquiries page | `_plain` converts any falsy value to empty text and collapses some doubled labels. | Preserve input conversion and doubled-label handling. |
| Core KPI, chart, visual, visual table, DB parity engine | Use BiDi lists and reader-specific numeric parsing. | Share character removal and common text operations; retain reader-specific parsing where behavior differs. |

## Additional Differences Found During Recheck

| Location | Current behavior | Required preservation |
|---|---|---|
| Hosen screen 1 | A list is a membership check when its first expected item is a string. A golden row without its identity field raises `KeyError`. A nonempty actual list or string is checked for dictionary-key membership. | Preserve membership selection, exceptions, and malformed-input behavior. |
| Hosen screens 2–4 | A golden row without its identity field uses an empty identity. A nonempty actual value that is not a dictionary fails with `AssertionError`. | Preserve these differences from screen 1. |
| Hosen screens 3–4 | Outside rows, `title` and `authority` subtrees fold Hebrew quotes. Entering rows resets folding: screen 3 folds `title` and `authority` row fields and recurses; screen 4 folds only the `authority` row field. | Preserve the reset at row boundaries. |
| Hosen all screens | Non-dictionary actual rows are ignored. Missing row fields are compared as `""`. Falsy actual lists become empty lists. | Preserve row indexing and missing-field substitution. |
| Authorities page | `pages/authorities_status/common.py` contains `plain`, `fold_quotes`, `_BIDI`, and `_FORMAT_CHARS`; browser scripts are in `pages/authorities_status/js/`. `_fold_header` removes quotes and replaces whitespace with underscores. | Preserve each browser character set and the header-specific processing. |
| Status picture | `_require_card` fails when a card is missing, following feature 084. The original code skipped the missing card. | Preserve the current failure. |
| Core chart, KPI, visual, and visual table | Falsy input becomes empty text. Chart, KPI, and visual remove BiDi marks without trimming; visual table also trims. | Preserve falsy-input handling and trimming differences. |
| Alerts analysis and status picture pages | `_plain_cell` trims falsy-safe input and collapses doubled labels without removing BiDi marks. | Preserve this variant. |
| Public inquiries page | Feedback comments fold Hebrew quotes and remove one trailing period. `_normalize_cell` treats nonbreaking spaces and literal `&nbsp;` specially. | Preserve comment and cell processing. |

## Verification Required Before Replacement

For every dashboard, record the original outcome of offline cases before editing its helpers. Include matching golden data and mutations: changed values, missing keys, nulls, empty dictionaries and lists, duplicate rows, extra rows, BiDi characters, Hebrew and curly quotes, internal whitespace, nonbreaking spaces, percentages, decimals, Booleans, and zero. Add any newly discovered difference to this file. A difference not listed here blocks replacement of the affected helper until it is documented.

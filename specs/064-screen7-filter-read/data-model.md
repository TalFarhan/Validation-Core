# Phase 1 Data Model: Screen 7 Policy Filter Read

This slice adds no stored schema and no new Python type. The entities are one
golden filter field, the chip the control shows, and the row-selector chrome
the read must ignore.

The page does not load `data/reshuyot/db_sanity.yaml`. The assertion helper
loads the block and compares. This pass does not change that helper.

## Golden filter (`dashboard.screen_7_educational_institutions.filters`)

| Key | YAML type | Apply | Read | Compare |
|-----|-----------|-------|------|---------|
| `מדיניות_התגוננות` | string | one selection, the golden label | one string | plain-string equality after quote folding |
| `בחירת_אזור_הנחייה` | `null` | skip | not called | skip |
| `בחירת_מחוז` | `null` | skip | not called | skip |
| `בחירת_נפה` | `null` | skip | not called | skip |
| `בחירת_רשות` | `null` | skip | not called | skip |
| `בחירת_מגזר` | `null` | skip | not called | skip |

The checked-in string for `מדיניות_התגוננות` is `חלקית`. That literal stays in
the YAML. It is not copied into the page.

Sibling blocks, unchanged:

| Block | Non-null filter that shares the reader | Expected read |
|-------|------------------------------------------|---------------|
| `screen_4_protection_and_activation` | none (all filters `null`) | filters not compared |
| `screen_5_tasks_and_targets` | `בחירת_משימות_מתוך_יעדים` (list) | the checked task labels |
| `screen_6_yaklar_attendance` | `בחירת_מחוז` (string) | the district chip (`מחוז צפון` today) |

`read_block_metrics` does not call `_read_block_filter` for a `null` value.
Those keys are absent from the returned `filters` mapping. The compare skips
golden `null`.

## Control

| Field | Rule |
|-------|------|
| Role name | YAML key with `_` replaced by a space. `מדיניות_התגוננות` → `מדיניות התגוננות`. |
| Frame | A frame whose URL contains `sandbox` (`cvSandbox`). |
| Container | `ul.TokensContainer` for that role name. |
| Selected chip | A token inside that container. On Screen 7 the title is the policy label. |
| Row selector | `בחירת שורה` on the table. It is not a token of this filter. |
| Chrome prefix | `בחר` (U+05D1 U+05D7 U+05E8) or `בחיר` (U+05D1 U+05D7 U+05D9 U+05E8) or `גלול`. |
| Not a chip | The role name, either chrome prefix, a clear glyph (`×`, `✕`, `✖`), or a title outside this container. |

## Read result

| Call | Selected | Unselected |
|------|----------|------------|
| `_read_block_filter("מדיניות_התגוננות", many=False)` | the chip label, as `str` | `""` |
| `_read_block_filter(key, many=True)` | every chip title in that container, DOM order, duplicates removed, as `list[str]` | `[]` |
| `_chips(role_name)` | that same list | `[]` when the container is empty or unmatched |

Screen 7 calls the single-value form. The returned string is the chip label.
The golden compare folds quotes and bidi marks and requires equality with
`חלקית`.

The host-text fallback, when it still runs, skips lines that start with either
chrome prefix. `בחירת שורה` is not `lines[0]`.

## State

| State | What is on screen | What the read returns |
|-------|-------------------|------------------------|
| Unselected | This filter's own prompt is still on its container. No token title. | `""` or `[]` |
| Selected | The policy chip is visible. Sibling filters still show a `בחירת …` prompt. The table shows `בחירת שורה`. | the chip label |
| Several selected | More than one token title in the same container. | the list when `many=True`; the first title when `many=False` |

There is no transition on this pass. Apply already moves Unselected → Selected.
The read must recognize Selected, and must still recognize Unselected.

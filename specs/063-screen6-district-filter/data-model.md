# Phase 1 Data Model: Screen 6 District Filter Read

This slice adds no stored schema and no new Python type. The entities are one
golden filter field and the value `_read_block_filter` returns for it.

The page does not load `data/reshuyot/db_sanity.yaml`. The assertion helper
loads the block and compares. This pass does not change that helper.

## Golden filter (`dashboard.screen_6_yaklar_attendance.filters`)

| Key | YAML type | Apply | Read | Compare |
|-----|-----------|-------|------|---------|
| `בחירת_מחוז` | string | one selection, the golden label | one string | plain-string equality after quote folding |
| `בחירת_נפה` | `null` | skip | not called | skip |
| `בחירת_רשות` | `null` | skip | not called | skip |
| `בחירת_מגזר` | `null` | skip | not called | skip |

The checked-in string for `בחירת_מחוז` is `מחוז צפון`. That literal stays in
the YAML. It is not copied into the page.

Sibling blocks, unchanged:

| Block | `בחירת_מחוז` | Non-null filters that share the reader |
|-------|--------------|------------------------------------------|
| `screen_4_protection_and_activation` | `null` | none |
| `screen_5_tasks_and_targets` | `null` | `בחירת_משימות_מתוך_יעדים` (list) |
| `screen_7_educational_institutions` | `null` | `מדיניות_התגוננות` (string) |

`read_block_metrics` does not call `_read_block_filter` for a `null` value.
Those keys are absent from the returned `filters` mapping. The compare skips
golden `null`.

## Control

| Field | Rule |
|-------|------|
| Role name | YAML key with `_` replaced by a space. `בחירת_מחוז` → `בחירת מחוז`. |
| Frame | A frame whose URL contains `sandbox` (`cvSandbox`). |
| Container | `ul.TokensContainer` for that role name. |
| Prompt | `input[placeholder]` equal to the role name, while nothing is selected. |
| Selected chip | A token inside that container whose `title` is the chosen label, after the placeholder is gone. |
| Not a chip | The role name, a `בחר…` prompt, a `גלול…` prompt, a clear glyph (`×`, `✕`, `✖`), or a `title` outside this container. |

## Read result

| Call | Selected | Unselected |
|------|----------|------------|
| `_read_block_filter(key, many=False)` | the first chip title, as `str` | `""` |
| `_read_block_filter(key, many=True)` | every chip title in that container, DOM order, duplicates removed, as `list[str]` | `[]` |
| `_chips(role_name)` | the same list the many-value read uses | `[]` when the new path runs; today's inner-text list when the placeholder input is still present |
| `_sandbox_chip(role_name)` | the first scoped chip title | `""`, after which the existing single-title fallback may still return a title |

Screen 6 calls the single-value form. The returned string is the chip title.
The golden compare folds quotes and bidi marks and requires equality with
`מחוז צפון`.

## State

| State | What is on screen | What the read returns |
|-------|-------------------|------------------------|
| Unselected | Placeholder `בחירת מחוז` is on the input. No token title in the container. | `""` or `[]` |
| Selected | Placeholder is gone. The container holds a token titled with the chosen label. | that label, as a string or as a one-item list |
| Several selected | More than one token title in the same container. | the list when `many=True`; the first title when `many=False` |

There is no transition on this pass. Apply already moves Unselected → Selected.
The read must recognize Selected, and must still recognize Unselected.

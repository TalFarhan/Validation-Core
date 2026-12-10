# Contract: Screen 7 Policy Filter Read

**Feature**: `064-screen7-filter-read` | **Date**: 2026-12-09

Marsal, Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged.
Root `conftest.py` stays. Spec 063 stays.
`data/reshuyot/db_sanity.yaml` stays, including `מדיניות_התגוננות: "חלקית"` on
`dashboard.screen_7_educational_institutions` and `בחירת_מחוז: "מחוז צפון"` on
Screen 6.
`tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` and
`yaml_screen.py` stay.

## Page

`pages/authorities_status/page.py`

Class `AuthoritiesStatusPage` inherits `ReportShell`. Existing surface, unchanged:

| Rule | Value |
|------|--------|
| Apply | `apply_block_filters` and `_select_sandbox` still select the chip. This pass does not change the click. |
| Role name | `_filter_role_name` still turns `_` into a space. `_FILTER_ROLES` stays the Screen 1–3 map (`date`, `district`, `sub_district`). |
| Host climb | `_filter_host` still returns the `visualContainer` ancestor of the role-name text. The xpath is not edited. |
| Dispatcher | `_read_block_filter` still tries chips, then checked slicer labels, then the combobox, then the host text, then `_value_for_filter_label`. |
| Null filters | `read_block_metrics` still skips a golden `null` and does not compare it. |
| `בחיר` chips | When the role name starts with `בחיר`, `_sandbox_tokens` keeps today's unnamed-container scan. Screen 6 `בחירת מחוז` stays on that scan. |
| Checkbox slicers | `_checked_slicer_labels` still returns the checked rows it already returns when `_chips` is empty. Screen 5's task list stays on that path. |

`core/components/slicer.py` stays. The page may keep composing `Slicer` for a combobox. The policy chip on Screen 7 is the sandbox path, not a new `Slicer` method.

## Chrome

A filter-read string is chrome when, after bidi marks and clear glyphs are removed, it starts with any of:

| Prefix | Code points | Examples that must be dropped |
|--------|-------------|-------------------------------|
| `בחר` | U+05D1 U+05D7 U+05E8 | `בחר שורה`, `בחר הכל` |
| `בחיר` | U+05D1 U+05D7 U+05D9 U+05E8 | `בחירת שורה`, `בחירת מחוז` |
| `גלול` | U+05D2 U+05DC U+05D5 U+05DC | `גלול למטה` |

`חלקית` matches none of these. A real district label and a real task label match none of these.

The prefix `בחר` alone does not match `בחירת שורה`. Both spellings are required.

## `_sandbox_tokens(self, role_name: str) -> tuple[bool, list[str]]`

Chip titles inside the sandbox token list for `role_name`.

1. A container whose placeholder or accessible name equals `role_name` and which has accepted titles still wins. Return `(True, titles)`.
2. A container matched that way with no accepted title still sets the empty flag.
3. Role names that start with `בחיר` keep the current unnamed scan, in its current place relative to that empty flag.
4. Role names that do not start with `בחיר` run that same scan only when the empty flag is false:
   - at least one sibling container still shows a `בחיר` or `בחר` prompt, and
   - exactly one container yields accepted titles.
   Return `(True, titles)` for that one container.
5. Accepted titles drop the empty string, the role name, either chrome prefix, `גלול`, and the clear glyphs. Duplicates are dropped. DOM order is kept.
6. When the empty flag is set and step 4 does not apply, return `(True, [])`.
7. Otherwise return `(False, [])`.

Do not collect a title that sits outside the matched container. Do not return `בחירת שורה` as a title.

## `_chips(self, placeholder: str) -> list[str]`

Selected labels in one sandbox box. The placeholder is not a chip.

1. If `_sandbox_input(placeholder)` finds the input, keep the climb to `ul.TokensContainer` and the inner-text split. Drop blank lines, the placeholder itself, either chrome prefix, and `גלול`. Return that list when it is non-empty.
2. Otherwise return the titles from `_sandbox_tokens` when that call found the container.
3. If no container matches, return `[]`.

## `_read_block_filter(self, key: str, *, many: bool) -> str | list[str]`

| `many` | Chips found | Result |
|--------|-------------|--------|
| `False` | one or more | the first chip, `str` |
| `True` | one or more | the full list |
| `False` | none, and the later branches are empty | `""` |
| `True` | none, and the later branches are empty | `[]` |

Chrome is removed from chips, from checked labels, from combobox lines, and from host `inner_text` lines before the first remaining line is chosen. `בחירת שורה` is not that line.

For Screen 7, `key` is `מדיניות_התגוננות` and `many` is `False`. The result is the policy chip. The golden compare requires that string to equal `חלקית`.

An unselected policy container returns `""` (`many=False`) or `[]` (`many=True`). It does not return `בחירת שורה` and it does not return a title from `בחירת מחוז` or another sibling.

`_sandbox_chip` and `_value_for_filter_label` still run only when the earlier branches are empty. Their chrome checks reject both prefixes, so they also cannot return `בחירת שורה`.

## Out of scope

- Editing `data/reshuyot/db_sanity.yaml`, including replacing `חלקית`.
- Editing `test_screen4_sanity.py` through `test_screen7_sanity.py`.
- Editing `core/portal/` or `core/components/`.
- Adding `חלקית` as a Python constant.
- Changing how the chip is clicked.
- Changing the `_filter_host` xpath.
- Switching the git branch.

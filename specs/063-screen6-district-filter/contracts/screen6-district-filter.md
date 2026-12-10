# Contract: Screen 6 District Filter Read

**Feature**: `063-screen6-district-filter` | **Date**: 2026-12-09

Marsal, Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged.
Root `conftest.py` stays. Specs 054 and 056–062 stay.
`data/reshuyot/db_sanity.yaml` stays, including `בחירת_מחוז: "מחוז צפון"` on
`dashboard.screen_6_yaklar_attendance` and `בחירת_מחוז: null` on Screens 4, 5, and 7.
`tests/sanity/authorities_status_dashboard/test_screen6_sanity.py` and
`yaml_screen.py` stay.

## Page

`pages/authorities_status/page.py`

Class `AuthoritiesStatusPage` inherits `ReportShell`. Existing surface, unchanged:

| Rule | Value |
|------|--------|
| Apply | `apply_block_filters` and `_select_sandbox` still select the chip. This pass does not change the click. |
| Role name | `_filter_role_name` still turns `_` into a space. `_FILTER_ROLES` stays the Screen 1–3 map (`date`, `district`, `sub_district`). |
| Dispatcher | `_read_block_filter` still tries chips, then checked slicer labels, then the combobox, then the host text, then `_value_for_filter_label`. |
| Null filters | `read_block_metrics` still skips a golden `null` and does not compare it. |
| Screen 1 chips | When `input[placeholder='בחירת מחוז']` is present, `_chips` still parses `TokensContainer` inner text and still drops the placeholder line. |
| Checkbox slicers | `_checked_slicer_labels` still returns the checked rows it already returns. Screen 5's task list stays on that path. |

`core/components/slicer.py` stays. The page may keep composing `Slicer` for a combobox. The district chip on Screen 6 is the sandbox path, not a new `Slicer` method.

## `_chips(self, placeholder: str) -> list[str]`

Selected labels in one sandbox box. The placeholder is not a chip.

1. If `_sandbox_input(placeholder)` finds the input, keep the current climb to `ul.TokensContainer` and the current inner-text split. Drop blank lines, the placeholder itself, a `בחר…` line, and the clear glyphs. Return that list when it is non-empty.
2. When that input is missing, or the inner-text list is empty, resolve the token container for `placeholder` inside sandbox frames:
   - the `ul.TokensContainer` whose input placeholder equals `placeholder`, or
   - the container whose input `aria-label` or whose own accessible name equals `placeholder`, or
   - when `placeholder` starts with `בחר`, the container whose input has no `בחירת …` placeholder while sibling token containers still have one, and which contains a token `title`.
3. From that container, collect each token `title` in DOM order. Trim bidi marks and clear glyphs. Drop the empty string, the role name, a `בחר…` prompt, and a `גלול…` prompt. Drop duplicates.
4. If no container matches, or the container has no such title, return `[]`.

Do not collect a `title` that sits outside the matched container.

## `_sandbox_chip(self, role_name: str) -> str`

The first selected token for `role_name`.

1. Use the same container lookup as `_chips`. If it yields one or more titles, return the first.
2. If it yields none, the current evaluate script may still run: proximity to a placeholder anchor, then the single-title fallback. That fallback still returns a title only when the frame has exactly one qualifying title or exactly one chip-like body line.
3. A scoped hit wins over the frame-wide fallback. The fallback must not replace a scoped title and must not supply a title from a different control when the scoped container exists and is empty.
4. Return `""` when both the scoped read and the existing fallback are empty.

`_value_for_filter_label` still returns `_sandbox_chip` when that string is non-empty, and still tries the placeholder, combobox, text, and shadow walks afterward. Those later walks are not required to find `מחוז צפון` once `_sandbox_chip` returns it.

## `_read_block_filter(self, key: str, *, many: bool) -> str | list[str]`

| `many` | Chips found | Result |
|--------|-------------|--------|
| `False` | one or more | the first chip, `str` |
| `True` | one or more | the full list |
| `False` | none, and the later branches are empty | `""` |
| `True` | none, and the later branches are empty | `[]` |

For Screen 6, `key` is `בחירת_מחוז` and `many` is `False`. The result is the chip title inside the district container. The golden compare requires that string to equal `מחוז צפון`.

An unselected district container returns `""` (`many=False`) or `[]` (`many=True`). It does not return a title from a role card or from `בחירת נפה`, `בחירת רשות`, or `בחירת מגזר`.

## Out of scope

- Editing `data/reshuyot/db_sanity.yaml`, including replacing `מחוז צפון` with `""`.
- Editing `test_screen4_sanity.py` through `test_screen7_sanity.py`.
- Editing `core/portal/` or `core/components/`.
- Adding `מחוז צפון` as a Python constant.
- Changing how the chip is clicked.
- Switching the git branch.

# Contract: Authorities Status Screens 4–7 Sanity

**Feature**: `061-authorities-screens47-sanity` | **Date**: 2026-12-08

Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged. Root `conftest.py` stays.
Screen 1, Screen 2, Screen 3, and Screen 4 tests stay. Their golden blocks stay. Specs 054 and 056–060 stay.
The smoke module stays a one-line freshness check.

## Page

`pages/authorities_status/page.py`

Class `AuthoritiesStatusPage` inherits `ReportShell`. Existing surface, unchanged:

| Rule | Value |
|------|--------|
| `DASHBOARD_SEARCH_TERM` | `הערכת מצב רשויות` |
| `_report_ready_locator()` | iframe phrase `הערכת מצב רשויות` |
| Freshness | inherited `verify_freshness()` |
| Screen 1 methods | `select_screen_1_filter`, `wait_for_screen_1_idle`, `read_screen_1_metrics`, `section_anchor_visible` keep their contracts |
| Screen 2 methods | `open_screen_2`, `select_screen_2_filter`, `wait_for_screen_2_idle`, `read_screen_2_metrics`, `screen_2_section_visible` keep their contracts |
| Screen 3 methods | `open_screen_3`, `select_screen_3_filter`, `wait_for_screen_3_idle`, `read_screen_3_metrics`, `screen_3_section_visible` keep their contracts |
| `_role_name` / `_FILTER_ROLES` | still only `date`, `district`, `sub_district` |
| `_read_plain_grid` | still returns the first line for existing callers |
| Show as a table | `extract_visual_as_table` and `_open_show_as_table` stay the implementation. `_show_table_pattern` still matches `הצג טבלה` and `הצג כטבלה`. Return stays `_back_to_report` (`חזרה לדוח`). |

`core/components/visual_table.py` stays. `_SHOW_TABLE` stays `("הצג כטבלה", "Show as a table")`. Screens 4–7 do not call `VisualTable.read_rows`.

`core/components/kpi.py` stays. The page may call `KPI.card`, `KPI.scale`, and `KPI.number` with a title taken from the block. `core/components/slicer` stays. The page may construct a `Slicer` whose `role_name` is the filter key with `_` replaced by a space.

Sanity conftest stays:

```python
from pages.authorities_status.page import AuthoritiesStatusPage
from tests.helpers.dashboard_fixture import bind_dashboard

authorities_status_dashboard = bind_dashboard(
    AuthoritiesStatusPage, "authorities_status_dashboard"
)
```

## Methods (additive)

### `open_screen_by_title(self, title: str) -> None`

Store `title`. Click `_page_nav_labels(title)` through `_click_page_nav`. Quote variants stay in `_quote_spellings`. Do not assert the title. If the control was not clicked and the title is not already visible, raise `AssertionError` naming the title and `_visible_nav_names()`. Then `wait_for_block_idle()`.

`open_screen_4` … `open_screen_7` each take `title: str` and call `open_screen_by_title`.

### `wait_for_block_idle(self) -> None`

Hide a visible spinner (`[class*='spinner']`, `[aria-busy='true']`). Require the title passed to the latest `open_screen_by_title` to be visible. No `sleep`, no `wait_for_timeout`, no `networkidle`. Screen 1–3 idle methods stay as they are.

### `apply_block_filters(self, block: dict) -> None`

1. If `block` has `date` and the value is not `null`, call `_select_date` with that string and a settle hook that calls `wait_for_block_idle`. Do not call `_role_name` for Hebrew filter keys.
2. If `block` has `filters`, walk it in YAML order. Skip `null`. A string is one label. A list is one label per item.
3. Resolve the control label as the key with `_` replaced by a space. Prefer the existing `Slicer` combobox. If that combobox is absent, use `_select_sandbox` with the same label, which is the Screen 1–3 fallback.
4. After each label, `wait_for_block_idle()`. A later label does not clear an earlier one.

### `read_block_metrics(self, block: dict) -> dict`

Require the opened title to be visible, then return the data keys described in [data-model.md](../data-model.md). The argument is the loaded golden block so the reader knows which keys exist. It does not compare. It does not load the YAML file.

`read_screen_4_metrics` … `read_screen_7_metrics` each take `block: dict` and return `read_block_metrics(block)`.

Menu reads call:

```python
self.extract_visual_as_table(visual, name=section_name, prefer_native=False)
```

`section_name` is the YAML key being read. `prefer_native=False` forces the context menu. The helper returns through `חזרה לדוח` before the next visual is read.

A native `table_data` grid is read with the Screen 3 full-line cell join and header folding. That path is a new method. It does not change `_read_plain_grid`.

Role booleans: inside the municipality row, a check indicator is `True` and a cross indicator is `False`.

### Screen 5 summary header

`show_as_table_summary` is one mapping. Header keys come from the export, not from constants:

1. Read each header as the longest of its full painted text (every line), `title`, and `aria-label`.
2. Remove bidi marks and Unicode format characters, then fold whitespace to `_`.
3. Store cells by `aria-colindex`. Scroll the export horizontally and merge those indexes into one row. A totals row with no `רשות` keeps every column on that same row.
4. `_align_record` copies a folded header onto the golden key. A golden numeric key with no folded header is an empty UI value and a compare failure. The YAML value stays.

`_read_screen3_visible` is unchanged. Screen 3's summary keeps its current reader.

### Screen 6 role header

`_mark_role_card(role)` receives the YAML `role`. A header matches when its own normalized label equals `role`. A longer label that only contains `role` is not that card. The matched container supplies `summary` and `municipalities`, including `התייצב`. The page and the tests do not contain a role literal.

### Screen 7 donut

`educational_institutions` has `type: donut` and a key that is not a Hebrew visual title. The resolver locates the visual container by its heading and by the measure labels inside the mapping. It reads, from inside that visual:

| YAML leaf | Source inside the visual |
|-----------|--------------------------|
| `סך_הכל` | total callout number, when the spaced key is not its own caption |
| `אחוז_פתיחה` | percent caption |
| `פירוט` | one count per nested leaf caption |

The first Hebrew leaf is not passed to a page-wide title search. Screen 4 donuts whose keys are Hebrew still use that key as the visual title. After the donut returns, `read_block_metrics` continues to the compliance table, the daily-trend section, and `bottom_tabs_section`.

## Assertion helper

`tests/sanity/authorities_status_dashboard/yaml_screen.py`

```python
def assert_screen_matches_golden(page, block_name: str) -> None:
    ...
```

Behavior:

1. Load `data/reshuyot/db_sanity.yaml` and take `dashboard[block_name]` only.
2. `validation_step` stages, in order: open from `title` via `open_screen_4` … `open_screen_7` chosen from the block name, `apply_block_filters`, `wait_for_block_idle`, `read_screen_N_metrics(block)`, compare.
3. Walk every key on the block. Skip `title`, `screen_number`, `view_mode`, and nested `type` / `tab_name` / `active_tab` as data. Those keys are still used for the open, the menu, and the tab click.
4. A data key in the block that was not checked raises `AssertionError` with path `dashboard.<block>.<key>` and the Hebrew anchor sentence used by Screen 3: `העוגן לא נמצא ולכן הבלוק לא נבדק`.
5. Integers parse grouped digits. Floats parse the displayed number. Booleans compare as booleans. Strings compare after bidi stripping and trim. A percent sign on the UI does not fail a numeric golden value.
6. Golden string `X`: pass when the UI text exists, is non-empty, and is not `NaN` or `Error`.
7. Golden `null`: do not compare that leaf.
8. Lists of mappings match on the identity tuple. Extra UI rows do not fail. A missing golden row fails. Lists of strings match by membership.
9. Failure text is `<yaml path>: ui=<actual> golden=<expected>`.
10. The helper does not write the YAML file.

## Thin tests

Each file imports `assert_screen_matches_golden` and the `authorities_status_dashboard` fixture. Marker: `pytest.mark.sanity`. Docstring sections: Objective, Preconditions / Active Filters, Test Steps, Expected Result.

| File | Test function | Block |
|------|---------------|-------|
| `test_screen4_sanity.py` | `test_authorities_screen4_matches_golden` | `screen_4_protection_and_activation` |
| `test_screen5_sanity.py` | `test_authorities_screen5_matches_golden` | `screen_5_tasks_and_targets` |
| `test_screen6_sanity.py` | `test_authorities_screen6_matches_golden` | `screen_6_yaklar_attendance` |
| `test_screen7_sanity.py` | `test_authorities_screen7_matches_golden` | `screen_7_educational_institutions` |

The test body calls the helper with that block name. It does not contain titles, dates, filter values, or expected numbers.

## Coverage catalog

Add four subsections in `docs/COVERAGE_CATALOG.md` immediately after the Screen 3 table, before the "מיפוי בקוד" lines. Keep the Screen 1–3 tables. Add the four test paths to the code-mapping list.

Columns stay `מפתח ב-YAML` | `שיטה בדף` | `טסט`.

Screen 4 rows: `title` → `open_screen_4(title)` (navigation only); `screen_number` → not walked; `filters` → `apply_block_filters` (skip `null`) then `read_screen_4_metrics(block)`; `summary`, `kpis`, `optimal_protection` → `read_screen_4_metrics(block)`. Test name `test_authorities_screen4_matches_golden`.

Screen 5 rows: `title` → `open_screen_5(title)`; `view_mode` → not compared, selects `extract_visual_as_table`; `filters` → `apply_block_filters`; `table_data` and `show_as_table_summary` → `read_screen_5_metrics(block)` via the local helper, not `VisualTable.read_rows`.

Screen 6 rows: `title` → `open_screen_6(title)`; `date` and `filters` → `apply_block_filters`; `roles` → `read_screen_6_metrics(block)`.

Screen 7 rows: `title` → `open_screen_7(title)`; `date` and `filters` → `apply_block_filters`; `summary`, `educational_institutions`, `pikud_haoref_compliance`, `daily_trend_summary`, `bottom_tabs_section` → `read_screen_7_metrics(block)`. The bottom-tab row notes the local show-as-a-table helper when the tab is not a native grid.

## Golden-edit rule

Do not edit `data/reshuyot/db_sanity.yaml` for the three current failures.

`show_as_table_summary.סך_הכל` stays `0` when the UI value is empty. The Screen 7 totals leaf stays its golden number when the read is empty. Role counts stay when the card was not located. A different real number is a compare failure and stays in the file.

If a corrected reader still cannot see a field the live UI or export does not contain, delete that field inside the one Screen 5, 6, or 7 block named by the failing path. Do not edit the other blocks in the same change, and do not edit Screen 1–4 blocks.

Stop without editing when the read is empty, `NaN`, `Error`, or a shifted layout and the golden value is a real number or a real sentence.

Keep UTF-8, Hebrew, one key per line, and the existing list indent.

# Contract: Authorities Status Screen 3 Sanity

**Feature**: `060-authorities-screen3-sanity` | **Date**: 2026-12-08

Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged. Root `conftest.py` stays.
Screen 1 and Screen 2 tests stay. Their golden blocks stay. Specs 054, 056, 057, 058, and 059 stay.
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
| Show as a table | `extract_visual_as_table` and `_open_show_as_table` stay the implementation. `_show_table_pattern` still matches `הצג טבלה` and `הצג כטבלה`. Return stays `_back_to_report` (`חזרה לדוח`). |

`core/components/visual_table.py` stays. `_SHOW_TABLE` stays `("הצג כטבלה", "Show as a table")`. Screen 3 does not call `VisualTable.read_rows`.

Sanity conftest stays:

```python
from pages.authorities_status.page import AuthoritiesStatusPage
from tests.helpers.dashboard_fixture import bind_dashboard

authorities_status_dashboard = bind_dashboard(
    AuthoritiesStatusPage, "authorities_status_dashboard"
)
```

## Methods (additive)

### `open_screen_3(self, title: str) -> None`

Opens the Power BI page named by the golden title. The test passes `expected["title"]`.
The page does not hardcode that string.

- Use `title` as a navigation target only. Reuse `_page_nav_labels` and `_click_page_nav`.
- Quote spelling goes through `_quote_spellings`. It is not a golden metric.
- Store `title` for the Screen 3 ready locator (page-name segment), the same way Screen 2 stores `_screen_2_title`.
- If the control is missing and the ready locator is not already visible, raise `AssertionError` naming the title.
- Then `wait_for_screen_3_idle()`.
- The test does not assert `title`.

### `select_screen_3_filter(self, slicer_id: str, value: str) -> None`

Selects one label. The test calls this for `date` when that string is present, then once per filter label.

- Resolve `slicer_id` with the existing `_FILTER_ROLES` table. Known ids: `date`, `district`, `sub_district`.
- Unknown id raises `KeyError` before the metric read.
- `date` reuses `_select_date` with a Screen 3 settle hook.
- For `district` and `sub_district`, when the control is a combobox, build Layer 2 `Slicer` with one `SlicerDefinition` and call `Slicer.select`. `core/` is not edited.
- When the control is the existing sandbox input, reuse that path, then `wait_for_screen_3_idle()`.
- Do not clear existing labels before the click.
- The settle hook, on `after_select`, runs `wait_for_screen_3_idle` and returns false so `Slicer.select` still checks the combobox text.
- Hebrew role names stay in this page. The test does not contain them.

### `wait_for_screen_3_idle(self) -> None`

- If the report iframe has a visible node whose class contains `spinner`, or a visible node with `aria-busy="true"`, expect that node hidden within `self.timeout`.
- A spinner that is not showing is not a failure.
- Then expect the Screen 3 ready locator (page-name from the stored title) visible within `self.timeout`.
- Does not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`.
- Does not replace `wait_for_screen_1_idle` or `wait_for_screen_2_idle`.

### `screen_3_section_visible(self, section: str) -> bool`

| Section | Visible when |
|---------|----------------|
| `title` | never (navigation only) |
| `date` | the `בחירת תאריך` combobox is visible |
| `filters` | a known Screen 3 slicer control is visible |
| `table_data` | a visible grid has a `רשות` header |
| `show_as_table_summary` | a Screen 3 visual other than that authority grid is visible |
| anything else | false |

### `read_screen_3_metrics(self) -> dict`

Reads Screen 3 after it is open, the declared date and filters are applied, and idle has been waited. Returns the keys in [data-model.md](../data-model.md): `date`, `filters`, `table_data`, `show_as_table_summary`.

- `table_data` is the visible `רשות` grid. Headers are folded (`whitespace` → `_`). Every visible line of a cell is kept. Virtualized rows use `collect_virtualized_rows`.
- `show_as_table_summary` is one dict from `extract_visual_as_table(host, name="show_as_table_summary", prefer_native=False)`. The host is the Screen 3 visual that is not the authority grid. A one-row export is that row. A multi-row export uses the row with no `רשות` value when other rows have it. The call returns through `חזרה לדוח`.
- Does not return `title`. Does not change a slicer. Does not call `read_screen_1_metrics` or `read_screen_2_metrics` as the Screen 3 result. Does not call `VisualTable.read_rows`.
- Does not embed golden numbers, authority names, dates, filter values, or a column whitelist.
- `_read_plain_grid` keeps its current first-line result for Screen 2. A Screen 3 line-joining parameter defaults to the current first-line behavior.

## Test

`tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`

| Item | Value |
|------|--------|
| Test | `test_authorities_screen3_matches_golden` |
| Marker | `sanity` |
| Fixture | `authorities_status_dashboard` |
| Loader | `load_sanity_data()` reading `data/reshuyot/db_sanity.yaml` as UTF-8 |
| Block | `load_sanity_data()["screen_3_reference_yaklar"]` |
| Root path | `dashboard.screen_3_reference_yaklar` |

Walk:

1. Pass `title` to `open_screen_3` when present.
2. Apply `date` through `select_screen_3_filter("date", ...)` when present, then `wait_for_screen_3_idle`.
3. For each `filters` item, in YAML order, apply one label per call. A list is not passed as `str(list)`.
4. Wait for Screen 3 idle.
5. `actual = read_screen_3_metrics()`.
6. For each golden key, skip `title`. Skip a key when `screen_3_section_visible` is false. Otherwise compare with the Screen 2 rules: ints from grouped digits, floats from the displayed number, strings after bidi strip, rows by identity, extra UI rows ignored.
7. If `table_data` or `show_as_table_summary` is in the golden block and was not checked, raise `AssertionError` naming `dashboard.screen_3_reference_yaklar.<key>`.

`_row_identity` order: `name`, `date`, `English_Date`, `מחוז`, `רשות`, else `title`.

Failure text stays `<yaml path>: ui=... golden=...`.

The test body has no Playwright locators and no Hebrew slicer labels.

## Golden file

`data/reshuyot/db_sanity.yaml`

- Default: unchanged.
- Allowed edit: delete a field under `dashboard.screen_3_reference_yaklar` that the corrected export does not return. Keep the row identity key. Edit in place. UTF-8. One key per line. Same sequence indent as the existing `table_data` list. Quote a string that contains a quote or a colon.
- Forbidden: edits under `screen_1_national_status` or `screen_2_service_targets`. A document dump. Writing `NaN`, `Error`, an empty table, or a broken layout into the block.
- Stop without a golden edit when the live UI is empty, `NaN`, `Error`, or broken where the block expects rows.

## Catalog

`docs/COVERAGE_CATALOG.md` section 12 gains a Screen 3 subsection for `dashboard.screen_3_reference_yaklar`:

| YAML key | Page | Test |
|----------|------|------|
| `title` | `open_screen_3(title)` (navigation only) | `test_authorities_screen3_matches_golden` |
| `date` | `select_screen_3_filter("date", ...)` then `read_screen_3_metrics()` | same |
| `filters` | `select_screen_3_filter` per label, then `read_screen_3_metrics()` | same |
| `table_data` | `read_screen_3_metrics()` (visible `רשות` grid) | same |
| `show_as_table_summary` | `read_screen_3_metrics()` via `extract_visual_as_table` | same |

Screen 1 and Screen 2 rows in that section stay. The code map gains `test_screen3_sanity.py`.

## Command

```text
pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v
```

When a shared helper's default output changed:

```text
pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v
```

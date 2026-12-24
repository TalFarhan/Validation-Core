# Research: Credit Consumption Live Sanity Readers

All Technical Context items are known from run `result/runs/20261223_133625`,
the current credit page, the sanity module, and Layer 0 `_report_frame()`.
No **NEEDS CLARIFICATION** remains. Live authority, alerts, and KPI titles
that are not already proven on a Screen 1 screenshot are copied during
implementation. This file does not invent those strings.

## 1. Why KPIs returned `{}`

**Decision**: Rebind `KPI` and `Slicer` to `_report_frame()` at read and
apply time. Keep omitting a missing card. Do not return `{}` when other
cards on the open dashboard can be read. Copy `_KPI_SPECS` titles from the
live cards during implementation. `READY_VISUAL`
`ממוצע הוצאות לקנייה בשגרה` stays the routine-expense title already used
by navigate.

**Rationale**: `__init__` sets `self.dashboard = page.frame_locator("main iframe")`
and constructs `KPI` and `Slicer` on that host. `navigate()`,
`_report_ready_locator()`, and `READY_VISUAL` use `_report_frame()`, which
prefers `main iframe`.content_frame and only then falls back to a frame
locator. The KPI test applied `פורים 2026` and then skipped with
`Missing Page Object reader for kpi_metrics` because `_assert_nested`
treats an empty map as a missing reader. `_read_kpi_card` returns `None`
when the title is not visible, and `read_kpi_metrics` drops every miss.
A wrong frame or a stale title therefore yields `{}`.

**Alternatives considered**:

- Keep the constructor `main iframe` locator. Rejected because the user
  required the same frame as `navigate()` / `READY_VISUAL`.
- Edit Layer 2 `KPI` so every report rebinds. Rejected because this slice
  is credit-only and `core/` stays unless unavoidable.
- Invent replacement KPI titles in planning. Rejected because the last run
  has no Screen 1 screenshot, and the user forbade invented Hebrew titles.

## 2. Why trends, authority, and alerts returned no rows

**Decision**: Point Show as a table at the live visual title. Trends use
`_TRENDS_TITLE` (`סכום הוצאות לפי יום בשבוע`). `TRENDS_CHART` currently
holds `מגמת הוצאות` and is the lookup `read_daily_trends()` uses. Verify
`AUTHORITY_CHART` (`הוצאות לפי רשות`) and `ALERTS_CHART`
(`התרעות לפי תאריך`) against the live Screen 1 and replace either constant
with the painted title when it differs. `_show_as_table_rows` still
returns `[]` on a miss; the test decides skip versus fail.

**Rationale**: Toggle clicks already locate the trends visual by
`_TRENDS_TITLE`. The reader still right-clicks `TRENDS_CHART`. The last
run skipped `daily_trends.expense_amount_line returned no rows` in 2.1 s,
and authority and alerts skipped in under 1 s, which matches a title miss
that never opens the table. `_visual_container` raises when the title is
absent, and `_show_as_table_rows` swallows that and returns `[]`.

**Alternatives considered**:

- Keep `מגמת הוצאות` and add it as an alias. Rejected because the live
  title already stored on the page is `_TRENDS_TITLE`.
- Parse SVG or tooltips. Rejected because 044/046 require Show as a table.
- Invent authority or alerts titles here. Rejected because those strings
  must be copied from the live report.

## 3. Fail versus skip

**Decision**: Edit the sanity helpers so an empty KPI map or an empty row
list fails when the golden block is non-empty. Skip only when the visual
title or export grid is absent from the open page. Add credit-page checks
`any_kpi_card_rendered`, `visual_is_rendered`, and
`export_grid_is_rendered` if the test needs them. Do not broaden skip to
hide a broken reader.

**Rationale**: Spec 046 already required this split. The current helpers
still skip: `_assert_nested` skips on a falsy map, and
`_assert_golden_rows` skips on `if not actual`. The last run used those
skips for KPIs, trends, authority, and alerts. The user now forbids skips
when the dashboard is open and golden data exists.

**Alternatives considered**:

- Leave skip and fix only the readers. Rejected because a later empty read
  would still hide the defect.
- Skip inside the reader. Rejected because skip policy belongs in the test,
  and a missing title must be distinguishable from an empty parse.

## 4. Export viewport, `\xa0`, and golden rows

**Decision**: `read_export_table()` collects every viewport of the Screen 2
grid. Compose Layer 2 `collect_virtualized_rows` with the existing visible
row mapper. Stop when golden keys are found or the table ends. Normalize
`\xa0` and whitespace in `_plain_cell` (or the export mapper) so stored
strings use regular spaces. Keep `quantity` as `int` and `amount` as the
comma-formatted cell string. Comparison keys stay
`(transaction_date, authority_name, sub_category)`. The test may fold the
same whitespace on both sides without rewriting YAML.

**Rationale**: The failure listed only the visible window, amounts
`-15,328.06` through `1,661.00`. Golden `מגאר` amount is `1,944.97`, below
that window. The same visible list also lacked the golden subcategories
for `אופקים`, `טירה`, `גן יבנה`, and `מעלה יוסף`. Visible keys contained
`\xa0` (`רשתות מזון\xa0סופרמרקטים ומרכולים`). `_plain_cell` strips bidi
marks and doubled labels. It does not replace `\xa0`. `_parse_number`
already strips `\xa0` for numbers only.

**Alternatives considered**:

- Sort or filter the golden file so `מגאר` appears in the first viewport.
  Rejected because YAML edits are forbidden.
- Read only visible rows and hope the sort changes. Rejected because the
  last run's sort left every golden export row off the first page.
- Edit `core/components/virtual_grid.py`. Rejected because the helper is
  already report-agnostic and the credit page can compose it.
- Parse `amount` to float. Rejected because `"1,944.97"` must stay a
  comma-formatted string.

## 5. Catalog timeout

**Decision**: Treat the last `[LOAD_TIMEOUT] catalog` as transient. The
verification run retries the full suite once if that timeout happens.
If it repeats, fix credit-page navigation or waits. Do not edit
`core/portal/page.py` unless the credit page cannot recover. Do not
change `LOAD_TIMEOUT_MS`.

**Rationale**: `test_export_page_opens` waited 120 s for the catalog
search box. The screenshot is blank. The next test navigated through
portal search and applied `פורים 2026`. `open_report` retries some
`AssertionError` catalog messages. `LoadTimeoutError` is not in that
retry list. A single blank catalog with a successful following open is
the user's transient case.

**Alternatives considered**:

- Edit Layer 0 catalog waits first. Rejected because the next test opened
  the dashboard, and `core/` is off-limits unless unavoidable.
- Skip `test_export_page_opens` on timeout. Rejected because skips are
  not acceptable.

## 6. Scope and gates

**Decision**: Edit `pages/credit_consumption/credit_consumption_page.py`.
Edit `tests/sanity/credit_consumption_dashboard/test_data_validation.py`
for fail-versus-skip and key normalization. Leave `page.py` as the
re-export unless that import breaks. Leave the golden YAML, `core/`,
`verify_freshness`, and other dashboards unchanged. Gate with the live
sanity command, then credit smoke. Fleet smoke runs only if `core/` is
edited.

**Rationale**: The user named those allowed files and those two pytest
commands. Spec 044 live tasks marked `BLOCKED` are historical. The last
run already executed against the live portal.

**Alternatives considered**:

- Re-plan 044 or 046 in place. Rejected because those directories already
  have plans, and this input is the 2026-12-23 live failure.
- Run the multi-dashboard suite. Rejected unless `core/` changes.

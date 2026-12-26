# Contract: Screen 1 readers and skip guards

**Surface**: `CreditConsumptionPage` on
`pages/credit_consumption/credit_consumption_page.py`, plus skip and
empty-read asserts in
`tests/sanity/credit_consumption_dashboard/test_data_validation.py`.

**Callers**:

- `test_kpi_metrics_match_golden`
- `test_daily_trends_match_golden`
- `test_expenses_by_authority_match_golden`
- `test_daily_alerts_match_golden`

`core/` is not part of this contract. The golden YAML is not edited.

## Frame

KPI cards, slicers, and period controls bind through `_report_frame()`.
That is the same host `navigate()` and `READY_VISUAL` use. Constructor
`page.frame_locator("main iframe")` is not the reader host.

## KPI

`read_kpi_metrics()` returns the nested golden shape. Titles in
`_KPI_SPECS` are the live card captions. A missing card omits that key.
A missing card does not return `{}` for the whole map.

If the dashboard is open and golden `kpi_metrics` is non-empty, an empty
reader result fails. Skip only when no KPI card title is present.

## Charts

Show as a table stays the extraction path.

| Reader | Title rule |
|---|---|
| `read_daily_trends()` | Live title `סכום הוצאות לפי יום בשבוע` |
| `read_expenses_by_authority()` | Live authority title copied from Screen 1 |
| `read_daily_alerts()` | Live alerts title copied from Screen 1 |

If the live title is present and golden rows exist, an empty list fails.
If the live title is absent, the test may skip.

## Unchanged

- Golden values and keys
- `verify_freshness`
- Show as a table menu labels `הצג כטבלה` / `Show as a table`
- Toggle split `key.rsplit("_", 1)`
- `transactions_count_bar` list `values`

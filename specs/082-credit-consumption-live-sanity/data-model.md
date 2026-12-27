# Data Model: Credit Consumption Live Sanity Readers

No new stored entity. The golden file remains
`data/credit/db_sanity_purim2026.yaml`. This slice decides how live
readers bind, which titles they search, when a miss fails, and how an
export row is keyed after scroll and whitespace fold.

## Golden record (unchanged)

`credit_consumption_dashboard` keeps:

| Block | Identity | Notes |
|---|---|---|
| `screen_1_summary.kpi_metrics` | nested keys | Population `10006812`. Percents stay strings `"3.23%"` / `"4.23%"`. |
| `daily_trends_by_toggle` | `date` | Four keys. `transactions_count_bar` uses list `values`. |
| `daily_alerts` | `date` | Two rows. |
| `expenses_by_authority_millions` | `authority` | Four authorities. |
| `screen_2_data_export.export_table_data` | `(transaction_date, authority_name, sub_category)` | Five rows. Authorities `מגאר`, `אופקים`, `טירה`, `גן יבנה`, `מעלה יוסף`. `מגאר` amount `"1,944.97"`, quantity `8`. |

The page never loads this file. Tests load it. No key is added. `מגאר`
is not removed.

## Report frame

| Field | Rule |
|---|---|
| Host | `_report_frame()` |
| Ready visual | `READY_VISUAL` `ממוצע הוצאות לקנייה בשגרה` on Screen 1 |
| KPI bind | Layer 2 `KPI` uses the same host |
| Slicer bind | Layer 2 `Slicer` and period controls use the same host |
| Constructor `main iframe` | Not the reader host |

## KPI card

| Field | Rule |
|---|---|
| Title | Exact live caption stored in `_KPI_SPECS` |
| Path | Golden nested path already on the spec tuple |
| Kind | `number` or `percent` |
| Miss | Omit that key. Do not clear the whole map. |
| Empty map | Failure when the dashboard is open and golden KPIs exist |

## Live visual title

| Visual | Lookup rule |
|---|---|
| Trends | Live title `סכום הוצאות לפי יום בשבוע` is already `_TRENDS_TITLE`. Show as a table uses that string. |
| Authority | Current constant `הוצאות לפי רשות` is verified on Screen 1. If the painted title differs, the constant becomes the live string. |
| Alerts | Current constant `התרעות לפי תאריך` is verified on Screen 1. If the painted title differs, the constant becomes the live string. |
| Absent title | The only skip for that visual |

## Export row

| Field | Type | Rule |
|---|---|---|
| `transaction_date` | string | `DD/MM/YYYY` |
| `authority_name` | string | Folded live text |
| `sub_category` | string | Folded live text. `\xa0` becomes a regular space. |
| `quantity` | int | Parsed whole number |
| `amount` | string | Comma-formatted, for example `"1,944.97"` |
| Other golden fields | string | Folded live text |

Comparison folds `\xa0` and whitespace on the UI key. Golden YAML text
stays as stored.

## Virtualized grid walk

| Field | Meaning |
|---|---|
| Viewport | Rows currently painted in the Power BI grid |
| Scroll step | Next page of the same grid |
| Collected | Deduped rows from every painted viewport |
| Stop | All golden keys found, or scroll can no longer advance, or the page timeout ends |
| Visible-only read | Insufficient. The last run's first viewport ended at amount `1,661.00`. |

## Skip versus fail

| State | Result |
|---|---|
| Visual title or export grid absent | `pytest.skip` |
| Dashboard open, golden data present, reader empty | Failure |
| Golden row missing after a non-empty read | Failure |
| Extra UI keys or rows | Ignored |

## Catalog open

| State | Result |
|---|---|
| First `[LOAD_TIMEOUT] catalog` with a blank page | Retry the suite once |
| Repeated catalog timeout | Navigation or wait defect |
| Later test opens the dashboard | Evidence the first timeout was transient |

# Contract: Screen 2 export scroll and key fold

**Surface**: `CreditConsumptionPage.read_export_table()` and the export
comparison in `test_export_table_match_golden`.

**Caller**: `tests/sanity/credit_consumption_dashboard/test_data_validation.py::test_export_table_match_golden`.

The golden YAML is not edited. `מגאר` stays in `export_table_data`.

## Read

1. Open Screen 2 and apply YAML `top_bar` plus `side_bar`.
2. Locate the visible export `grid` or `table` through `_report_frame()`.
3. Walk every virtualized viewport until each golden key is present or
   the table ends.
4. Map headers through `_EXPORT_HEADERS`.

A visible-only read is not sufficient. The last run's first viewport
ended at amount `1,661.00` and did not include golden `מגאר`
`"1,944.97"`.

## Shape

| Field | Rule |
|---|---|
| Key | `(transaction_date, authority_name, sub_category)` |
| `quantity` | `int` |
| `amount` | comma-formatted string, for example `"1,944.97"` |
| Text cells | `\xa0` and repeated whitespace fold to a regular space |

Golden strings are compared after the same fold. The YAML file is not
rewritten.

## Required golden authorities

The green comparison includes:

- `מגאר`
- `אופקים`
- `טירה`
- `גן יבנה`
- `מעלה יוסף`

Extra UI rows are ignored.

## Fail versus skip

If the export grid is rendered and golden rows exist, an empty read
fails. Skip only when the grid is absent.

## Unchanged

- `open_export_page()`
- Screen 2 title `צריכת אשראי - ייצוא נתונים`
- `verify_freshness`

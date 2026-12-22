# Data Model: Fix Authorities Sanity Failures From Run 20261222_094125

No new stored entity. The golden file remains `data/reshuyot/db_sanity.yaml`. This slice decides which live table view is already open, which painted survey digit is read, and when a golden value may change after DWH verification.

## Golden blocks

| Block | Field | Current value | Consumer |
|---|---|---|---|
| `screen_1_national_status` | `survey_status.filled` | `18` | `read_screen_1_metrics` |
| `screen_1_national_status` | `survey_status.out_of` | `18` | same survey read |
| `screen_2_service_targets` | `date` | `10/03/2026` | Screen 2 apply |
| `screen_2_service_targets` | `filters.district` | `מחוז דרום` | Screen 2 apply |
| `screen_2_service_targets` | `filters.sub_district` | `נפת לכיש` | Screen 2 apply |
| `screen_2_service_targets` | `protection_data.mamad_mamak.count` | `313848` | `_read_protection_data` |
| `screen_2_service_targets` | `protection_data.mamad_mamak.population_percentage` | `50.8` | same |
| `screen_5_tasks_and_targets` | `view_mode` | `הצג טבלה` | `_view_mode_is_table` |
| `screen_5_tasks_and_targets` | `show_as_table_summary` | painted totals including `סך_הכל: 0` | `_read_summary_record` |
| `screen_7_educational_institutions` | `alerts.table_data[0].רשות` | `מטה יהודה` | Screen 7 alerts read |
| `screen_7_educational_institutions` | `alerts.table_data[0].מתחילת_המלחמה` | `5434` | same |

Reader-fix slices do not edit the golden file. Screen 2 and Screen 7 values change only after DWH verification.

## Screen 5 table view

| Field | Meaning |
|---|---|
| `view_mode` | `הצג טבלה`. The page is already a table. |
| Compact back control | Visible `חזרה לדוח` |
| Open grid | Visible table or pivot, often with column `רשות` |
| Hierarchy menu | `הצג את הרמה הבאה`, `הרחב לרמה הבאה` |
| Summary source | Totals row on the visible table, not a second Show-as-a-table open |

State of a Screen 5 summary read:

1. **Report** — screen navigation is visible. `חזרה לדוח` is absent.
2. **Table view** — `חזרה לדוח` is visible. The grid may include `רשות`.
3. **Summary read** — totals come from the open table or pivot.
4. **Returned** — `finally` clicks `חזרה לדוח`. Navigation titles are visible again.
5. **Stuck** — Screen 5 ends while `חזרה לדוח` is still visible. Screens 6 and 7 cannot open.

A grid with `רשות` is not, by itself, Show as a table. Screen 3 uses that column on the normal report. Compact `חזרה לדוח` is the open-export signal.

## Screen 1 survey card

| Field | Meaning |
|---|---|
| Caption | `רשויות הזינו את הסקר` |
| Painted digit | SVG `text` / `tspan` on the visible card |
| Accessible name | `svg[aria-label^='GOALS_COUNT_MUNI']` |
| Success | Painted digit, currently `18` on the Haifa view |
| Fallback | First digit in `aria-label` only when painted text has no digit |

`aria-label` `53` is not the Screen 1 filled count when the card paints `18`.

## Screen 2 protection bucket

| Field | Live UI on run `20261222_094125` | Golden |
|---|---|---|
| `mamad_mamak.count` | `317,607` | `313848` |
| `mamad_mamak.population_percentage` | `51.4` | `50.8` |
| `shared_shelter.count` | `195,307` | `196517` |
| `shared_shelter.population_percentage` | `31.6` | `31.8` |
| `public_shelters_capacity.count` | `37,347` | `37347` |
| `public_shelters_capacity.population_percentage` | `6.0` | `6.0` |
| `without_shelter.count` | `64,035` | `65462` |
| `without_shelter.population_percentage` | `10.4` | `10.6` |

These rows are verification inputs. They are not approved YAML edits.

## Screen 7 alerts row

| Field | Meaning |
|---|---|
| Tab | `התרעות` |
| Time range | `מתחילת המלחמה` |
| Identity | `מטה יהודה` |
| Golden measure | `5434` |
| Reported live measure | `4843` once Screen 7 can open |
| This run | Screen 7 did not open |

## DWH verification record

| Field | Meaning |
|---|---|
| Screen | `2` or `7` |
| Golden path | YAML key under `dashboard` |
| Live UI | Painted value after filters |
| DWH value | Read-only warehouse result for the same date and filters |
| Decision | Update YAML only when DWH equals live UI and differs from golden |

Authorities currently have no `db/clients/` module. The verification still uses the read-only SQL Server connection. Business SQL stays out of the page object and out of `core/`.

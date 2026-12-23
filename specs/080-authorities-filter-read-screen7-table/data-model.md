# Data Model: Screen 1 Filter Read After Date, Screen 7 Show as a Table

No new stored entity. The golden file remains `data/reshuyot/db_sanity.yaml`. This slice decides when Screen 1 live filter labels are readable, and when Screen 7 alerts may open or leave Show as a table.

## Golden blocks

| Block | Field | Current golden | Consumer |
|---|---|---|---|
| `screen_1_national_status` | `filters.district` | `מחוז חיפה` | Screen 1 apply and `read_screen_1_metrics` |
| `screen_1_national_status` | `filters.sub_district` | `נפת גדור` | same |
| `screen_1_national_status` | `date` | `15/06/2025` | Screen 1 date apply, read last |
| `screen_7_educational_institutions` | `date` | `10/06/2026` | `apply_block_filters` |
| `screen_7_educational_institutions` | `bottom_tabs_section.alerts.tab_name` | `התרעות` | `_read_tab_section` |
| `screen_7_educational_institutions` | `alerts.time_range_filter` | `מתחילת המלחמה` | tab time-range click |
| `screen_7_educational_institutions` | `alerts.table_data` | rows keyed by `רשות` and `מתחילת_המלחמה` | alerts table read |

This slice does not change golden values.

## Screen 1 live filters

| Field | Meaning |
|---|---|
| District control | `בחירת מחוז`. Live label `מחוז חיפה`. |
| Sub-district control | `בחירת נפה`. Live label `נפת גדור`. |
| Date control | `בחירת תאריך`. Live value `15/06/2025`. |
| Chip | SmartFilter token in the sandbox frame. |
| Placeholder | `בחירת מחוז` or `בחירת נפה`. Not a selected label. |
| Empty read | `district=""` or `sub_district=[]`. |

Apply order:

1. `district`
2. wait until the district label is live and the report is idle
3. `sub_district`
4. wait until both labels are live and the report is idle
5. date last
6. wait until district and sub-district labels are live again
7. read district, then sub-district, then date

State of a Screen 1 filter read:

1. **Applied** — district and sub-district labels were live after selection.
2. **Date refresh** — date is applied. Chips may disappear.
3. **Labels restored** — live district and sub-district labels are present again.
4. **Read** — metrics return the live labels, then the date.
5. **Empty read** — metrics return `""` or `[]` while the screenshot still paints the labels.

## Screen 7 alerts table

| Field | Meaning |
|---|---|
| Tab | `התרעות` |
| Time range | `מתחילת המלחמה` |
| Distinctive header | folded `מתחילת המלחמה` |
| Non-matching grid | visible table with `סה"כ אירועים` |
| Chart plot | large SVG `rect`, about `1862` by `898` on the failing run |
| Hierarchy menu | `הצג את הרמה הבאה`, `הרחב לרמה הבאה` |
| Show as a table | `הצג כטבלה` or `Show as a table` |
| Export return | compact `חזרה לדוח` |

State of a Screen 7 alerts read:

1. **Tab open** — `התרעות` is selected. `מתחילת המלחמה` is clicked.
2. **Measure grid visible** — a tab grid shows `מתחילת המלחמה`. Read it. Do not open the menu.
3. **Menu needed** — no distinctive-header grid. Open Show as a table.
4. **Hierarchy miss** — the menu has drill commands and no `הצג כטבלה`. Retry from the visual header.
5. **Table open** — `חזרה לדוח` is visible. Read the split grid.
6. **Returned** — `finally` leaves table view. The next tab can open.
7. **Menu miss kept** — Show as a table never opened. Leftover menus are dismissed. The original menu error is the failure.

## Validation rules

- Screen 1 `filters.district` equals the live district label.
- Screen 1 `filters.sub_district` contains every golden sub-district label.
- A placeholder or empty chip list is not a successful Screen 1 filter read.
- Screen 7 alerts rows keep identity `רשות` and measure `מתחילת_המלחמה`.
- A grid that only shares `רשות` is not the alerts measure table.
- `core/` stores none of these labels.

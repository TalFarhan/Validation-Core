# Data Model: Stabilize Authorities Status Dashboard Sanity Tests

No new stored entity. The golden file remains `data/reshuyot/db_sanity.yaml`. This slice decides which live date and district are active, and which painted survey count is read.

## Golden blocks

| Block | Field | Current value | Consumer |
|---|---|---|---|
| `screen_1_national_status` | `date` | `15/06/2025` | `select_screen_1_filter("date", ...)` |
| `screen_1_national_status` | `filters.district` | `מחוז חיפה` | `select_screen_1_filter("district", ...)` then `read_screen_1_metrics` |
| `screen_1_national_status` | `filters.sub_district` | `נפת גדור` | applied after district |
| `screen_2_service_targets` | `date` | `10/03/2026` | `select_screen_2_filter("date", ...)` |
| `screen_4_protection_and_activation` | `summary.רשויות_הזינו_את_הסקר` | `1` | `read_screen_4_metrics` |
| `screen_4_protection_and_activation` | `summary.רשויות_מתוך` | `259` | same summary walk, after the survey count |
| `screen_6_yaklar_attendance` | `date` | `09/06/2026` | passing Screen 6 apply; leftover value on the reused tab |
| `screen_7_educational_institutions` | `date` | `10/06/2026` | `apply_block_filters` |

The golden file is not edited.

## Date combobox

| Field | Meaning |
|---|---|
| Accessible name | `בחירת תאריך` |
| Shown value | Combobox text containing `DD/MM/YYYY` |
| Open rows | Radios in the open date list, including `היום` |
| Success | Combobox text contains the requested date |
| Failure | Combobox still shows another date, or the target row is not found after the list stops moving |

State of a date apply:

1. **Idle** — combobox shows the current screen date.
2. **Open** — list is visible. The first viewport may omit an older golden date.
3. **Searching** — the list scrolls until the target row is visible or the last visible row stops changing.
4. **Applied** — combobox contains the YAML date.
5. **Rejected** — after click and one retry, the combobox still shows the previous date. Raise.

A leftover Screen 6 date `09/06/2026` is a valid starting state for Screen 7. It is not a successful Screen 7 apply.

## District control

| Field | Meaning |
|---|---|
| Accessible name | `בחירת מחוז` |
| Live shapes | Report combobox, sandbox chip input, or both |
| Success | Shown label `מחוז חיפה` |
| Empty read | `""`, placeholder `בחירת מחוז`, or national unfiltered counts |
| Clear control | Eraser or "Show all entries" icon beside the chevron, when present |

State of Screen 1 district:

1. **Unfiltered** — dropdown shows `בחירת מחוז`. Screenshot counts are national.
2. **Opening** — list opens from the chevron or from a point away from the clear icon.
3. **Applied** — live control shows `מחוז חיפה`.
4. **Rejected** — select returns while the live control does not show `מחוז חיפה`. Raise before the metrics compare.

Screen 1 read uses the same live control. A sandbox chip is preferred when present. Combobox text is the fallback.

## Screen 4 survey card

| Field | Meaning |
|---|---|
| Caption | `רשויות הזינו את הסקר` |
| YAML key | `רשויות_הזינו_את_הסקר` |
| Painted count | Digit `1` on the evidence screenshot |
| Companion line | `1 רשויות מתוך 259` |
| Alternate paint | SVG `text.value` / `tspan` when `inner_text` omits the digit |
| Empty read | `""` while the card is visible is a reader miss |

Validation: the returned value must parse as the golden integer `1`. The reader does not substitute `1` for a missing digit.

## Passing screens used as regression

| Screen | Why it stays in the gate |
|---|---|
| Screen 3 | Shared `_select_date` with golden `10/06/2026` |
| Screen 5 | Shared block filters and idle wait |
| Screen 6 | Shared `_select_date` with golden `09/06/2026`, and district `מחוז צפון` |

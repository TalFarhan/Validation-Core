# Research: Fix Authorities Sanity Failures From Run 20261222_094125

Evidence is run `result/runs/20261222_094125`. Screens 3 and 4 passed. Screens 1, 2, 5, 6, and 7 failed.

## 1. Why Screen 5 reopens Show as a table on an already-open grid

**Decision**: When `view_mode` is `הצג טבלה` and `חזרה לדוח` is already visible, read the open table or pivot. Do not call `_open_show_as_table`. Treat visible compact `חזרה לדוח` as an open export view even when the grid has a `רשות` column. Put the Screen 5 return-to-report in `finally`, including when the summary read raises. At the start of `open_screen_by_title`, click `חזרה לדוח` when it is visible.

**Rationale**: Screen 5 failed in 248 s with:

```text
show_as_table_summary: 'הצג כטבלה' was not in the context menu
(items=['הצג את הרמה הבאה', 'הרחב לרמה הבאה'],
 hit={'tag': 'DIV', 'cls': 'interactive-grid innerContainer', 'w': 1224, 'h': 702})
```

The call path is `read_screen_5_metrics` → `read_block_metrics` → `_read_summary_record` → `_read_wide_menu_rows` → `_open_show_as_table`. `_view_mode_is_table` is true because YAML `view_mode` is `הצג טבלה` and `_show_table_pattern` matches `הצג\s*כ?\s*טבלה`.

The failure screenshot is already table view: compact `חזרה לדוח`, header `הזנות יקל"ר מלאות לייצוא`, and a grid whose first column is `רשות` with row `שפיר`. The same screenshot still shows summary values `100`, `95`, and `0`. Right-clicking that grid opens hierarchy commands, not `הצג כטבלה`.

`_read_wide_menu_rows` calls `_open_show_as_table` before `try`. The menu miss never enters `finally`, so `_back_to_report` does not run. Screens 6 and 7 then fail in under one second. Their control lists include `חזרה לדוח` and omit the screen titles. The Screen 6 screenshot is the same Screen 5 table.

`_non_authority_export_grid` skips any grid whose header index for `רשות` is `>= 0`. Screen 5's open export grid has that column, so `_export_grid_open` is false. `_back_to_report` then treats a missed click as a clean return when that helper is false. `_show_table_confirmed` already accepts `_export_back_visible`. The summary path does not use that check before reopening the menu.

`_read_table_rows` already prefers a native grid or pivot. Screen 5 `table_data` is compared before `show_as_table_summary`. The test reached the summary key, so the detail table was readable. The summary path still forces `_read_wide_menu_rows`.

**Alternatives considered**:

- Keep reopening `הצג כטבלה` and add more right-click points. Rejected because the grid is already the table view, and the live menu has no Show-as-a-table item.
- Drop the `רשות` skip in `_non_authority_export_grid` for every grid. Rejected because Screen 3's authority table also has `רשות`. Open export view is identified by `חזרה לדוח`.
- Edit Screen 5 YAML `view_mode`. Rejected because the live page is already in that view, and the golden summary values are visible on the screenshot.
- Change `core/` navigation. Rejected by the slice constraint. `open_screen_by_title` already lives on the authorities page.

## 2. Why Screen 1 reads survey count 53 while the card paints 18

**Decision**: For Screen 1 `survey_status.filled`, locate the visible survey card beside `רשויות הזינו את הסקר` and read painted SVG `text` / `tspan` first. Use `aria-label` only when painted text has no digit. Do not change `data/reshuyot/db_sanity.yaml`. Keep the change on the Screen 1 survey read. Do not reverse `_digit_text` for every SVG caller.

**Rationale**: The assertion is `dashboard.screen_1_national_status.survey_status.filled: ui='53' golden=18`. The screenshot shows Haifa filters applied, date `15/06/2025`, and the painted count `18` under `רשויות הזינו את הסקר`. Other Screen 1 sections on that screenshot match the golden Haifa view (`16` coping well, `18` of `18`).

`_read_survey_status` calls `_survey_measure_text("svg[aria-label^='GOALS_COUNT_MUNI']")`, which calls `_digit_text`. `_digit_text` returns the first number in `aria-label` before it looks at `text` / `tspan`. Spec 053 originally required the painted `tspan` or `text`. The current helper prefers the accessible name. On this run that name is stale (`53`) and the painted text is `18`.

Screen 4 already reads painted card text in `_survey_filled_count` and uses `_digit_text` only as a later fallback. Screen 4 passed on this run. A global `_digit_text` rewrite would also change `_count_for_heading` and Screen 1 facility SVG reads (`unknownCenter`, `openPartMigun`). Those callers are not this failure.

**Alternatives considered**:

- Change the golden `filled` value to `53`. Rejected because the screenshot paints `18`, and the user forbade a golden edit for this reader bug.
- Prefer painted text inside `_digit_text` for every SVG. Rejected for this slice because Screen 1 status counts already passed through that helper, and Screen 4 has its own painted-first path.
- Read `inner_text` of the whole survey section. Rejected because Power BI can omit SVG digits from `inner_text`. The painted `text` / `tspan` node is the source.

## 3. Why Screen 2 protection counts differ from the golden file

**Decision**: Leave Screen 2 reader code unchanged. After Screen 5 navigation is fixed, re-read Screen 2. Verify every `protection_data` bucket against DWH for date `10/03/2026`, district `מחוז דרום`, and sub-district `נפת לכיש`. Update `data/reshuyot/db_sanity.yaml` only when DWH matches the live UI.

**Rationale**: Screen 2 failed in 23.8 s with `protection_data.mamad_mamak.count: ui='317,607' golden=313848`. `_read_protection_data` reads the painted protection block. The screenshot shows:

| Bucket | Live UI | Golden |
|---|---|---|
| `mamad_mamak` | `317,607` / `51.4%` | `313848` / `50.8` |
| `shared_shelter` | `195,307` / `31.6%` | `196517` / `31.8` |
| `public_shelters_capacity` | `37,347` / `6.0%` | `37347` / `6.0` |
| `without_shelter` | `64,035` / `10.4%` | `65462` / `10.6` |

The compare stops at the first mismatch. The screenshot is the filtered Screen 2 view, not a national leftover. Coverage catalog section 12 states authorities sanity has no warehouse client: `db/clients/` currently has fleet and alerts only. Constitution V still requires DWH as the source of truth before a golden value changes. The verification uses the existing read-only `db.connection.create_db_engine`. It does not add SQL to the page or to `core/`.

**Alternatives considered**:

- Update YAML from the screenshot immediately. Rejected because the user required a DWH check first.
- Change `_read_protection_data` to keep returning the old golden numbers. Rejected because the live cards paint the new counts.
- Add `db/clients/reshuyot.py` in this planning slice. Rejected until the warehouse tables for these measures are identified during the DWH step.

## 4. Why Screen 7 is expected to mismatch after navigation is unblocked

**Decision**: Treat Screen 7's current failure as a navigation leftover from Screen 5. After Screens 6 and 7 can open, run Screen 7 and record the live `alerts.table_data` value for `מטה יהודה` / `מתחילת_המלחמה`. The user reports a known live value `4,843` against golden `5434`. Confirm that live value on the unblocked run, then verify it against DWH before any YAML edit. Do not change Screen 7 reader code in this slice unless the unblocked run shows a new reader failure.

**Rationale**: On run `20261222_094125`, Screen 7 never opened. The error is `Screen navigation control for 'פתיחת מוסדות חינוך' was not visible`, and the control list includes `חזרה לדוח`. Spec 070 recorded golden `5434` from an earlier successful Show-as-a-table read. A later live `4,843` is a data compare, not the current navigation error.

**Alternatives considered**:

- Edit `5434` now from the known mismatch. Rejected because this run has no Screen 7 screenshot, and DWH has not been checked.
- Change the alerts Show-as-a-table reader before Screen 7 can open. Rejected because the current Screen 7 failure happens in `open_screen_by_title`.

## 5. Feature directory

**Decision**: Create `specs/079-authorities-run-094125-failures` and point `.specify/feature.json` here. Leave spec 078 in place.

**Rationale**: `setup-plan.ps1` resolved the pinned directory `specs/078-authorities-sanity-stabilize`. That plan is for run `20261220_084406` and a different failure set. This command's input is run `20261222_094125`.

**Alternatives considered**:

- Overwrite spec 078. Rejected because that slice already has a plan, research, and tasks for different root causes.
- Plan only in chat and skip spec artifacts. Rejected because `/speckit-plan` requires `plan.md`, `research.md`, `data-model.md`, contracts, and `quickstart.md`.

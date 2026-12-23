# Research: Screen 1 Filter Read After Date, Screen 7 Show as a Table

Evidence is run `result/runs/20261223_095449`. Screen 1 and Screen 7 both failed. Checkout stays `test/rescue-dashborad`.

## 1. Why Screen 1 reads empty district while the screenshot paints Haifa

**Decision**: Keep Screen 1 apply order as district, then remaining non-date filters, then date last. After the date settles, wait until live `district` and `sub_district` labels are present again. Read those labels before the date in `read_screen_1_metrics`. Do not return `""` or `[]` while the live controls still paint the selected labels. A timeout raises with the shown labels. Do not edit `data/reshuyot/db_sanity.yaml`.

**Rationale**: Run `20261223_095449` failed with:

```text
dashboard.screen_1_national_status.filters.district: ui='' golden='מחוז חיפה'
```

The failure screenshot paints date `15/06/2025`, `מחוז חיפה`, `נפת גדור`, survey `18` of `18`, and coping-well count `16`. The steps CSV shows district, then remaining slicers, then date, then idle, then read. The working-tree test already applies the date last. The remaining failure is the read.

Run `20261223_091057` failed with `filters.sub_district: ui=[] golden=['נפת גדור']` on the same painted Haifa view. `_assert_tree` stops at the first mismatch, so an empty district hides a later empty sub-district.

`read_screen_1_metrics` currently reads district, then date, then sub-district. `_live_filter_labels` waits up to `DEFAULT_TIMEOUT` (15000 ms) for matching SmartFilter chips, then falls back to combobox text. A placeholder `בחירת מחוז` or empty combobox becomes `""`. After the date apply, those chips can disappear while the report refreshes. `wait_for_screen_1_idle` only waits for a spinner and the report-ready locator. That wait is not a live-label wait.

`select_screen_1_filter` already calls `_require_filter_label` after district and sub-district. The labels were live at apply time. The empty read happens after the later date apply.

**Alternatives considered**:

- Apply the date first, matching Screens 2 and 3. Rejected because the working-tree Screen 1 path already applies the date last and still reads empty labels. Spec 078 recorded the older date-first path, where the screenshot itself showed empty dropdowns. This run's screenshot paints the filters.
- Edit the golden district or sub-district. Rejected because the screenshot paints the golden labels.
- Lengthen only `wait_for_screen_1_idle`. Rejected because idle already passed and the reader still returned empty labels.
- Change `Slicer` in `core/`. Rejected by the slice constraint. Screen 1 chips are read on the authorities page.

## 2. Whether other screens need the same date-last apply

**Decision**: Leave Screens 2–7 apply order unchanged in this slice. Screen 1 is the empty-filter read. Screen 7 in run `20261223_095449` failed on the alerts table, not on a filter compare.

**Rationale**: Screen 2 and Screen 3 tests still apply the date, then slicers. Both passed in run `20261223_091057`. Screens 4–7 call `apply_block_filters`, which applies `date` first and then non-null filters. Screen 7 golden filters are mostly `null`, with `מדיניות_התגוננות: "חלקית"`. The Screen 7 screenshot in run `20261223_095449` is the alerts tab with a painted chart and table. The failure is `'הצג כטבלה' was not in the context menu`, then `'חזרה לדוח' did not leave Show as a table`.

**Alternatives considered**:

- Reorder every authorities screen to date-last. Rejected because Screens 2 and 3 currently pass, and Screen 7's live failure is the table menu.
- Change `apply_block_filters` for Screens 4–7. Rejected for the same reason. A later live empty-filter read on those screens would be a separate slice.

## 3. Why Screen 7 alerts opens a hierarchy menu instead of Show as a table

**Decision**: After `מתחילת המלחמה`, wait for a tab grid whose headers include the golden measure `מתחילת המלחמה` and read that grid when it is present. When Show as a table is still required, `_open_show_as_table` treats a hierarchy-only menu as a miss, dismisses it, and retries from the visual header or more-options control. Do not keep right-clicking the plot rectangle as the only path. Do not edit the golden file.

**Rationale**: Run `20261223_095449` failed in `_read_tab_section`:

```text
התרעות: 'הצג כטבלה' was not in the context menu
(items=['הצג את הרמה הבאה', 'הרחב לרמה הבאה', 'הצג את הרמה הבאה', 'הרחב לרמה הבאה'],
 hit={'tag': 'rect', 'cls': '[object SVGAnimatedString]', 'w': 1862, 'h': 898})
```

The screenshot shows the alerts bar chart, an open hierarchy menu, and a table under the chart with columns `רשות`, `סה"כ אירועים`, `שינוי אחרון`, and `פער`. The golden measure is `מתחילת_המלחמה`. `_grid_matches_distinctive` looks for that measure, so the painted `סה"כ אירועים` grid does not satisfy the already-visible-grid branch. The reader then calls `_open_show_as_table(self._open_tab_chart(), tab_name)`. `_open_tab_chart` picks the lowest visual that is not already a grid. The hit record is the chart plot rectangle. Right-clicking that plot opens drill commands, not `הצג כטבלה`.

Screen 7 passed in run `20261223_094703` about seven minutes earlier. The menu path is flaky.

Spec 070 required Show as a table only when the distinctive-header grid is absent, and left `_open_show_as_table` byte-for-byte. This slice is allowed to stabilize that helper because the live menu is hierarchy-only.

**Alternatives considered**:

- Read the painted `סה"כ אירועים` grid as `מתחילת_המלחמה`. Rejected because those are different measures.
- Click `שבוע אחרון` to reveal another table. Rejected. Spec 070 already keeps that control as a confirm-only label.
- Add more plot right-click points. Rejected because the hit is already the plot, and the live menu has no Show-as-a-table item.
- Change `core/` visual helpers. Rejected by the slice constraint.

## 4. Why `_back_to_report` replaces the Screen 7 menu error

**Decision**: `_read_tab_section` keeps `finally: _back_to_report(...)`. When Show as a table never opened, `_back_to_report` dismisses a leftover menu and returns cleanly if the export grid is closed. It does not raise `'חזרה לדוח' did not leave Show as a table` in that case. When Show as a table did open, `חזרה לדוח` must leave table view before the next tab. The original `_open_show_as_table` error stays the failure.

**Rationale**: The pytest summary for run `20261223_095449` is:

```text
התרעות: 'חזרה לדוח' did not leave Show as a table (back_visible=True, export_grid=False)
```

The traceback shows `_open_show_as_table` raised first. `finally` then called `_back_to_report`. `_export_view_open` is true when compact `חזרה לדוח` is detected, even if `_export_grid_open` is false. The screenshot still shows the hierarchy menu and does not show `חזרה לדוח`. A compact-back hit with no export grid is not a successful table open. Raising from `finally` hides the menu miss.

Spec 070 already required that a menu miss keep the open-menu items, and that `finally` must not click a back control that is not there. The current helper still raises when compact back is detected and the click does not clear it.

**Alternatives considered**:

- Remove `finally` from `_read_tab_section`. Rejected because a successful Show-as-a-table read still needs to return to the report before the next tab.
- Treat every compact `חזרה לדוח` as an open export view, including Screen 7. Rejected for the menu-miss path, where the export grid is closed.
- Ignore `_back_to_report` failures on every screen. Rejected because Screen 5 still needs a real return from table view.

## 5. Golden file and working tree

**Decision**: This slice does not edit `data/reshuyot/db_sanity.yaml`. Uncommitted golden edits already on the checkout stay outside this plan. Implementation does not revert them and does not add more value changes.

**Rationale**: The user request is filter-read order and Screen 7 table stability. Screen 7 data compares appeared in earlier runs (`מטה יהודה` `4,843` against `5434`, later YAML `4770`). Those compares are reachable only after the table path is stable. This slice does not treat them as the current failure.

**Alternatives considered**:

- Update Screen 7 YAML in the same slice. Rejected because the latest Screen 7 failure never reached the compare.
- Revert uncommitted YAML before planning. Rejected because planning does not edit product files.

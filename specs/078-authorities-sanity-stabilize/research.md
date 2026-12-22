# Research: Stabilize Authorities Status Dashboard Sanity Tests

Evidence is run `result/runs/20261220_084406`. Screens 3, 5, and 6 passed. Screens 1, 2, 4, and 7 failed.

## 1. Why Screen 1 reads district as empty

**Decision**: Treat Screen 1 district as unapplied on the failing run. After `select_screen_1_filter("district", "מחוז חיפה")`, require the live district control to show `מחוז חיפה`. Open the dropdown from the chevron or from a point away from any clear/eraser icon. Read `filters.district` from that same live control, using the Screen 2 fallback already in `_selected_filter_label`: sandbox chip first, then combobox text. Do not keep `Slicer.select` as a silent success when the combobox still shows `בחירת מחוז`.

**Rationale**: The test applied the golden date and then the golden slicers. Date `15/06/2025` is visible on the failure screenshot. The same screenshot shows national counts `241` filled of `259`, empty `בחירת מחוז` and `בחירת נפה` dropdowns, and none of the Haifa golden counts (`18` of `18`). `read_screen_1_metrics` then returned `district=""`.

`select_screen_1_filter` uses `Slicer.select` when a combobox named `בחירת מחוז` exists. Otherwise it calls `_select_sandbox`. `Slicer.select` retries twice and returns on the second attempt even when `_dropdown_shows_selection` is false, because `_screen_1_settle` always returns false. `_select_sandbox` fills the sandbox input and does not verify a chip. The Screen 1 test does not assert the district after select. `read_screen_1_metrics` reads only `_chips("בחירת מחוז")`. Screen 2 already falls back to combobox text in `_selected_filter_label`. Screen 1 does not.

The command input proposed that a center click hit a "Show all entries" eraser and cleared a selected value. The screenshot shows placeholders, not a cleared chip after a successful Haifa filter. The eraser remains a click-target risk when the live control is a dropdown with a clear icon. The observed failure is that Haifa never became the active district.

**Alternatives considered**:

- Editing `data/reshuyot/db_sanity.yaml` to the national unfiltered view. Rejected because the golden block is the Haifa district view.
- Changing `Slicer.select` so every report retries until the combobox label matches. Rejected because that changes Layer 2 for fleet and every other slicer caller. Constitution III then requires fleet smoke. The authorities page can verify its own district control.
- Reading only sandbox chips, leaving selection unverified. Rejected because the screenshot shows report dropdowns, and `_chips` returns `""` when no token is present.

## 2. Why Screen 2 cannot see `10/03/2026`

**Decision**: Keep `_pick_open_date` as the date-row picker. Make its existing scroll loop actually move the open date list. Scroll the visible listbox or popup scroller, wait until the last visible date row changes, and stop when the target row is visible, the list stops moving, or the bounded budget ends. Raise `_raise_date_not_visible` only after that search. Do not add a second independent scroll helper.

**Rationale**: `_pick_open_date` already loops 40 times down and 40 times up, calling `_visible_date_choice` and `_scroll_date_list`. Screen 2 failed in 8.82 s. The screenshot shows the date list still open at the top, with `היום`, `15/06/2025`, `26/10/2026`, `10/06/2026`, `09/06/2026`, `08/06/2026`, `07/06/2026`, `26/04/2026`, and `25/04/2026`. Golden `10/03/2026` is older than `25/04/2026`. The error rows were `['היום', '26/10/2026', '10/06/2026', '09/06/2026', '08/06/2026', '07/06/2026', '26/04/2026', '25/04/2026']`.

`_scroll_date_list` returns false when the first visible row text does not change within 800 ms. `_date_scroll_container` looks for `[class*='scrollRegion']`. If that node is missing or is not the date-list scroller, the helper falls back to a mouse wheel on the first visible row. A false return breaks the inner loop. That matches a short failure with the list still at the top.

The command input described `_pick_open_date` as having no scroll. The current method already intends to scroll. The fix is to make that scroll move this Power BI list, using the open `[role='listbox']` or popup scroller and a last-visible-row stop condition.

**Alternatives considered**:

- Typing `10/03/2026` into the date combobox. Rejected because Screen 1, 3, 5, and 6 already select dates from this radio list, and `_select_date` verifies the combobox after a list pick.
- Changing the golden date to a row already in the first viewport. Rejected because `10/03/2026` is the Screen 2 oracle.
- Calling `collect_virtualized_rows` to click a date. Rejected because spec 053 already recorded that helper as a grid walker, not a date-row clicker.
- Adding the same scroll loop to `core/` `Slicer`. Rejected because date rows on this report are radios, and Layer 2 `Slicer.select` looks for `option` inside a named listbox.

## 3. Why Screen 4 survey count is empty

**Decision**: Read `רשויות_הזינו_את_הסקר` from the Screen 4 survey card. Accept the painted digit on the `רשויות מתוך` line, a pure number beside the caption, and SVG `text` / `tspan` (including `text.value`) when visual `inner_text` omits the digit. Keep `_read_summary` as the Screen 4 summary entry. Do not insert `1` when the card has no digit.

**Rationale**: The failure is `dashboard.screen_4_protection_and_activation.summary.רשויות_הזינו_את_הסקר: ui='' golden=1`. The screenshot shows `1 רשויות מתוך 259` and the caption `רשויות הזינו את הסקר`. The value is painted. The reader missed it.

`summary` is an English container, so `_read_summary` starts from the report body. `_fill_summary` then scopes to the Hebrew caption through `_visual_blob`. `_metric_near` pairs a caption with a pure measure line, then looks at the adjacent line, then accepts `_value_after_label` only when that number also appears within 24 characters after the caption. `1 רשויות מתוך 259` is not a pure measure, so `_measure_text` is false and `_adjacent_number` ignores it. If the digit is only in SVG, `inner_text` can omit it entirely. Screen 1 already reads SVG digits through `_digit_text`. Screen 4 summary does not use that path.

The command input identified SVG `<text class="value"><tspan>1</tspan></text>`. That remains a valid miss path. The screenshot also shows the count as text on the `רשויות מתוך` line, which the current measure pairing does not accept.

**Alternatives considered**:

- Hard-coding `1` for that YAML key. Rejected because the golden compare must stay a UI read.
- Changing `_measure_text` globally so any line containing a digit is a measure. Rejected because that helper is shared by table totals and other summary walks on this page.
- Editing the golden value to match `ui=''`. Rejected because the screenshot shows `1`.

## 4. Why Screen 7 keeps `09/06/2026`

**Decision**: `_select_date` succeeds only when the live date combobox contains the requested value. After a visible row click, re-read the combobox. If it still shows the previous date, click the target row again and wait for the combobox to change. Raise with the shown date and the requested date on a second miss. Re-resolve the `בחירת תאריך` combobox after Screen 7 opens.

**Rationale**: Screen 6 passed with golden date `09/06/2026`. The fixture reuses the open tab. Screen 7 golden date is `10/06/2026`. The test failed in 2.74 s with `Slicer 'date' combobox '09/06/2026' does not contain '10/06/2026'`. The screenshot shows the Screen 7 list open, `10/06/2026` visible, and `09/06/2026` still selected.

The 2.74 s duration rules out a `Slicer.select` option wait: that helper looks for `role=option` and would spend `DEFAULT_TIMEOUT` (15000 ms) if the radio rows were not options. `_pick_open_date` therefore ran, and `10/06/2026` was already in the first viewport, so scroll was not the miss. The click did not change the combobox. `_select_date` already raises when the combobox text does not contain the value. The missing piece is a retry that confirms the radio selection committed before Escape and settle.

**Alternatives considered**:

- Reloading the report between Screen 6 and Screen 7. Rejected because the fixture reuses the tab, and Screen 7 must apply its own golden date on that tab.
- Changing Screen 6 or Screen 7 golden dates so they match. Rejected because those dates are the oracle.
- Treating a visible `10/06/2026` row as success without reading the combobox. Rejected because the current assertion already requires the combobox text, and the screenshot shows the old radio still selected.

## 5. Shared scope and `core/`

**Decision**: Keep every fix on `pages/authorities_status/page.py`. Leave `core/components/slicer.py`, `core/components/kpi.py`, and `core/portal/` unchanged. Leave `data/reshuyot/db_sanity.yaml` unchanged. Leave Screens 3, 5, and 6 tests unchanged unless a page contract cannot satisfy the current assertions. Fleet smoke is not a required gate unless an implementation edit touches `core/`.

**Rationale**: Date picking is shared by `select_screen_1_filter`, `select_screen_2_filter`, `select_screen_3_filter`, and `apply_block_filters`. A scroll or verify change must keep nearby dates working: Screen 1 `15/06/2025`, Screen 3 `10/06/2026`, Screen 6 `09/06/2026`. District labels, date labels, and the survey caption are authorities strings. Constitution II and VII keep them off `core/`. Screens 3, 5, and 6 passed on the evidence run and are the live regression gate.

**Alternatives considered**:

- Extracting a Layer 2 virtualized date picker. Rejected because this radio-list date dropdown is currently an authorities interaction, and Constitution VII rejects a new generic API for one report.
- Updating the four failing tests to skip empty reads. Rejected because the screenshots show the golden values on screen or reachable in the open lists.

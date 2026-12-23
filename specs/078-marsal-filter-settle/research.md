# Research: Marsal Dependent Filter Settle

## 1. Why `sub_district` fails after district is applied

**Decision**: Keep spec 073's caption-to-dropdown lookup. After each sidebar filter is applied, wait until the next filter's YAML label and dropdown are visible and actionable before `_slicer_for`. Do not treat `wait_for_dashboard_idle` as that settle.

**Rationale**: Run `result/runs/20261222_092553` failed in `apply_dashboard_filters` at `pages/marsal/page.py` line 459, then `_slicer_for` line 202: `dashboard.right_sidebar.filters[sub_district]: העוגן לא נמצא ולכן הבלוק לא נבדק`. Dates and district had already been applied. The golden `sub_district` value is `הכל`, so the run never reached a value compare.

`wait_for_dashboard_idle` hides a visible spinner and requires the report ready locator (`מרס"ל`). It does not wait for the dependent slicer. After district `מחוז דן` is selected, Power BI refreshes `נפה`. `_filter_dropdown_name("נפה")` runs once. During that refresh the dropdown can be hidden, so the ancestor walk can hit a parent with several visible dropdowns and return no name. `_slicer_for` then raises immediately.

The failure screenshot shows `נפה` populated with `הכל`, district `מחוז דן`, and dates `28/02/2026`–`07/03/2026`. The control existed by the time the screenshot was taken. The lookup ran too early.

**Alternatives considered**:

- Lengthening `wait_for_dashboard_idle` with a fixed sleep. Rejected because the user asked for a deadline retry, not a long sleep, and idle still would not prove the next dropdown is pairable.
- Waiting only for the Hebrew caption `נפה`. Rejected because the caption can be visible while the dropdown is still refreshing, and a hardcoded caption would violate the no-hardcoded-name contract.
- Changing `wait_for_dashboard_idle` to wait for every sidebar dropdown. Rejected because idle is also used after navigate and after the full apply. The next-filter wait belongs in the filter loop.
- Editing `data/marsel/db_sanity.yaml` so `sub_district` is skipped. Rejected because the golden value is `הכל` and the screenshot already shows that value.

## 2. Retry in `_filter_dropdown_name` and `_slicer_for`

**Decision**: Both methods retry until `self.timeout` (`DEFAULT_TIMEOUT`). `_filter_dropdown_name` keeps polling the existing one-dropdown ancestor walk and records the last miss. `_slicer_for` retries the live-name bind. After the deadline, `_slicer_for` raises the existing anchor and chains the last error. Do not use `BasePage.retry_with_backoff`, because that helper raises `LoadTimeoutError` and would change the missing-anchor contract. Do not add a single long `wait_for_timeout`.

**Rationale**: The current lookup is a single pass over frames and `span.textRun` nodes. A miss returns `""`. `_slicer_for` raises on that empty string with no second attempt. `_read_filter_values` uses the same bind, so a later read can fail the same way. A short poll inside the page timeout matches the cascade: success returns as soon as the dropdown is pairable, and a real miss still fails with `העוגן לא נמצא ולכן הבלוק לא נבדק`.

**Alternatives considered**:

- Retrying only in `apply_dashboard_filters` and leaving the two helpers as single checks. Rejected because the user required retry inside those two methods, and `_read_filter_values` would stay brittle.
- Raising `LoadTimeoutError` from `retry_with_backoff`. Rejected because the sanity contract is the Hebrew anchor for a missing filter block.
- Hardcoding a retry count such as three attempts with a 2 s sleep. Rejected because the user asked for the page timeout/deadline, not a fixed long sleep.

## 3. Toolbar covering the district row

**Decision**: After `Slicer.select`, keep Escape, then move the mouse to a neutral point off the visual, then call `wait_for_dashboard_idle`. Use a page-corner move such as `(8, 8)`, which fleet already uses to dismiss hover chrome. Do not import the fleet helper. Do not edit `core/components/slicer.py`.

**Rationale**: `Slicer.select` force-clicks the combobox and the option, then calls the settle hook. Apply then presses Escape and waits for idle. The pointer stays on the visual. The failure screenshot shows the Power BI toolbar covering the district row. That overlay can hide the caption or dropdown on the next lookup or on a later read of district.

The user required closing the dropdown and moving the mouse to a safe spot. Constitution I keeps click-and-retry on `Slicer`. Pointer dismissal after select is Marsal page cleanup, not a second click sequence.

**Alternatives considered**:

- Editing `Slicer.select` so every report moves the mouse after select. Rejected because this slice is Marsal-only and Constitution III keeps shared slicer defaults unless a shared change is required.
- Hovering a Marsal KPI or the reset button to pull the pointer away. Rejected because those targets are report visuals and can open another toolbar. A corner point off the visual is the safe spot.
- Leaving the pointer and relying only on retry. Rejected because the screenshot shows the toolbar still covering district after the failure, and the user required the mouse move.

## 4. Scope and regression

**Decision**: Edit only `pages/marsal/page.py`. Leave the sanity test, `yaml_screen.py`, `data/marsel/db_sanity.yaml`, and `core/` unchanged. Gate with `pytest tests/sanity/marsal_dashboard/ -m sanity -v`, then repeat the same command. Fleet smoke is required only if an implementation edit touches `core/` or a shared navigation surface.

**Rationale**: The user limited the edit to the Marsal page and forbade golden-file changes. Spec 073 already made the live `aria-label` the `Slicer` anchor. This slice adds settle, retry, and pointer dismissal around that lookup. The Marsal sanity folder currently contains one golden test, so the folder command is the suite. A second run checks that the cascade wait is stable.

**Alternatives considered**:

- Updating the test to wait before `apply_dashboard_filters`. Rejected because locators and wait policy belong on the page object.
- Running every dashboard sanity file. Rejected as the gate. Those files do not import `MarsalPage`.
- Adding a browser-free unit test for the retry loop. Optional. The reported failure is a live cascade, and the user named the live sanity command as the validation.

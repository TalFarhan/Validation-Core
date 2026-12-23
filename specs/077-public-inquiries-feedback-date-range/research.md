# Research: Public Inquiries Feedback Date Range

## 1. Why Screen 4 feedback rows are read before the YAML range is active

**Decision**: Keep `_apply_screen` as the call path. Make `apply_date_range` finish only when the live inputs show the YAML range. Make the Screen 4 rows test assert that range before `read_feedback_rows()`. Do not treat `כלל התאריכים`, `יום נוכחי`, or the current calendar day as a successful apply.

**Rationale**: `test_hasbara_screen4_feedback_rows_match_golden` already calls `_apply_screen(page, "screen_4", screen)`. That helper opens Screen 4 and, when `dashboard_info.date_range` is a non-empty string, calls `page.apply_date_range(date_range)`. The golden value is `01/10/2026 - 31/10/2026`. The rows test then skips only when `grid_is_rendered("screen_4")` is false, which is true when the survey-sent header is visible. It never calls `read_date_range()`.

`apply_date_range` returns immediately when `read_date_range()` already equals the target. Otherwise it clicks the period toggle only when the inputs are not ready, fills start and end, and calls `_wait_for_report_settled()`. It does not re-read the inputs after fill. `_fill_date_input` keeps the locator from before `fill` and `Enter`. Power BI can replace that input. `_date_field` uses `.first` and does not require the visible enabled input.

Run `result/runs/20261219_203121` is the current evidence. Screen 4 filters passed and asserted the YAML range. The next test reused the open dashboard, opened Screen 4, applied the range, and failed with `ui=[]` in 11.20 s. The failure screenshot shows start and end `19/12/2026` and a header-only feedback grid. Run `result/runs/20261217_214937` failed the same test; that screenshot still shows `כלל התאריכים`. `_wait_until_ready("screen_4")` waits only for the survey-sent header and documents that the default view may have no data cells.

Screen 4 filters can pass on a reused tab because that test asserts the inputs after apply. The rows test can still read the grid after the default period returns, because it never checks the range and `apply_date_range` can return without a matching live value.

**Alternatives considered**:

- Skipping apply because `_apply_screen` already calls it. Rejected because the call happens and the live range is still the default when rows are read.
- Asserting the range only in the test, leaving `apply_date_range` unverified. Rejected because Screen 1–3 data tests use the same helper and would keep a silent mismatch.
- Clicking the period toggle a second time when fill misses. Rejected because spec 049 recorded that a second click swaps `כלל התאריכים` and `יום נוכחי` and can hide the inputs again.
- Editing `data/hasbara/db_sanity.yaml` to the current-day range. Rejected because the golden rows are October 2026.

## 2. Shared date-range helpers

**Decision**: Keep the public inquiries period toggle and bilingual date inputs on `PublicInquiriesPage`. Reuse the report-local retry pattern already used by Hosen date textboxes: resolve the live input, force-click, fill, Enter, then check the value on a newly resolved input. Do not add a Layer 2 date picker. Do not call Authorities `_select_date_range`, Hosen `select_screen_3_date_range`, population `set_date_range`, or alerts `Slicer.select("date_range")`.

**Rationale**: `core/` has no date-range selector. `Slicer` covers dropdown, checkbox, and search. Alerts `date_range` is a slicer value on that report. Population, Hosen, and Authorities each type dates with report-specific labels and settle hooks. Constitution II and VII keep `כלל התאריכים`, `תאריך התחלה`, and `שליחת הסקר` off `core/`. Hosen already re-resolves a Power BI date textbox after Enter and fails with the shown value. That retry belongs on the public inquiries page, using this report's labels.

**Alternatives considered**:

- Extracting a generic Layer 2 date-range helper. Rejected because this slice has one caller that already owns the period toggle, and Constitution VII rejects a new generic API with a single report.
- Changing Hosen or population date helpers so public inquiries can import them. Rejected because those helpers carry other reports' labels and settle rules.
- Using `Slicer.select` for the period. Rejected because the control is an action button plus two text inputs, not a slicer definition on this page.

## 3. Grid data readiness after the date change

**Decision**: After the YAML range is verified, `read_feedback_rows` waits until the survey-sent `visual-tableEx` has a non-empty data cell. The wait reuses `_poll_grid_data`, which already evaluates the live locator. The Screen 4 feedback wait uses `self.timeout` after a date apply, because the visual reloads. If that budget ends with headers and no data cell, raise `AssertionError` naming the step `read_feedback_rows`, the host selector (`visual-tableEx` containing `שליחת הסקר`), the active range, and the header-only cause. Keep `_poll_grid_data` best-effort for Screen 2 and for the Show-as-a-table export classification. Keep `_wait_until_ready("screen_4")` on the header, so filter tests still open a default header-only view.

**Rationale**: Spec 076 made the paint wait survive a missing `Locator.wait_for_function`. That wait still returns after 4000 ms and leaves a header-only body header-only. `_read_grid` then maps that body to `[]`. The Screen 4 rows test compares that list to golden October rows and fails with `ui=[]`. The default Screen 4 view is header-only, so a data-cell wait belongs after the range is applied, not in navigation ready-state. `virtual_grid._wait_for_paint` waits for two animation frames and does not look for a data cell. `VisualTable` waits for a cell only after Show as a table. Neither helper is the Screen 4 post-filter readiness check.

**Alternatives considered**:

- Lengthening only the existing 4000 ms poll and still returning `[]`. Rejected because the rows test would still report `ui=[]` with no step, selector, or cause.
- Waiting for data cells inside `_wait_until_ready("screen_4")`. Rejected because filter tests open Screen 4 before the range is applied, and the default view can have headers only.
- Changing `collect_virtualized_rows` or `VisualTable.read_rows`. Rejected because those helpers serve other dashboards, and Constitution III keeps their contracts.
- Treating header-only as skip. Rejected because the header is visible and the golden block has rows. Skip would hide an unapplied range.

## 4. Regression scope

**Decision**: Edit `pages/public_inquiries/page.py` and the Screen 4 rows test assertion. Leave `core/`, other page objects, and the golden file unchanged. Add a browser-free unit test for the apply verification and the feedback readiness error text if those decisions can be expressed without a portal. Run `-k feedback_rows`, then the full public inquiries sanity suite. Run existing public inquiries unit tests. Require fleet smoke only if an implementation edit touches `core/` or a shared navigation surface.

**Rationale**: Constitution III requires fleet smoke after Layer 0, Layer 2, or navigation-surface changes. This design uses Layer 2 helpers without modifying them. `apply_date_range` is already called by every public inquiries screen through `_apply_screen`, so the full sanity file is the regression gate for that shared page method.

**Alternatives considered**:

- Running every dashboard sanity file. Rejected as the gate. Those files do not import `PublicInquiriesPage`. The public inquiries suite covers every caller of `apply_date_range`.
- Editing only the rows test to assert the range, with no page change. Rejected because the apply helper would still return on a default period, and the next data test would fail the same way.

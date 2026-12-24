# Feature Specification: Credit Consumption Live Sanity Readers

**Feature Branch**: `fix/credit_consumption` (spec directory `082-credit-consumption-live-sanity`; planning does not switch the checkout)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Fix the `credit_consumption_dashboard` sanity suite so all 6 tests pass against the live portal. Skips are not acceptable. Last run `result/runs/20261223_133625`: 1 failed, 4 skipped, 1 error. Do not edit `data/credit/db_sanity_purim2026.yaml`. Do not invent Hebrew titles; copy exact titles from the live report. Align KPI/slicer frame resolution with `_report_frame()`. Scroll the virtualized export grid. Normalize `\\xa0`. Empty KPI dicts or empty chart tables when the dashboard is open and golden data exists must fail, not skip."

## Clarifications

### Session 2026-12-23

- Q: Which feature directory and git checkout? → A: New directory
  `specs/082-credit-consumption-live-sanity`. `.specify/feature.json` is
  repointed here. Checkout stays `fix/credit_consumption`. Spec 081 is the
  Marsal row-pair slice and already has a plan. Specs 044 and 046 are the
  original credit build and comparison slices. None of those directories
  is rewritten.
- Q: Which run is the evidence? → A: `result/runs/20261223_133625`.
  `test_export_page_opens` errored in setup with `[LOAD_TIMEOUT] catalog`.
  The screenshot is blank. The next test opened the dashboard.
  `test_kpi_metrics_match_golden` skipped with
  `Missing Page Object reader for kpi_metrics`.
  Trends, authority, and alerts skipped with `returned no rows`.
  `test_export_table_match_golden` failed on missing
  `('03/03/2026', 'מגאר', 'רשתות מזון סופרמרקטים ומרכולים')`.
  Visible export keys used `\\xa0` between Hebrew words. The visible
  amount window ran from `-15,328.06` to `1,661.00`. Golden amount
  `1,944.97` sits below that window.
- Q: What may change in the golden YAML? → A: Nothing. Keys, values, and
  the `מגאר` row stay. `מגאר` is not filtered out.
- Q: Which files may change? → A:
  `pages/credit_consumption/credit_consumption_page.py`.
  `pages/credit_consumption/page.py` only if the re-export must change.
  `tests/sanity/credit_consumption_dashboard/` only to fix comparison or
  erroneous skip logic. `core/`, `verify_freshness`, the golden YAML,
  Marsal, authorities, hosen, fleet, alerts, and status picture stay.
- Q: When is skip allowed? → A: Only when a visual is genuinely absent
  from the open page. An empty KPI map, or an empty trend/chart/export
  table, while the dashboard is open and the golden block has data, is a
  failure.
- Q: How are live titles chosen? → A: Copy the exact string painted on
  the live report. Do not invent a Hebrew title in this spec. Trends
  already have a live-copied title on the page: `_TRENDS_TITLE` =
  `סכום הוצאות לפי יום בשבוע`. `TRENDS_CHART` still holds the stale
  `מגמת הוצאות`. Authority, alerts, and KPI card titles are verified
  against the live Screen 1 during implementation and then stored on the
  page.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Screen 1 readers use the same report frame as navigate (Priority: P1)

A validation author opens Credit Consumption. `navigate()` waits on
`READY_VISUAL` through `_report_frame()`. KPI cards and slicers must read
that same frame. After `פורים 2026` is applied, `read_kpi_metrics()`
returns the nested golden keys. A missing card omits that key. It does
not collapse the whole map to `{}`.

**Why this priority**: The last run skipped KPIs because the reader
returned an empty map after filters had already been applied.

**Independent Test**: `test_kpi_metrics_match_golden` applies Screen 1
filters, calls `read_kpi_metrics()`, and matches every golden key.

**Acceptance Scenarios**:

1. **Given** Screen 1 is ready, **When** KPI cards and slicers are bound,
   **Then** they use `_report_frame()`, the same host `navigate()` and
   `READY_VISUAL` use, not a constructor `frame_locator("main iframe")`.
2. **Given** `פורים 2026` is applied, **When** `read_kpi_metrics()` runs,
   **Then** every golden `kpi_metrics` leaf is present and equal.
3. **Given** one card title is missing, **When** the reader runs, **Then**
   that key is omitted and the other cards still return values.
4. **Given** the dashboard is open and golden KPIs exist, **When** the
   reader returns `{}`, **Then** the test fails.

---

### User Story 2 - Chart readers use the live visual titles (Priority: P1)

A validation author reads daily trends, expenses by authority, and daily
alerts through Show as a table. Each reader looks up the title painted
on the live visual. Trends use `סכום הוצאות לפי יום בשבוע`. Authority
and alerts titles are copied from the live report if the current
constants differ.

**Why this priority**: The last run skipped all three chart tests with
`returned no rows` while Screen 1 was already open.

**Independent Test**: Each of `test_daily_trends_match_golden`,
`test_expenses_by_authority_match_golden`, and
`test_daily_alerts_match_golden` returns golden rows and matches them.

**Acceptance Scenarios**:

1. **Given** the trends visual title is `סכום הוצאות לפי יום בשבוע`,
   **When** `read_daily_trends()` opens Show as a table, **Then** it
   searches that live title, not `מגמת הוצאות`.
2. **Given** the authority visual is painted, **When**
   `read_expenses_by_authority()` runs, **Then** it uses the live title
   copied from the report.
3. **Given** the alerts visual is painted, **When** `read_daily_alerts()`
   runs, **Then** it uses the live title copied from the report.
4. **Given** a visual title is present and golden rows exist, **When**
   the reader returns no rows, **Then** the test fails.
5. **Given** a visual title is absent from the page, **When** the test
   reaches that visual, **Then** it may skip.

---

### User Story 3 - Export table scroll finds every golden row (Priority: P1)

A validation author opens Screen 2, applies `פורים 2026`, and reads the
export grid. The Power BI grid is virtualized. The reader scrolls until
every golden `export_table_data` row is found or the end of the table is
reached. String keys treat `\\xa0` as a regular space. `quantity` stays
an int. `amount` stays a comma-formatted string such as `"1,944.97"`.
The comparison key stays `(transaction_date, authority_name, sub_category)`.

**Why this priority**: The last run failed on `מגאר` because only the
visible viewport was read, and later golden rows for `אופקים`, `טירה`,
`גן יבנה`, and `מעלה יוסף` were also outside that viewport.

**Independent Test**: `test_export_table_match_golden` finds all five
golden export rows, including `מגאר` with amount `"1,944.97"`.

**Acceptance Scenarios**:

1. **Given** Screen 2 filters are applied, **When** `read_export_table()`
   runs, **Then** it scrolls the virtualized grid until all golden rows
   are collected or the table ends.
2. **Given** a live cell contains `\\xa0`, **When** the row is mapped,
   **Then** the stored string uses a regular space and the golden YAML
   is unchanged.
3. **Given** the golden export block, **When** the comparison runs,
   **Then** rows for `מגאר`, `אופקים`, `טירה`, `גן יבנה`, and
   `מעלה יוסף` are present and equal. Extra UI rows are ignored.
4. **Given** the export grid is rendered and golden rows exist, **When**
   the reader returns no rows, **Then** the test fails.

---

### User Story 4 - Catalog timeout is retried once, then treated as a load defect (Priority: P2)

A validation author runs the six-test suite. The first test may hit a
blank catalog page. One retry is allowed. A second catalog timeout is a
navigation or wait defect to fix on the credit page. `core/` stays
unchanged unless that retry still cannot open the catalog.

**Why this priority**: The last run's first test timed out on a blank
catalog, and the next test entered the dashboard.

**Independent Test**: `test_export_page_opens` opens Screen 2. A single
catalog timeout is retried once.

**Acceptance Scenarios**:

1. **Given** the first catalog open times out with a blank page, **When**
   the suite is retried once, **Then** a successful second open continues
   the six tests.
2. **Given** the catalog timeout repeats, **When** implementation
   continues, **Then** credit-page navigation or waits are fixed without
   editing `core/` unless the credit page cannot recover.

---

### User Story 5 - Credit smoke stays green (Priority: P2)

A validation author runs `pytest tests/ui/credit_consumption_dashboard/`.
`verify_freshness` still passes. This slice does not edit that check.

**Why this priority**: Smoke is the freshness gate for this report.

**Independent Test**: The credit UI folder stays green.

**Acceptance Scenarios**:

1. **Given** the smoke module, **When** this slice lands, **Then**
   `test_dashboard_updated_within_24_hours` still calls
   `verify_freshness()` and the module is not rewritten.

---

### Edge Cases

- `הכל` stays the landing default and is not re-selected.
- The period string is read from the YAML. Tests do not hardcode it.
- A missing KPI card must not zero the whole dictionary.
- `transactions_count_bar` keeps list-shaped `values`.
- Extra UI keys and extra export rows do not fail the test.
- `\xa0` in a live subcategory must still match the golden regular space.
- Golden amount `"1,944.97"` keeps the comma.
- A catalog timeout that happens once is retried. A repeated timeout is
  a load defect.
- Hebrew titles that are not already proven on the live report are
  copied during implementation, not invented here.
- Comments inside edited functions stay English.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: KPI and slicer lookups MUST use `_report_frame()`, the same
  frame `navigate()` and `READY_VISUAL` use.
- **FR-002**: `_KPI_SPECS` titles MUST be the exact live card titles.
  `read_kpi_metrics()` MUST omit a missing card and MUST NOT return `{}`
  when other cards are readable.
- **FR-003**: `read_daily_trends()` and Show as a table MUST search the
  live trends title `סכום הוצאות לפי יום בשבוע`.
- **FR-004**: `AUTHORITY_CHART` and `ALERTS_CHART` MUST be the exact live
  titles, copied from the report when the current constants differ.
- **FR-005**: `pytest.skip` MUST run only when the visual is genuinely
  absent. Empty KPI maps or empty tables while the dashboard is open and
  golden data exists MUST fail.
- **FR-006**: `read_export_table()` MUST scroll the virtualized grid until
  every golden export row is found or the table ends.
- **FR-007**: Cell and key comparison MUST treat `\xa0` and repeated
  whitespace as a regular space. Golden values MUST NOT be rewritten.
- **FR-008**: Export `quantity` MUST stay an `int`. Export `amount` MUST
  stay a comma-formatted string. The comparison key MUST stay
  `(transaction_date, authority_name, sub_category)`.
- **FR-009**: The live suite MUST pass all 6 tests with 0 skipped, 0
  failed, and 0 errors. Golden rows for `מגאר`, `אופקים`, `טירה`,
  `גן יבנה`, and `מעלה יוסף` MUST match.
- **FR-010**: `data/credit/db_sanity_purim2026.yaml` MUST NOT be edited.
- **FR-011**: `core/` MUST NOT be edited unless a repeated catalog timeout
  cannot be fixed on the credit page. If `core/` is touched, other
  dashboards keep their current behavior.
- **FR-012**: `verify_freshness` MUST NOT be modified. Credit smoke MUST
  stay green.
- **FR-013**: Hebrew titles MUST be copied from the live report. They
  MUST NOT be invented.
- **FR-014**: Comments inside new or edited functions MUST be English.

### Key Entities

- **Golden record**: `data/credit/db_sanity_purim2026.yaml` →
  `credit_consumption_dashboard`. Unchanged.
- **Report frame**: `_report_frame()` host used by navigate and readers.
- **KPI map**: nested `kpi_metrics`. A missing card omits one key.
- **Live visual title**: exact painted chart or card caption.
- **Export row**: Screen 2 matrix record keyed by
  `(transaction_date, authority_name, sub_category)`.
- **Virtualized grid**: Power BI table that paints only the current
  viewport until scrolled.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: Layer 0 (`core/portal`) MUST remain report-agnostic. It MUST NOT
  contain vehicles, district, fleet KPI/chart titles, or other report-specific labels.
  Generic last-refresh chrome (`הדשבורד עודכן לאחרונה ב:`) MAY live in Layer 0
  and MUST be located by regex or text inside the report iframe, never by
  dashboard-specific CSS or visual ids.
- **AC-002**: Domain page objects MUST inherit or compose `ReportShell` rather
  than re-implement login, catalog search, iframe wait, visual-load timeout,
  or last-refresh verification.
- **AC-003**: Report-ready state MUST be supplied by the domain page (locator,
  predicate, or override), never hardcoded in `ReportShell`.
- **AC-004**: Public test-facing page-object APIs MUST keep their contracts
  unless tests are updated in the same change.
- **AC-005**: Layer 2 (`core/components/`) MUST remain report-agnostic when
  present. Domain pages compose `Slicer` and supply definitions plus settle;
  `core/` MUST NOT load `data/<report>/` or hardcode fleet filter names.
- **AC-006**: Report pages MUST live in `pages/<report>/`. Report SQL MUST
  live in `db/clients/<report>.py`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/credit_consumption_dashboard/test_data_validation.py -m sanity -v`
  reports 6 passed, 0 skipped, 0 failed, 0 errors.
- **SC-002**: The green run matches every golden key and row, including
  export authorities `מגאר`, `אופקים`, `טירה`, `גן יבנה`, and `מעלה יוסף`.
- **SC-003**: `pytest tests/ui/credit_consumption_dashboard/` stays green.
- **SC-004**: The golden YAML is unchanged. `core/` is unchanged unless a
  repeated catalog timeout cannot be fixed on the credit page.
- **SC-005**: Fleet smoke is not a required gate unless `core/` is edited.

## Assumptions

- Specs 044 and 046 already shipped the page, fixture, and six tests.
  This slice repairs readers, titles, skip guards, and export scroll.
- `_TRENDS_TITLE` is already the live trends caption used by the chart
  type bookmarks. Show as a table still searches the stale `TRENDS_CHART`.
- Authority and alerts live titles are confirmed on Screen 1 during
  implementation. This spec does not invent replacements.
- KPI titles currently stored in `_KPI_SPECS` are verified against the
  live cards during implementation.
- Layer 2 `collect_virtualized_rows` may be composed by the credit page.
  That composition does not edit `core/`.
- The last catalog timeout was transient because the next test opened
  the dashboard. Implementation retries once before changing waits.
- Spec 044 live tasks marked `BLOCKED` are historical. This slice runs
  the live suite.

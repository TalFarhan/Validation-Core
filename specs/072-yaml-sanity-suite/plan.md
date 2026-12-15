# Implementation Plan: YAML Sanity Suite

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `072-yaml-sanity-suite`) | **Date**: 2026-12-14 | **Amended**: 2026-12-15 (Smart Filter sequence replaces the arrow probe) | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/072-yaml-sanity-suite/spec.md`, plus the planning input that asks for a generic sanity suite against a YAML reference. The concrete file is `data/rescue/db_sanity.yaml`.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`. Implementation of the suite follows `tasks.md`.

`.specify/feature.json` points at `specs/072-yaml-sanity-suite`.
`specs/065-portal-shell-sanity` is the portal-shell crawl. It is not edited. That crawl does not compare dashboard measures. This slice does.

## Summary

Add a report-agnostic YAML sanity engine and use it for Rescue
Capabilities.

The engine loads a `dashboard` mapping, checks its shape, classifies
placeholders, normalizes text and numbers, and compares a UI reading
to the golden tree. `null` skips a leaf. `"X"` checks presence. `0`
and `""` are real expectations. A secondary view (drilldown path,
total row) is a projection of the source row plus explicit overrides,
so the walker exists once.

`RescueCapabilitiesPage` gains filter application and a structured
read. It keeps the current title ready-locator. The test passes each
YAML block in. Assertions do not embed districts, years, or measures.
Failures name the YAML path, expected, actual, and the screen, tab,
and applied filters.

Schema checks run without a browser. Browser checks are parametrized
so one screen, tab, component, or tag can run alone. Authorities,
Marsal, Hasbara, credit, fleet, and hosen suites stay as they are.
`core/` is not edited.

## Smart Filter sequence (2026-12-15)

This replaces the same-day arrow probe. That probe is withdrawn.
Browser runs still fail inside `apply_screen_filters` on
`pages/rescue_capabilities/page.py`, before the comparer runs. Every
parametrized case applies the same non-null filters (`district`, then
`sub_district`). `authority` and `unit` stay `null` and are skipped.
Filter text comes from the YAML `label` and `value` arguments.
`מחוז דרום`, `נפת הבשור`, and the tab captions are not written into
the page.

The control is the sandbox `ul.TokensContainer` that
`pages/hosen_status/page.py` opens in `_select_smart_filter` and
`pages/authorities_status/page.py` opens in `_select_sandbox`. Copy
that sequence onto the rescue page. Do not add an icon, svg, chevron,
or coordinate probe. A parent click is what opened `בחר/י נפה`. A box
taller than one field is the filter column. Do not click either.

`tabs-saar` and `tabs-mihaletz_02` type into the token input while the
list stays closed, so the canvas stays on the unfiltered `17,243`.
`summary_cards`, `graph_1_2026`, and `graph_2_2027` fail earlier
because the placeholder input is not found on a single-field shell.
`read_screen` is not the defect.

### Fix

Edit only `pages/rescue_capabilities/page.py`. Leave
`data/rescue/db_sanity.yaml` and `core/` unchanged. Do not call
`Slicer.select` or `_slicer_for` from `apply_screen_filters`. Do not
edit the Hosen or Authorities pages. This amendment is T027 and T028
only. Do not start freshness (T029), the full-screen gate (T018), or
a separate `-k mihaletz_02` run.

For each non-null `screen["filters"]` entry, in YAML order, using
that entry's `label` and `value`:

1. **Find the shell in a sandbox frame.** Find `input[placeholder]`
   with the existing `_quote_variants` of `label`. The shell is that
   input's ancestor `ul.TokensContainer`
   (`ancestor::ul[contains(@class, 'TokensContainer')]`). If the input
   is absent, use the `ul.TokensContainer` whose visible text contains
   `label`.
2. **Accept only a single-field shell.** The bounding box must be one
   field: `width <= 450` and `height <= 80`, the same guard as
   `_select_smart_filter`. A missing box fails the guard. A taller box
   is the filter column. Do not click it, and do not click its parent.
   Prefer the placeholder input's ancestor when that ancestor passes
   the guard. Otherwise use the first single-field shell whose text
   contains `label`. If no single-field shell matches, fail with
   `stage=input`. Do not click anything.
3. **Skip a chip that is already set.** If the shell text already
   contains `value` (`_contains_value`), continue to the next filter.
4. **Open, then search.** Click that shell. Then locate the input
   inside it (`shell.locator("input").first`) and force-click it. The
   `ul` intercepts an ordinary click. If no input exists inside that
   shell after the shell click, press Escape and fail with
   `stage=input`. `fill` that input with `value` and press Enter.
   `fill` is the search, and it runs after the shell click. Use
   `force=True` on the fill, as `_select_smart_filter` does.
5. **Click a visible row only when Enter did not apply the chip.** If
   the shell text still does not contain `value`, look for a visible
   `li` whose text equals `value`, as `_select_sandbox` does
   (`li` + exact text, visible). If no matching visible `li` exists,
   press Escape and fail with `stage=option`, and include the clicked
   shell box as `x,y,width,height`. Otherwise click that `li`. A popup
   that opened while this shell has no active input is not a valid
   list. Do not click it.
6. **Commit the chip.** Press Escape, call `wait_for_dashboard_idle`,
   and require the shell text to contain `value` before the next
   filter. If the text still lacks `value` after the matching `li`
   was clicked, or the chip that Enter applied is gone after Escape
   and idle, fail with `stage=chip`.

Never click outside the accepted shell's `<=450` by `<=80` box. No
arrow button, no svg, no chevron class, no edge coordinate, and no
filter-pane click on this path. Helpers that only served the arrow
probe are not called from `_select_filter`.

### Failure text

Keep `_filter_error`. A miss is:

`dashboard.filters.<id>: expected=<value> actual=missing stage=<input|option|chip> label=<label>`

`expected` and `label` stay `repr`, as the helper writes them today.
`stage=option` also appends the clicked shell box as
`x,y,width,height`.

| Stage | Meaning |
|---|---|
| `input` | No single-field shell for `label`, or the shell was clicked and it has no inner input. |
| `option` | Enter did not apply the chip, and no matching visible `li` was found. |
| `chip` | The matching `li` was clicked, or Enter had applied the chip, and the shell text still lacks `value` after Escape and idle. |

### Verification

Offline schema and walker tests stay the regression for the engine.
They do not open a browser. This amendment does not re-run them.

After the page edit, run this command once:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k "summary_cards or tabs-saar or tabs-mihaletz_02 or graph_1_2026 or graph_2_2027" -v
```

Pass means all five nodes get past filter application: the district
chip is `מחוז דרום`, then the sub-district chip is `נפת הבשור`, and
the canvas is no longer the unfiltered `17,243`. If a node still
fails, stop. Report the stage line and the clicked box. Do not invent
a new selector in that run. Do not start a second browser run, freshness,
the full-screen file, or `-k mihaletz_02` alone.

`authority` and `unit` stay unselected because their YAML values are
`null`.

### Closed

The arrow-node question is closed. There is no arrow selector. `17,243`
is the unfiltered canvas left behind when the chip is never committed.
`נפת הבשור` is selected only after the district chip is on the shell
and `wait_for_dashboard_idle` has returned.

## Expected YAML structure

The file stays `data/rescue/db_sanity.yaml`. The root key stays
`dashboard`. One screen is present today:
`screen_1_national_status`.

| Section | Compared | Placeholder behavior |
|---|---|---|
| `title` | Used to prove the screen opened. Not a measure. | Required non-empty string. |
| `view_code` | Context only. Included in failure context. | Optional string. |
| `filters.<id>.value` | Selected slicer value when not `null`. | `null` leaves the slicer untouched. |
| `filters.<id>.label` | The visible slicer caption the page clicks. | Required when `value` is not `null`. |
| `summary_cards` | Each non-null leaf after filters are applied. | `null` skips that card. `0` is a real zero. |
| `tabs.<id>.label` | The visible tab caption. | Required. |
| `tabs.<id>.has_table` | Instruction. `false` means the reader returns no rows. | Boolean. |
| `tabs.<id>` measures, `note`, `breakdown_text` | Leaf compare. | `null` skips. `"X"` is presence-only. |
| `tabs.<id>.chart` | Non-null leaves (`total_label`, `percentage`, slices). | A chart whose leaves are all `null` is skipped. |
| `tabs.<id>.table.rows` | Source rows. | Allowed only when `has_table` is true. |
| `tabs.<id>.table.views` | Projection of the source row. | Overrides replace the projected leaf. |
| `event_breakdown` | Year, legend strings, percentage, representation rows. | Screen-level, after filters. |

Target shape for the rescue screen (concrete values already in the
file stay; bare `score:` stays `null`):

```yaml
dashboard:
  screen_1_national_status:
    title: 'כשירויות חילוץ במרחב האזרחי - תמ"צ כללי'
    view_code: "02"
    filters:
      district:
        label: "<caption copied from the live slicer>"
        value: "מחוז דרום"
      sub_district:
        label: "<caption copied from the live slicer>"
        value: "נפת הבשור"
      authority:
        label: "<caption copied from the live slicer>"
        value: null
      unit:
        label: "<caption copied from the live slicer>"
        value: null
    summary_cards:
      total_units: 27
      saar_units: 0
      units_02: 27
    tabs:
      saar:
        label: "<caption copied from the live tab>"
        has_table: false
        # existing measures, notes, and null chart slices stay
      mihaletz_02:
        label: "<caption copied from the live tab>"
        has_table: true
        table:
          rows:
            - district: "מחוז דרום"
              sub_district: "נפת הבשור"
              authority: "אשכול"
              unit: "מועצה אזורית אשכול"
              establishment_year: 2024
              unit_size: 27
              current_year_event: "טרם בוצע מופע"
              execution_status: "X"
              next_year_event: "ביקורת חטיבה"
              score: null
          views:
            drilldown:
              kind: composed_path
              path_field: next_year_event_path
              parts: [next_year_event, unit, authority, sub_district, district]
              join: ", "
              overrides:
                unit_size: "X"
            total:
              kind: summary
              label: "סך הכל"
              aggregate: copy_when_single
              overrides:
                unit_size: "X"
    event_breakdown:
      graph_1_2026:
        year: 2026
        legend: ["הכשרה", "ביקורת חטיבה", "אימון חטיבה/גדוד"]
        percentage: 100.0
        representation_table:
          - event: "אימון רענון חטיבה/גדוד"
            percentage: 1
      graph_2_2027:
        year: 2027
        legend: ["ביקורת חטיבה", "אימון חטיבה/גדוד", "לא ידוע"]
        percentage: 100.0
        representation_table:
          - event: "ביקורת חטיבה"
            percentage: 1
```

`unit_size` is 27 on the source row and `"X"` on both views. The
override is intentional. Shared strings (`execution_status`,
`current_year_event`, `establishment_year`, `score`) stay on the
source row only. The drilldown path
`ביקורת חטיבה, מועצה אזורית אשכול, אשכול, נפת הבשור, מחוז דרום` is the
join of those parts and is not stored a second time.

Filter and tab `label` strings are copied from the open report during
implementation. The engine ships without those captions.

## Test architecture

```text
tests/helpers/sanity_yaml/
  loader.py       # UTF-8 load of the dashboard mapping
  schema.py       # shape and placeholder classification
  normalize.py    # text, numbers, percents
  compare.py      # tree walk, views, failure text
  plugin.py       # --sanity-tag, default off
  test_engine.py  # offline cases for the walker
pages/rescue_capabilities/page.py
  # EDIT: Smart Filter sequence for non-null filters (no Slicer.select);
  #       KPI / Chart / VisualTable reads; wait_for_dashboard_idle
tests/sanity/rescue_capabilities_dashboard/
  conftest.py     # bind_dashboard(RescueCapabilitiesPage); register the plugin
  test_yaml_schema.py
  test_screen_sanity.py
data/rescue/db_sanity.yaml
  # EDIT: labels, view projections, keep current concrete values
```

Responsibilities:

- **Loader.** Returns `dashboard`. Rejects a missing file, a non-mapping
  root, and a missing `dashboard` key before schema rules run.
- **Schema.** Walks structure only. It does not know rescue captions.
  It records each `null` as unverified and each `"X"` as presence-only.
  It fails on any other placeholder token (`TODO`, `?`, `TBD`).
- **Page.** The injection layer. It receives a screen block, sets
  each slicer whose `value` is not `null` with the Smart Filter
  sequence on this page (shell click, force-click the inner input,
  `fill`, Enter, then a visible `li` when the chip is still absent),
  reads cards, tabs, charts, and tables into the same shape, and
  returns that dict. It does not call `Slicer.select` for these token
  fields. It does not import the YAML loader.
- **Comparer.** Walks expected versus actual. View blocks are expanded
  to a concrete expected tree first, then walked by the same leaf
  rules. Tests do not contain a second walker for the drilldown.
- **Specs.** `test_yaml_schema.py` calls loader plus schema and does
  not request the dashboard fixture. `test_screen_sanity.py` is
  parametrized with ids
  `screen_1_national_status`, `summary_cards`, `tabs-saar`,
  `tabs-mihaletz_02`, and each `event_breakdown` key, so `-k` selects
  them. `--sanity-tag` is registered from the rescue conftest through
  `tests.helpers.sanity_yaml.plugin` and defaults to running every
  block.

The test calls these page methods:

1. `navigate()` (existing `ReportShell` path).
2. `apply_screen_filters(screen)`.
3. `wait_for_dashboard_idle()`.
4. `read_screen(screen)` for the selected section.
5. `assert_matches(actual, expected, context)`.

## Comparison and normalization

- **Context on every failure.** `path`, `expected`, `actual`, and
  `context` with `screen`, `tab` (or empty), and the applied filter
  map (entries whose value is not `null`). A missing UI section uses
  `actual: missing` and
  `reason: העוגן לא נמצא ולכן הבלוק לא נבדק`.
- **Text.** Strip, drop bidi marks (`U+200E`, `U+200F`, `U+202A`–
  `U+202C`), fold gershayim (`U+05F4`, `״`) to `"`, fold geresh
  (`U+05F3`, `׳`) to `'`, and collapse internal whitespace. Comparison
  uses the logical string. It does not reverse RTL.
- **Integers.** Exact, after dropping grouping commas, spaces, NBSP,
  and a trailing percent sign. The string `27` matches `27`.
- **Floats.** Absolute tolerance `0.01` when either side has a
  fractional part. `100` and `100.0` match.
- **Percents.** `"100%"` and `100.0` both become the number 100, then
  use the numeric rule. A representation-table `1` stays 1. It is not
  rewritten to 100.
- **Booleans.** Identity compare. `has_table: false` is enforced as
  "no rows", not as a caption.
- **`"X"`.** Passes when the trimmed UI text is non-empty and is not
  `nan` or `error`. The character X is not required.
- **`null` / missing expected leaf.** Skip. A missing actual key for a
  leaf that is being compared fails with `actual: missing`.
- **`""`.** Expected empty. It does not skip.
- **`0`.** Expected zero.
- **String lists** (`legend`). Every golden string is present after
  text normalization. Extra UI entries are ignored. Order is not
  required.
- **Number lists** (a key named `data`). Ordered, same length, numeric
  rule. The rescue file has none today. The rule is there so a later
  screen does not grow a second walker.
- **Row lists.** Identity is the non-null string fields that are not
  measures. Measures are `value`, `total`, `percentage`, `count`,
  `score`, `unit_size`, `ready`, `not_ready`, `total_label`, and
  `establishment_year`. Extra UI rows are ignored. A missing golden
  row fails. An optional `id` on a row is identity when present.
- **Summary view.** `copy_when_single` projects the one source row,
  then applies overrides. The view `label` is the expected total
  caption (`סך הכל` for this screen). The engine has no built-in list
  of total words. `aggregate: sum` is reserved for a later multi-row
  screen and is rejected by schema until a screen uses it.
- **Composed path.** Expected text is the source fields in `parts`,
  joined by `join`, then overrides apply to the other leaves. One
  field walker checks the path and the overrides.
- **Structural keys** skipped as leaves: `title`, `view_code`,
  `label`, `id`, `kind`, `parts`, `join`, `tags`, `chart_type`,
  `type`, `direction`, `theme`, `has_table`.

## Open questions

These defaults are what implementation will use if this plan is
approved. They are the items worth confirming because a different
answer changes the golden file, not the engine shape.

1. **Slicer and tab captions** are not in the YAML today. Implementation
   copies them from the live report into `label`. Confirm that
   discovery-on-first-run is acceptable, or paste the captions before
   coding starts.
2. **`representation_table[].percentage: 1`** is compared as the number
   1. The graph `percentage: 100.0` is a different leaf. Confirm `1`
   is not "1%" and not "100%".
3. **Legend** `אימון חטיבה/גדוד` and representation event
   `אימון רענון חטיבה/גדוד` stay different strings. Confirm both are
   what the screen shows.
4. **Drilldown and total `unit_size: "X"`** stay a presence check.
   They are not required to equal the source row's `27`.

No other leaf needs a new rule. `score: null` stays unverified.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API. Settings from `config/settings.py` and `.env` via the existing loader.

**Primary Dependencies**: `pytest`, `PyYAML`, Playwright, `core.components.Slicer`, `core.components.KPI`, `core.components.Chart`, `core.components.visual_table.VisualTable`, the shared `bind_dashboard` helper, `validation_step`. No new package. No SQL client. `allure-pytest` is not added.

**Storage**: `data/rescue/db_sanity.yaml`. The page does not load it. No new credential file.

**Testing**:

- Offline gate: `.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -v`
- The schema module carries the `sanity` marker. The engine module stays unmarked so `-m sanity` on the whole repo does not depend on it. The command above runs both.
- Browser gate, after the labels exist: `.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -v`
- Subset: add `-k mihaletz_02` or `--sanity-tag <tag>`.
- Rescue freshness smoke stays green: `.\venv\Scripts\python.exe -m pytest tests/ui/rescue_capabilities_dashboard/ -m sanity -v`
- This planning command does not launch the live report.
- Marker `sanity` on the rescue sanity modules. `--strict-markers` stays. No new marker. `--sanity-tag` is an option, not a marker.
- Fleet smoke is not a gate. `core/portal`, `core/components`, and `pages/fleet_dashboard/` stay as they are.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing root browser fixtures.

**Project Type**: Internal validation framework. Generic engine under `tests/helpers/sanity_yaml/` (new). Rescue page `pages/rescue_capabilities/page.py` (edit). Golden file `data/rescue/db_sanity.yaml` (edit). Sanity package `tests/sanity/rescue_capabilities_dashboard/` (new).

**Performance Goals**: N/A. One login per browser test module, one filter pass per screen, then one read per selected block. Waits use the page timeout and the existing visual-load timeout. No new fixed delays and no `networkidle`.

**Constraints**:

- Leave `core/portal/` and `core/components/` unchanged. Compose `KPI`, `Chart`, and `VisualTable` from the rescue page. Do not call `Slicer.select` for the sandbox token filters. The Smart Filter sequence stays on `pages/rescue_capabilities/page.py`.
- Leave `navigate`, `_report_ready_locator`, and `DASHBOARD_SEARCH_TERM` as they are.
- Leave root `conftest.py` free of `RescueCapabilitiesPage`.
- Leave `tests/sanity/authorities_status_dashboard/`, `tests/sanity/marsal_dashboard/`, and the other sanity packages unchanged.
- Leave `specs/065-portal-shell-sanity/` unchanged.
- Keep expected districts, years, and measures in the YAML. The comparer receives them as data.
- Copy slicer and tab captions from the live report into YAML `label` fields. Do not put those captions in `tests/helpers/sanity_yaml/`.
- Keep `score: null`. Do not invent a score.
- Keep the filename `db_sanity.yaml`.
- Register `--sanity-tag` from the rescue conftest via the helper plugin. A run that omits the option executes every block.
- Inline code comments stay English.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `tests/helpers/sanity_yaml/loader.py` | NEW | Load the `dashboard` mapping. |
| `tests/helpers/sanity_yaml/schema.py` | NEW | Structure and placeholder rules. |
| `tests/helpers/sanity_yaml/normalize.py` | NEW | Text, number, and percent normalization. |
| `tests/helpers/sanity_yaml/compare.py` | NEW | Tree and view comparison, failure text. |
| `tests/helpers/sanity_yaml/plugin.py` | NEW | Optional `--sanity-tag`. |
| `tests/helpers/sanity_yaml/test_engine.py` | NEW | Offline walker cases. |
| `tests/helpers/sanity_yaml/__init__.py` | NEW | Package. |
| `pages/rescue_capabilities/page.py` | EDIT | Apply filters and read a screen. Ready locator unchanged. 2026-12-15 amendment: copy the Hosen/Authorities Smart Filter sequence. Single-field `ul.TokensContainer` only (`width <= 450`, `height <= 80`). No arrow, svg, chevron, parent, or coordinate click. |
| `tests/sanity/rescue_capabilities_dashboard/conftest.py` | NEW | `bind_dashboard` plus the plugin. |
| `tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py` | NEW | Schema test, no browser fixture. |
| `tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py` | NEW | Parametrized UI compare. |
| `data/rescue/db_sanity.yaml` | EDIT | Labels and view projections. Concrete values kept. |
| `core/` | NONE | |
| `tests/ui/rescue_capabilities_dashboard/` | NONE | Freshness smoke stays. |
| Other `tests/sanity/**` | NONE | |
| `docs/COVERAGE_CATALOG.md` | NONE | No measure or query change. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS with a recorded exception. `RescueCapabilitiesPage` already subclasses `ReportShell`. Login, catalog search, and iframe wait stay the Layer 0 methods. The sandbox token filters copy the Hosen and Authorities sequence onto this page. `Slicer.select` is not called. Complexity Tracking records that copy. Card, chart, and table reads stay on the domain page.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. Rescue titles, captions, and expected numbers stay in `data/rescue/db_sanity.yaml` and on the rescue page. `tests/helpers/sanity_yaml/` has no rescue string. `core/` is not edited and does not load the file. Root `conftest.py` does not import the rescue page.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `navigate` and the ready locator stay. Fleet smoke is required when Layer 0 or the fleet navigation surface changes. This plan changes neither. The rescue freshness module is not edited. Its smoke run is a regression check because the page class gains methods. Other sanity packages are not edited.
- **Page object discipline (IV)**: PASS. Tests call `RescueCapabilitiesPage`. Locators stay on that page. The comparer sees dicts, not Playwright locators.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/rescue/db_sanity.yaml`, the same contract the authorities and Marsal sanity suites already use. No business SQL is added. Layer 0 stays free of SQL.
- **Observability (VI)**: PASS. `validation_step` records each phase. Failures name path, expected, actual, and context. The shared session still takes screenshots and traces on failure. ReportPortal stays opt-in.
- **Extract shared behavior only (VII)**: PASS. The walker is the generic engine `tests/helpers/` is for, next to the parity engine. Report tables and filter captions stay on the rescue page and in `data/rescue/`. The existing per-suite `yaml_screen.py` copies stay until a later slice moves them. They are not imported by the new engine.

**Post-design re-check**: PASS. The design adds the helper package and the rescue sanity package, and edits the rescue page plus `data/rescue/db_sanity.yaml`. It does not edit `core/`, root `conftest.py`, the rescue freshness tests, other sanity suites, or spec 065. Placeholder policy is `null` skips, `"X"` is presence, `0` and `""` compare. Views project one source row. Failure text carries path, expected, actual, and context.

**2026-12-15 re-check (Smart Filter sequence)**: PASS, with the copy of the token click recorded in Complexity Tracking. The arrow probe is withdrawn. Selection stays on `RescueCapabilitiesPage` and follows `_select_smart_filter` (shell click, force-click the inner input, `fill`, Enter, `width <= 450` and `height <= 80`) plus the visible `li` click from `_select_sandbox`. A taller box and its parent are not clicked. `core/` and `data/rescue/db_sanity.yaml` stay unchanged. `Slicer.select` is not called. Failure text keeps `actual=missing`, `stage`, and `label`. `stage=option` adds the clicked shell box. `navigate` and the ready locator stay. This amendment's run is T027 then T028 once. Freshness, the full-screen gate, and a separate `-k mihaletz_02` run stay later tasks. Fleet and other sanity packages stay. No new YAML field.

## Project Structure

### Documentation (this feature)

```text
specs/072-yaml-sanity-suite/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── sanity-yaml.md
│   ├── sanity-compare.md
│   └── rescue-screen.md
└── tasks.md              # /speckit-tasks
```

### Source Code (repository root)

```text
tests/helpers/sanity_yaml/          # NEW generic engine
pages/rescue_capabilities/page.py   # EDIT read and filter methods
data/rescue/db_sanity.yaml          # EDIT labels and views
tests/sanity/rescue_capabilities_dashboard/   # NEW
tests/ui/rescue_capabilities_dashboard/       # NONE
core/                                     # NONE
```

**Structure Decision**: Generic comparison lives in
`tests/helpers/sanity_yaml/` because constitution VII already places
generic engines there (`db_parity_engine.py`, `dashboard_fixture.py`).
The rescue page owns slicer definitions and visual reads, composing
Layer 2. The golden file stays Layer 3. The schema test and the
browser test share the loader and the comparer and do not share a
browser fixture.

## Complexity Tracking

Principle I says a domain page composes `Slicer` and does not copy click-and-retry logic into another report. This amendment copies the existing token sequence instead. The exception is limited to `pages/rescue_capabilities/page.py`.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| I. Copy the Hosen `_select_smart_filter` shell click and the Authorities `_select_sandbox` visible-`li` click onto `RescueCapabilitiesPage`. | The rescue district control is that same sandbox `ul.TokensContainer`. `Slicer.select` opens a named combobox and does not operate this shell. The planning input forbids `core/` edits and forbids `Slicer.select`. | A new Layer 2 token helper. Rejected for this slice because `core/` stays unchanged and the sequence is copied, not generalized. |

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No
`update-agent-context` script is present under `.specify/scripts/`;
the marker edit is the update this command defines.

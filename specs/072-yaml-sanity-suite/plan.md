# Implementation Plan: YAML Sanity Suite

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `072-yaml-sanity-suite`) | **Date**: 2026-12-14 | **Spec**: [spec.md](./spec.md)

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
  # EDIT: compose Slicer / KPI / Chart / VisualTable;
  #       apply_screen_filters, read_screen, wait_for_dashboard_idle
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
  slicers whose `value` is not `null` through `core.components.Slicer`,
  reads cards, tabs, charts, and tables into the same shape, and
  returns that dict. It does not import the YAML loader.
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

- Leave `core/portal/` and `core/components/` unchanged. Compose `Slicer`, `KPI`, `Chart`, and `VisualTable` from the rescue page.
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
| `pages/rescue_capabilities/page.py` | EDIT | Apply filters and read a screen. Ready locator unchanged. |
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

- **Layered portal (I)**: PASS. `RescueCapabilitiesPage` already subclasses `ReportShell`. Login, catalog search, and iframe wait stay the Layer 0 methods. Filter interaction uses Layer 2 `Slicer`. The five new read methods sit on the domain page.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. Rescue titles, captions, and expected numbers stay in `data/rescue/db_sanity.yaml` and on the rescue page. `tests/helpers/sanity_yaml/` has no rescue string. `core/` is not edited and does not load the file. Root `conftest.py` does not import the rescue page.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `navigate` and the ready locator stay. Fleet smoke is required when Layer 0 or the fleet navigation surface changes. This plan changes neither. The rescue freshness module is not edited. Its smoke run is a regression check because the page class gains methods. Other sanity packages are not edited.
- **Page object discipline (IV)**: PASS. Tests call `RescueCapabilitiesPage`. Locators stay on that page. The comparer sees dicts, not Playwright locators.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/rescue/db_sanity.yaml`, the same contract the authorities and Marsal sanity suites already use. No business SQL is added. Layer 0 stays free of SQL.
- **Observability (VI)**: PASS. `validation_step` records each phase. Failures name path, expected, actual, and context. The shared session still takes screenshots and traces on failure. ReportPortal stays opt-in.
- **Extract shared behavior only (VII)**: PASS. The walker is the generic engine `tests/helpers/` is for, next to the parity engine. Report tables and filter captions stay on the rescue page and in `data/rescue/`. The existing per-suite `yaml_screen.py` copies stay until a later slice moves them. They are not imported by the new engine.

**Post-design re-check**: PASS. The design adds the helper package and the rescue sanity package, and edits the rescue page plus `data/rescue/db_sanity.yaml`. It does not edit `core/`, root `conftest.py`, the rescue freshness tests, other sanity suites, or spec 065. Placeholder policy is `null` skips, `"X"` is presence, `0` and `""` compare. Views project one source row. Failure text carries path, expected, actual, and context.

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

No constitution violations. The table is empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| | | |

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No
`update-agent-context` script is present under `.specify/scripts/`;
the marker edit is the update this command defines.

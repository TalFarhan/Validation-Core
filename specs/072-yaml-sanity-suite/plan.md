# Implementation Plan: YAML Sanity Suite

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `072-yaml-sanity-suite`) | **Date**: 2026-12-16 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/072-yaml-sanity-suite/spec.md`. The concrete file is `data/rescue/db_sanity.yaml`.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`. Implementation of the suite follows `tasks.md`. This revision keeps the 2026-12-15 Smart Filter decision and records the gaps between that design and the current rescue file and page.

`.specify/feature.json` points at `specs/072-yaml-sanity-suite`. `specs/065-portal-shell-sanity` is the portal-shell crawl. It is not edited.

## 1. Summary & Scope

Add a report-agnostic YAML sanity engine and use it for Rescue Capabilities only.

The engine loads a `dashboard` mapping, checks its shape, classifies placeholders, normalizes text and numbers, and compares a UI reading to the golden tree. `null` skips a leaf. `"X"` checks presence. `0` and `""` are real expectations. A secondary view is a projection of one source row plus explicit overrides, so the walker exists once.

`RescueCapabilitiesPage` applies non-null filters with the Smart Filter sequence and reads cards, tabs, charts, and tables into the same shape. It keeps the current title ready-locator. The test passes each YAML block in. Assertions do not embed districts, years, or measures. Failures name the YAML path, expected, actual, and the screen, tab, and applied filters.

Schema checks run without a browser. Browser checks are parametrized so one screen, tab, component, or tag can run alone.

**In scope**

- `tests/helpers/sanity_yaml/` (loader, schema, normalize, compare, `--sanity-tag`).
- `pages/rescue_capabilities/page.py` filter application and structured read.
- `data/rescue/db_sanity.yaml` labels, view projections, and the existing concrete values.
- `tests/sanity/rescue_capabilities_dashboard/` schema test and parametrized screen test.

**Out of scope**

- Authorities, Marsal, Hasbara, credit, fleet, and hosen sanity modules.
- `core/portal`, `core/components`, root `conftest.py`, `specs/065-portal-shell-sanity/`.
- Warehouse SQL and `docs/COVERAGE_CATALOG.md`.
- Renaming `db_sanity.yaml`.
- A Layer 2 token helper. The token sequence stays copied on the rescue page for this slice.

## 2. Context, Constraints & Assumptions

**Language/Version**: Python 3.11+. Playwright sync API. Settings from `config/settings.py` and `.env`.

**Primary Dependencies**: `pytest`, `PyYAML`, Playwright, `KPI`, `Chart`, `VisualTable`, `bind_dashboard`, `validation_step`. No new package. No SQL client. `Slicer.select` is not used for these token filters.

**Storage**: `data/rescue/db_sanity.yaml`. The page does not load it.

**Target**: Windows workstation (PowerShell), Chromium, existing root browser fixtures.

**Constraints**

- Leave `navigate`, `_report_ready_locator`, and `DASHBOARD_SEARCH_TERM` as they are.
- Rescue titles, filter captions, and expected numbers stay in the YAML and on the rescue page. The engine has no rescue string.
- Filter and tab clicks use the YAML `label`.
- No `sleep`, `wait_for_timeout`, or `networkidle`. Waits use the page timeout and the existing visual-load timeout.
- New Python comments are English.
- One login per browser module, one filter pass per screen, then one read per selected block.
- Register `--sanity-tag` from the rescue conftest. Omitting it runs every block. It is an option, not a marker. `--strict-markers` stays.

**[ASSUMPTION]** `card_titles`, tab `captions`, and table `columns` are locator maps. The page uses them to find a visual. The comparer skips them. They are not measures and they are not a second expected value.

**[ASSUMPTION]** `representation_table[].percentage: 1` is the number 1. Graph `percentage: 100.0` is 100. They are not converted into each other.

**[ASSUMPTION]** Legend `אימון חטיבה/גדוד` and representation event `אימון רענון חטיבה/גדוד` stay different strings.

**[ASSUMPTION]** Drilldown and total `unit_size: "X"` are presence checks. They are not required to equal the source row's `27`.

**[ASSUMPTION]** The operator opens Rescue Capabilities with the same session as the other sanity suites (`LOGIN_URL`, `AUTH_FILE`, `MANUAL_LOGIN`, `HEADLESS`).

**[ASSUMPTION]** Summary cards and `event_breakdown` are read after filters. A tab is read after that tab's `label` is clicked.

### Open Questions / Clarifications Needed

None block implementation. Slicer and tab captions are already in the file: `בחר/י מחוז`, `בחר/י נפה`, `בחר/י רשות`, `בחר/י יחידה`, `סע"ר`, `מחלץ 02`. The four assumptions above are the spec decisions. A browser mismatch reports path, expected, and actual. It does not invent a conversion.

### Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after this design revision.*

- **Layered portal (I)**: PASS with a recorded exception. `RescueCapabilitiesPage` subclasses `ReportShell`. Login, catalog search, and iframe wait stay on Layer 0. Token selection copies the Hosen and Authorities sequence onto this page. `Slicer.select` is not called. Complexity Tracking records that copy. Card, chart, and table reads stay on the domain page.
- **Zero domain leakage (II)**: PASS. Rescue strings stay in `data/rescue/db_sanity.yaml` and on the rescue page. `tests/helpers/sanity_yaml/` has no rescue string. `core/` is not edited. Root `conftest.py` does not import the rescue page.
- **Existing tests are the contract (III)**: PASS. `navigate` and the ready locator stay. Fleet smoke is not a gate because Layer 0, Layer 2, and the fleet page are not edited. The rescue freshness module is not edited. Its smoke run is a regression check because the page class gains methods.
- **Page object discipline (IV)**: PASS. Tests call `RescueCapabilitiesPage`. The comparer sees dicts.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus the golden YAML, the same contract the authorities and Marsal suites already use. No business SQL is added.
- **Observability (VI)**: PASS. `validation_step` records each phase. Failures name path, expected, actual, and context. Screenshots and traces stay on the shared session.
- **Extract shared behavior only (VII)**: PASS. The walker is a generic engine under `tests/helpers/`. Existing per-suite `yaml_screen.py` copies stay until a later slice. They are not imported here.

**Post-design re-check (2026-12-16)**: PASS. This revision does not add a `core/` edit, a new package, or a second walker. It requires the golden file and the composed-path projection to match the spec. The Principle I copy stays limited to `pages/rescue_capabilities/page.py`.

## 3. Proposed Architecture & Design

```text
tests/helpers/sanity_yaml/
  loader.py       # UTF-8 load of the dashboard mapping
  schema.py       # shape and placeholder classification
  normalize.py    # text, numbers, percents
  compare.py      # tree walk, views, failure text
  plugin.py       # --sanity-tag, default off
  test_engine.py  # offline cases for the walker
pages/rescue_capabilities/page.py
  # apply_screen_filters, read_screen, wait_for_dashboard_idle
tests/sanity/rescue_capabilities_dashboard/
  conftest.py     # bind_dashboard + plugin
  test_yaml_schema.py
  test_screen_sanity.py
data/rescue/db_sanity.yaml
```

| Module | Responsibility |
|---|---|
| Loader | Return `dashboard`. Reject a missing file, a non-mapping root, and a missing `dashboard` key. |
| Schema | Walk structure only. Record `null` as skip and `"X"` as presence. Reject any other placeholder token. |
| Page | Set each non-null slicer, then return a dict in the golden shape. Do not import the loader. |
| Comparer | Expand views, then walk leaves once. Tests do not contain a second walker. |
| Specs | Schema test does not request `dashboard`. Screen test is parametrized from YAML keys. |

The test calls `navigate()`, `apply_screen_filters(screen)`, `wait_for_dashboard_idle()`, `read_screen(screen, section)`, then `assert_matches(actual, expected, context)`.

### Comparison rules

| Case | Rule |
|---|---|
| Failure text | `<path>: expected=<expected> actual=<actual> context=screen=<screen> tab=<tab> filters=<filters>`. A missing section adds `actual=missing` and `reason=העוגן לא נמצא ולכן הבלוק לא נבדק`. |
| Text | Strip, drop bidi marks, fold gershayim to `"`, fold geresh to `'`, collapse whitespace. Do not reverse RTL. |
| Integers | Exact, after dropping grouping commas, spaces, NBSP, and a trailing percent sign. |
| Floats | Absolute tolerance `0.01` when either side has a fractional part. `100` and `100.0` match. |
| Percents | `"100%"` and `100.0` become 100. A representation `1` stays 1. |
| `"X"` | Non-empty trimmed text that is not `nan` or `error`. The character X is not required. |
| `null` / missing golden leaf | Skip. A missing actual key for a compared leaf fails. |
| `0` and `""` | Compared. They do not skip. |
| String lists (`legend`) | Every golden string is present. Extras ignored. Order not required. |
| Number lists (`data`) | Ordered, same length. The rescue file has none. |
| Row lists | Identity is the non-null string fields that are not measures. Extra UI rows ignored. A missing golden row fails. |
| `has_table: false` | Fail if the reading contains a row list. |

Measures: `value`, `total`, `percentage`, `count`, `score`, `unit_size`, `ready`, `not_ready`, `total_label`, `establishment_year`.

Structural keys, not leaves: `title`, `view_code`, `label` on a filter or tab, `id`, `kind`, `parts`, `join`, `path_field`, `aggregate`, `overrides`, `tags`, `chart_type`, `type`, `direction`, `theme`, `has_table`, `card_titles`, `captions`, `columns`.

### Views

`table.rows` is the source. Expansion happens before the leaf walk.

- `views.drilldown` with `kind: composed_path`: copy the source leaves, set `path_field` to `parts` joined by `join`, then apply `overrides`. Rescue path is `ביקורת חטיבה, מועצה אזורית אשכול, אשכול, נפת הבשור, מחוז דרום`. Rescue `path_field` is `next_year_event_path`. Override `unit_size: "X"`.
- `views.total` with `kind: summary` and `aggregate: copy_when_single`: copy the one source row, set `label` to `סך הכל`, then apply `overrides`. Override `unit_size: "X"`. The engine has no built-in list of total words.
- `aggregate: sum` is rejected until a screen uses it.

The current comparer copies source leaves for `summary` only. `composed_path` currently emits the path and the overrides. That is a gap. The projection must copy the source leaves for both kinds so shared fields are checked once. See `contracts/sanity-compare.md`.

### Smart Filter sequence

For each non-null `screen["filters"]` entry, in YAML order, using that entry's `label` and `value`:

1. Find `input[placeholder]` via `_quote_variants(label)`. The shell is its ancestor `ul.TokensContainer`. If the input is absent, use the `ul.TokensContainer` whose visible text contains `label`.
2. Accept only a single-field shell: `width <= 450` and `height <= 80`. A taller box is the filter column. Do not click it or its parent. If none matches, fail with `stage=input` and do not click.
3. If the shell text already contains `value`, continue.
4. Click that shell, force-click `shell.locator("input").first`, `fill` `value` with `force=True`, press Enter. If the shell has no inner input, press Escape and fail with `stage=input`.
5. If the shell text still lacks `value`, click a visible `li` whose text equals `value`. If none exists, press Escape and fail with `stage=option` plus the clicked shell box `x,y,width,height`. A popup opened while the shell has no active input is not a valid list.
6. Press Escape, call `wait_for_dashboard_idle`, and require the shell text to contain `value`. Otherwise fail with `stage=chip`.

Failure text:

`dashboard.filters.<id>: expected=<value> actual=missing stage=<input|option|chip> label=<label>`

`authority` and `unit` stay unselected because their values are `null`. No arrow, svg, chevron, or coordinate click. Do not call `Slicer.select`.

The page currently polls with `wait_for_timeout` and looks for an `li` outside the token list before Escape and idle. The slice brings `_select_filter` back to the six steps above. See `contracts/rescue-screen.md`.

### Golden shape

The file stays `data/rescue/db_sanity.yaml`. One screen: `screen_1_national_status`. Concrete numbers and Hebrew strings stay, including `unit_size: 27` on the source row, `score: null`, legend `אימון חטיבה/גדוד`, and representation event `אימון רענון חטיבה/גדוד`.

The live file has drifted. `views` is a single `show_as_table` block with `total_row_*` overrides, and representation rows use `value: 1` instead of `percentage: 1`. Restore `views.drilldown`, `views.total`, and `percentage: 1`. Keep the locator maps `card_titles`, `captions`, and `columns`. Do not invent a score.

### Project structure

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

Generic comparison lives in `tests/helpers/sanity_yaml/` because constitution VII already places generic engines there. The rescue page owns slicer interaction and visual reads. The golden file stays Layer 3.

### Complexity Tracking

Principle I says a domain page composes `Slicer` and does not copy click-and-retry logic into another report. This slice copies the existing token sequence instead. The exception is limited to `pages/rescue_capabilities/page.py`.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| I. Copy the Hosen `_select_smart_filter` shell click and the Authorities `_select_sandbox` visible-`li` click onto `RescueCapabilitiesPage`. | The rescue district control is that same sandbox `ul.TokensContainer`. `Slicer.select` opens a named combobox and does not operate this shell. This slice forbids `core/` edits and forbids `Slicer.select`. | A new Layer 2 token helper. Rejected because `core/` stays unchanged and the sequence is copied, not generalized. |

## 4. Implementation Phases / Slices

Dependencies run downward. A phase's exit criterion is the gate for the next phase that needs it. Phases 1, 2, and 5 are already present in the tree. Phases 3, 4, and 6 close the gaps this revision records. `tasks.md` remains the task list.

### Phase 1 — Engine foundation

**Objective**: Load a dashboard mapping and classify placeholders without a browser.

**Areas**: `tests/helpers/sanity_yaml/loader.py`, `schema.py`, `__init__.py`.

**Changes**: UTF-8 `safe_load`. Return `dashboard`. Schema rules in `contracts/sanity-yaml.md`.

**Exit**: `pytest tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -m sanity -v` passes and does not open a browser. Covers US1, FR-001, FR-002, FR-003, SC-001.

### Phase 2 — Normalize and compare

**Objective**: One walker for leaves and views.

**Areas**: `normalize.py`, `compare.py`, `test_engine.py`.

**Changes**: Normalization and failure text in `contracts/sanity-compare.md`. `composed_path` copies source leaves, writes the joined path, then applies overrides. `summary` / `copy_when_single` does the same and sets `label`.

**Exit**: `pytest tests/helpers/sanity_yaml/test_engine.py -v` passes. The composed-path case fails if shared source fields are dropped. The engine module stays unmarked. Covers FR-005, FR-006, and the edge cases for `null`, `"X"`, `0`, `""`, percents, and Hebrew folding.

### Phase 3 — Golden file contract

**Objective**: `data/rescue/db_sanity.yaml` matches the data model.

**Areas**: `data/rescue/db_sanity.yaml` only.

**Changes**: Keep current titles, labels, measures, `score: null`, and locator maps. Replace `views.show_as_table` with `views.drilldown` and `views.total` as specified in section 3. Representation rows use `percentage: 1`, not `value: 1`. Do not change a concrete number to make a later browser run pass.

**Exit**: The schema test from Phase 1 still passes, including a `skip` record for `score` and a `presence` record for `execution_status` and for both view `unit_size` overrides.

### Phase 4 — Rescue read and Smart Filter

**Objective**: The page applies non-null filters and returns a dict the comparer can walk.

**Areas**: `pages/rescue_capabilities/page.py` only.

**Changes**: `apply_screen_filters`, `read_screen`, `wait_for_dashboard_idle` per `contracts/rescue-screen.md`. Remove fixed `wait_for_timeout` calls on this path. `fill(..., force=True)`. Re-check the chip after Escape and idle. Do not edit Hosen, Authorities, `core/`, or the YAML in this phase. Leave `navigate` and the ready locator unchanged.

**Exit**: A five-node browser run gets past filter application: district chip `מחוז דרום`, then sub-district chip `נפת הבשור`, canvas no longer the unfiltered `17,243`. If a node fails, stop and report the stage line and the clicked box. Do not invent a selector in that run.

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -k "summary_cards or tabs-saar or tabs-mihaletz_02 or graph_1_2026 or graph_2_2027" -v
```

Covers FR-008, FR-009, AC-001 through AC-006.

### Phase 5 — Parametrized screen compare and subset selection

**Objective**: The whole file or one screen, tab, component, or tag can run.

**Areas**: `tests/sanity/rescue_capabilities_dashboard/conftest.py`, `test_screen_sanity.py`, `tests/helpers/sanity_yaml/plugin.py`.

**Changes**: Ids `screen_1_national_status`, `summary_cards`, `tabs-saar`, `tabs-mihaletz_02`, `graph_1_2026`, `graph_2_2027`. `--sanity-tag` defaults to every block. Screen tag `screen_1` stays. Assertions read expected values from the loaded block. Each phase is a `validation_step`. Docstrings use Objective / Preconditions / Test Steps / Expected Result. Marker `sanity`.

**Exit**: `-k mihaletz_02 --collect-only` lists only that node. `--sanity-tag screen_1 --collect-only` lists every section of the screen. A run with neither option collects every section. Covers US3, FR-007, SC-003.

### Phase 6 — Full-screen gate and freshness

**Objective**: The non-null golden leaves match the report, and the existing rescue smoke still passes.

**Areas**: No new files. Fixes stay in the page reader or the walker. Concrete golden numbers stay.

**Exit**:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/rescue_capabilities_dashboard/test_screen_sanity.py -m sanity -v
.\venv\Scripts\python.exe -m pytest tests/ui/rescue_capabilities_dashboard/ -m sanity -v
```

Phase 6 starts only after Phase 4's five-node run passes. Covers US2, SC-002, SC-004, SC-005.

## 5. Verification & Testing Strategy

| Requirement | Check |
|---|---|
| US1, FR-001, FR-002, FR-003, SC-001 | `test_yaml_schema.py -m sanity`. No browser fixture. In-memory `TODO` and a non-null filter without `label` raise `schema:`. |
| US2, FR-004, FR-005, FR-006, SC-002, SC-005 | `test_engine.py` offline, then `test_screen_sanity.py -m sanity`. Failure text contains path, expected, actual, screen, tab, filters. |
| US3, FR-007, SC-003 | `-k mihaletz_02` and `--sanity-tag screen_1`, first `--collect-only`, then one browser run of the tab. |
| FR-008, FR-009, AC-003 | Page methods only. Ready locator and `navigate` unchanged. Captions come from YAML `label`. |
| FR-010 | `sanity` marker and `validation_step` on browser phases and the schema test. |
| FR-011, FR-012, SC-004 | Diff stays inside the slice paths. Freshness smoke. Engine package contains no rescue caption or expected measure. Comments English. |
| Edge: empty file or `dashboard` not a mapping | Loader raises `schema:` before a browser test. |
| Edge: `has_table: false` with rows | Schema rejects a `table` block. Comparer rejects UI rows. |
| Edge: all-null chart | Comparer skips that chart. |
| Edge: extra UI rows | Ignored. Missing golden row fails. |
| Edge: visible slicer caption missing from YAML | Schema fails when a non-null filter has no `label`. No caption fallback in the engine. |

Offline command, no browser:

```powershell
.\venv\Scripts\python.exe -m pytest tests/helpers/sanity_yaml/test_engine.py tests/sanity/rescue_capabilities_dashboard/test_yaml_schema.py -v
```

Fleet smoke is not a gate. `core/`, `pages/fleet_dashboard/`, and the other sanity packages are not edited.

Test data is the rescue file plus the in-memory trees in `test_engine.py` (Hebrew row, `"X"`, `null` score, composed path, summary override, `1` versus `"100%"`).

## 6. Risks, Edge Cases & Rollout

| Risk | What fails | Mitigation |
|---|---|---|
| Token shell never commits the chip | Canvas stays on unfiltered `17,243`. Every browser node fails in `apply_screen_filters`. | Stop on the stage line and the clicked box. Do not add an arrow, svg, chevron, or coordinate selector in that run. |
| Golden file drift | `show_as_table` and `value: 1` pass the schema but do not check the drilldown path, the total caption, or representation `percentage`. | Phase 3 restores the contracted shape before the full-screen gate. |
| `composed_path` drops source leaves | Shared fields such as `execution_status` are not compared on the drilldown. | Phase 2 copies source leaves before overrides. The engine test covers that projection. |
| Fixed sleeps | Filter polls hide a slow visual and flake under load. | Phase 4 removes `wait_for_timeout` on this path. Idle wait uses the existing visual-load timeout. |
| Principle I copy | A third report would copy the token sequence again. | Exception is this page only. A Layer 2 helper is a later slice and is out of scope here. |
| Hebrew fold | Gershayim or bidi marks fail a string that otherwise matches, or fold two different events into one. | Fold only the marks listed in section 3. Do not fuzzy-match legend text to representation events. |
| Extra UI rows ignored | A duplicate row on screen is not a failure. | Spec rule. A missing golden row still fails. |
| `"X"` too loose | Any non-empty text passes, including a value other than X. | Spec rule. Empty, `nan`, and `error` still fail. |
| `score: null` | A later edit fills a score the report does not show. | Do not invent a score. Schema records the leaf as skip. |

**Compatibility**: No migration. The filename and the `dashboard` root stay. Other suites keep their own `yaml_screen.py`. No new pytest marker, credential, or setting.

**Rollout**: Offline schema and engine tests first. Then the five-node filter run. Then the full screen and the rescue freshness smoke. A filter-stage failure stops the slice. There is no feature flag. The suite is opt-in by path: it does not run as part of another dashboard's package.

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No `update-agent-context` script is present under `.specify/scripts/`. The marker edit is the update this command defines.

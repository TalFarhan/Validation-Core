# Research: YAML Sanity Suite

## Feature directory

- **Decision**: Plan this work in `specs/072-yaml-sanity-suite` and point `.specify/feature.json` there. Leave `specs/065-portal-shell-sanity` as the portal-shell crawl.
- **Rationale**: Spec 065 checks that catalog products open. Its spec forbids reading filters, KPIs, charts, and tables. The request is a YAML data suite, and the checkout `test/rescue-dashborad` plus `data/rescue/db_sanity.yaml` identify the first file. The next free spec number is 072.
- **Alternatives considered**: Rewriting the 065 plan. Rejected because that would replace a finished portal-shell contract with an unrelated data suite. Running `/speckit-plan` in place against 065 would have edited that plan.

## Golden file name

- **Decision**: Keep `data/rescue/db_sanity.yaml`. Treat that path as the sanity reference the request calls `sanity.yaml`.
- **Rationale**: Authorities, Marsal, Hasbara, and credit already use `db_sanity.yaml` under `data/<report>/`. A second filename would split the Layer 3 convention.
- **Alternatives considered**: Add `data/rescue/sanity.yaml` and leave the current file. Rejected as two sources for one screen.

## First consumer

- **Decision**: Wire the engine to Rescue Capabilities only.
- **Rationale**: The page object is still the spec-006 shell (`pages/rescue_capabilities/page.py` sets a title locator and does not read visuals). The golden file is a draft of one screen. Authorities (`tests/sanity/authorities_status_dashboard/yaml_screen.py`) and Marsal (`tests/sanity/marsal_dashboard/yaml_screen.py`) already pass. Moving them is a separate slice.
- **Alternatives considered**: Replace every `yaml_screen.py` in this slice. Rejected because constitution III treats those modules as the current contract, and their golden shapes differ (Marsal sidebar, authorities Hebrew keys, Hasbara durations).

## Where the engine lives

- **Decision**: `tests/helpers/sanity_yaml/` for load, schema, normalize, compare, and the pytest option plugin.
- **Rationale**: Constitution VII limits `tests/helpers/` to generic engines. `tests/helpers/db_parity_engine.py` is the precedent: YAML in, comparison out, no report labels. `core/` must not parse `data/<report>/`.
- **Alternatives considered**: A new `core/components` comparer. Rejected because Layer 2 is visual reading, and a golden-file walker would pull YAML policy into `core/`. One more `yaml_screen.py` under the rescue suite only. Rejected because the request asks for one walker reused by later screens.

## Placeholder policy

- **Decision**: `null` and a missing leaf skip. `"X"` requires non-empty UI text other than `nan` or `error`. `0` and `""` compare as real values. Schema rejects any other token used as a placeholder.
- **Rationale**: This matches `_assert_value` in the Marsal and authorities walkers. The rescue file already uses both `null` chart slices and `"X"` status cells, and bare `score:` loads as `null`. The request asks for a defined skip, not a crash.
- **Alternatives considered**: Fail the schema when any `null` remains. Rejected because the request says a placeholder is not a bug unless the schema forbids it. Treat `"X"` as the literal character. Rejected because both existing walkers use it as a mask.

## Secondary views

- **Decision**: `table.rows` is the source. `views.drilldown` with `kind: composed_path` joins named source fields. `views.total` with `kind: summary` and `aggregate: copy_when_single` projects that row. `overrides` replace projected leaves. One walker compares the expanded tree.
- **Rationale**: The current file repeats the מחלץ row under `row_1`, `drilldown_table_summary`, and `total_row`. The path string is exactly `next_year_event`, `unit`, `authority`, `sub_district`, `district` joined by `", "`. `unit_size` is the exception: 27 on the source and `"X"` on the views, so overrides exist.
- **Alternatives considered**: Keep three full copies and compare each with the same walker. Rejected because the request forbids duplicated expectations for one underlying row. Always project `unit_size` from the source. Rejected because that would change the written `"X"` into 27.

## Comparison details

- **Decision**: Reuse the Marsal text fold (bidi marks, gershayim, geresh, whitespace). Integers exact. Floats within 0.01 absolute when a side has a fraction. Percent strings parse to numbers before that rule. String lists are membership checks. Dict rows match on non-measure string identity; extra UI rows are ignored. Failure text always includes path, expected, actual, and screen/tab/filter context. A missing anchor uses `actual: missing` and the existing Hebrew reason `העוגן לא נמצא ולכן הבלוק לא נבדק`.
- **Rationale**: The two existing walkers already agree on fold, `"X"`, null-skip, and extra-row ignore. They differ on the failure sentence (Marsal uses `ui=` / `golden=`; authorities use the Hebrew anchor). The request asks for path, expected, actual, and context, so the new sentence follows the request and keeps the Hebrew reason for a missing section. Tolerance is only for fractional display; integers stay exact so `27` cannot pass as `28`.
- **Alternatives considered**: Exact float equality. Rejected for values such as the authorities-style `93.75` that Power BI sometimes paints with a rounded tenth. Fuzzy Hebrew matching between legend and table. Rejected because the rescue file already contains both `אימון חטיבה/גדוד` and `אימון רענון חטיבה/גדוד`.

## Filter and tab labels

- **Decision**: Each operated filter and every tab stores `label` in the YAML. Implementation copies the caption from the live report. The engine and the test bodies do not contain those strings. `null` filter values are not applied, matching Marsal's `selected_value is None` skip. Token selection does not call `Slicer.select`. The Smart Filter sequence below is the operator.
- **Rationale**: The request forbids hardcoded regions and field names in assertions, and constitution II forbids those strings in a shared helper. The current rescue YAML has ids (`district`, `saar`) and no captions. Inventing `מחוז` or `סער` in the plan would freeze a guess.
- **Alternatives considered**: A caption dict on the page class. Legal for a domain page, and rejected as the primary source because a new tab would then require a Python edit for a string the golden file can hold. Hardcode the four filter captions in the test. Rejected by the request.

## Subset runs

- **Decision**: Parametrize browser cases with ids taken from YAML keys (`screen_1_national_status`, `summary_cards`, `tabs-saar`, `tabs-mihaletz_02`, `graph_1_2026`, `graph_2_2027`) so `-k` selects them. Add `--sanity-tag` in `tests/helpers/sanity_yaml/plugin.py`, loaded from the rescue conftest. Omitting the option runs every block. Do not add a pytest marker.
- **Rationale**: `pytest.ini` uses `--strict-markers`. A new marker is unnecessary when node ids already carry the screen, tab, and component. A tag option covers the request's tag filter without affecting suites that do not load the plugin.
- **Alternatives considered**: Put the option in root `conftest.py`. Rejected to keep the root file free of sanity-plugin policy. Add `tests/sanity/conftest.py`. Rejected so collecting `tests/sanity/test_portal_navigation.py` does not load rescue hooks.

## Schema versus browser

- **Decision**: `test_yaml_schema.py` and `test_engine.py` do not request `dashboard`. The schema test loads the rescue file. The engine test uses in-memory trees, including a Hebrew row, an `"X"` leaf, a `null` score, a composed path, and a summary override.
- **Rationale**: The request separates structure validation from system verification. Offline tests keep a bad walker from needing a portal session to be seen.
- **Alternatives considered**: One browser test that also asserts the schema. Rejected because a schema failure would then look like a UI failure and would need a session.

## Numbers that look related and are not

- **Decision**: Compare `representation_table[].percentage: 1` as 1 and `percentage: 100.0` on the graph as 100. Do not cross-check them.
- **Rationale**: The file stores both. Collapsing them would hide a real disagreement if the table cell is a count.
- **Alternatives considered**: Treat `1` as 100% or as 1%. Rejected until the screen shows which glyph is in that cell. The first browser failure will show the actual cell if the assumption is wrong.

## Token dropdown open (2026-12-15)

Superseded by the Smart Filter sequence below. The arrow, svg, chevron, parent, and coordinate probe are withdrawn. A parent click opened `בחר/י נפה`. A box taller than 80px is the filter column, not the field.

## Smart Filter sequence (2026-12-15)

- **Decision**: On `RescueCapabilitiesPage`, replace the district opener with the sequence already used by `pages/hosen_status/page.py` `_select_smart_filter` and `pages/authorities_status/page.py` `_select_sandbox`. Edit only `pages/rescue_capabilities/page.py`. Leave `data/rescue/db_sanity.yaml` and `core/` unchanged. Do not call `Slicer.select`. For each non-null filter, in YAML order: find `input[placeholder]` in a sandbox frame via `_quote_variants(label)` and take its ancestor `ul.TokensContainer`; if the input is absent, use the `ul.TokensContainer` whose visible text contains `label`. Accept the shell only when its box is one field (`width <= 450` and `height <= 80`). If the shell text already contains `value`, continue. Otherwise click that shell, force-click `shell.locator("input").first`, `fill` `value`, and press Enter. If the shell text still lacks `value`, click a visible `li` whose text equals `value`. Then Escape, `wait_for_dashboard_idle`, and require the shell text to contain `value`. Failures stay `dashboard.filters.<id>: expected=<value> actual=missing stage=<input|option|chip> label=<label>`. `stage=option` includes the clicked shell box as `x,y,width,height`. This amendment runs T027 and then T028 once. It does not start freshness, the full-screen gate, or a separate `-k mihaletz_02` run. A failed node stops the slice. No new selector is invented in that run.
- **Rationale**: The same sandbox token shell already opens on Hosen and Authorities by clicking the `ul`, force-clicking the inner input (the `ul` intercepts an ordinary click), filling, and pressing Enter, then clicking a visible `li` when the chip is still absent. The Hosen guard rejects a shell wider than 450 or taller than 80, which is what keeps the click off the filter column. `Slicer.select` still targets a named combobox. Copying the working sequence onto the rescue page matches the planning input and keeps report labels out of `core/`. The copy is the Principle I exception in the plan's Complexity Tracking table.
- **Alternatives considered**: Keep the arrow probe. Rejected because the parent click opened `בחר/י נפה` and a tall box is the column. Call `Slicer.select`. Rejected because these slicers are token shells, and the planning input forbids that call. Add a Layer 2 token helper under `core/components/`. Rejected for this slice because `core/` is unchanged. Invent another icon, svg, chevron, or coordinate selector after one failed run. Rejected. The run stops and reports the stage line and the clicked box.

## Locator maps (2026-12-16)

- **Decision**: `card_titles`, tab `captions`, and table `columns` are locator maps. The rescue page uses them to find a visual. The comparer skips those keys. The schema does not treat them as measures.
- **Rationale**: The spec puts visible captions in the YAML so the engine stays free of rescue strings. Card titles and column headers are the same kind of caption as filter `label`. Comparing them would duplicate the caption as an expected measure.
- **Alternatives considered**: Hardcode the Hebrew titles on `RescueCapabilitiesPage`. Rejected because a caption change would then require a Python edit, and the golden file already holds the string. Compare the caption text as a leaf. Rejected because the caption is how the page finds the value, not a second value.

## Golden file drift (2026-12-16)

- **Decision**: Restore `views.drilldown` (`composed_path`, `path_field: next_year_event_path`, override `unit_size: "X"`) and `views.total` (`summary`, `label: סך הכל`, `aggregate: copy_when_single`, override `unit_size: "X"`). Representation rows use `percentage: 1`. Keep the concrete numbers, the labels already copied from the report, `score: null`, and the locator maps.
- **Rationale**: The live file has one `show_as_table` view and `value: 1` on representation rows. That shape does not match the spec's drilldown path, total view, or the `percentage` leaf. The schema accepts it because `composed_path` is a legal kind and `value` is a legal leaf. Accepting it would leave FR-005 and the representation edge case unchecked.
- **Alternatives considered**: Treat `show_as_table` as the spec's drilldown. Rejected because there is no `summary` view and the overrides are `total_row_*` keys, not `unit_size`. Treat `value: 1` as the representation percentage. Rejected because the spec names the leaf `percentage` and the graph already uses that key for `100.0`.

## Composed-path projection (2026-12-16)

- **Decision**: `composed_path` copies the source leaves, sets `path_field` to the joined parts, then applies overrides. `summary` already copies the source row.
- **Rationale**: The spec says shared fields are compared from the source row and a view field with a different expectation uses the override. The current `_project` for `composed_path` returns only the overrides and the path, so shared fields on the drilldown are not checked.
- **Alternatives considered**: Compare shared fields only on `table.rows`. Rejected because the spec requires the drilldown view to carry those fields through the one walker.

## Warehouse

- **Decision**: This slice does not add SQL. The oracle is the golden YAML.
- **Rationale**: Specs 062, 066, and 071 use the same UI-versus-YAML contract and record constitution V as pass for that slice. `docs/COVERAGE_CATALOG.md` is the fleet measure map and gains no row here.
- **Alternatives considered**: Generate the rescue expectations from the warehouse. Out of scope for a file that already stores the expectations, including masked cells.

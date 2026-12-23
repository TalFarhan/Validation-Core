# Phase 0 Research: Mass Events Dashboard YAML Sanity

No item is left as NEEDS CLARIFICATION.

## Parsed model (from the golden YAML)

The file `data/mass_events/dashboard_mass_events.yaml` loads with
`yaml.safe_load`. Root key `dashboard`.

| Entity | YAML path | Snapshot |
|--------|-----------|----------|
| Title | `dashboard.title` | `תמ"ץ אירועים המוניים` (`ץ`, U+05E5) |
| Notice | `dashboard.notice` | `הנתונים בטיוב על ידי מחוזות פקע"ר` |
| Screen 1 | `screen_1_nature_center_activities` | `פעילויות מוקד טבע` |
| Screen 2 | `screen_2_mass_events` | `אירועים המוניים` |
| Date (both screens) | `*.date` | `23.12.2026 ומעלה` |
| Filters (both screens) | `*.filters` | `guidance_area: [אילת]`; district / sub-district / authority / defense policy / event status / institution at the all-items labels; participants `0`–`100000` |
| Screen 1 KPI | `summary.total_planned_activities` | `90` |
| Screen 1 categories | `activities_status` | full `90` with 7 listed rows; partial / limited / essential `0` and empty lists |
| Screen 2 KPIs | `summary` | planned `1`, upcoming `1`, cancelled `0` |
| Screen 2 categories | `events_status` | full activity holds the one event; the other three groups are zeros |
| Map legend | `map_legend` | mass event `מתקיים` / green dot; nature-center black dot; six defense-policy labels |

Derived rules that the YAML itself supports:

- Screen 1 category counts `90+0+0+0` equal `total_planned_activities`.
- Screen 1 lists 7 rows and records `visible_rows_count: 7` against
  `count: 90`. Pagination is explicit.
- Every listed Screen 1 row has `guidance_area: אילת`, date `23/12/26`,
  `alerts_last_48h: 0`, and `defense_policy: פעילות מלאה`.
- Every listed `participants` value sits inside `0`–`100000`.
- Screen 2 category planned counts `1+0+0+0` equal `summary.planned_events`.
- The Screen 2 event status `מתקיים` matches the legend label.
- Screen 2 `start_time` `23/12/26, 21:30` is later than `end_time`
  `23/12/26, 21:00` on the same calendar day. That is a chronology
  finding in the snapshot itself. Snapshot compare still expects those
  painted strings. The derived check classifies the inversion after the
  live read.
- Several strings end in `...`. Those are truncated display values.
- Screen 2 `excepted`, `notes`, and `open_area_or_structure` are `null`.

## Decision: New spec directory `082-mass-events-yaml-sanity`

- **Decision**: Plan this request in `specs/082-mass-events-yaml-sanity`.
  Repoint `.specify/feature.json`. Leave the git checkout on `main`.
- **Rationale**: Setup would otherwise have resolved the pinned feature
  to `specs/081-marsal-row-pair-read`. That spec is a Marsal reader fix.
  Its plan already exists. This command asks for Mass Events YAML
  sanity. Overwriting 081 would erase a different slice.
- **Alternatives considered**: Fill 081's existing plan (contradicts its
  spec). Switch to a new git branch (planning in this repo does not
  switch the checkout).

## Decision: Snapshot mode against the existing YAML

- **Decision**: Compare present leaves to the painted UI. Run derived
  rules on the reading. Mark checks that need unlisted rows, tooltip
  text, or slicer values absent from the YAML as `Blocked`.
- **Rationale**: The user asked for Snapshot or Dynamic. The attached
  file is a dated snapshot (`23.12.2026 ומעלה`) with exact counts and
  rows. Dynamic mode would ignore those leaves. The user also forbade
  fabricating hidden rows and expected values.
- **Alternatives considered**: Dynamic-only structure checks (throws
  away the snapshot the file exists to hold). Rewriting the YAML from a
  live dump during planning (forbidden; planning does not execute the
  live suite, and a failed read must not edit goldens).

## Decision: Restore `MassEventsPage` import before any reader work

- **Decision**: Indent `self.url = settings.LOGIN_URL or settings.DASHBOARD_URL`
  inside `__init__`. Keep the URL expression. Then add methods.
- **Rationale**: `ast.parse` of `pages/mass_events/page.py` raises
  `IndentationError: unexpected indent` at `_report_ready_locator`.
  `self.url` is at column 0. The smoke suite cannot import the page
  until this is fixed.
- **Alternatives considered**: Leave the indent and work around it in
  tests (the page still would not import). Change the URL source
  (unrelated to the syntax failure).

## Decision: Keep the catalog search term; compare the YAML title on screen

- **Decision**: `DASHBOARD_SEARCH_TERM` stays `תמ"צ אירועים המוניים`
  (`צ`, U+05E6), matching the page, handover, and portal-shell catalog.
  After open, compare the painted heading to `dashboard.title`
  (`ץ`, U+05E5).
- **Rationale**: Catalog search and the in-report heading are different
  surfaces. Changing the search term without a live catalog miss would
  risk the existing smoke open. The YAML title is the snapshot of the
  heading.
- **Alternatives considered**: Change the search term to the YAML
  spelling now (unverified against the catalog). Rewrite the YAML title
  to `צ` (golden edit without a live read).

## Decision: Two screen tests, one helper

- **Decision**: `test_screen1_sanity.py` and `test_screen2_sanity.py`.
  Shared load/compare/derived rules in `yaml_screen.py`. Fixture
  `bind_dashboard(MassEventsPage)`.
- **Rationale**: The YAML has two independent screens with different
  row shapes. Hosen and authorities already split sanity by screen.
  One helper avoids duplicating the walk.
- **Alternatives considered**: One test that walks both screens (a
  Screen 1 failure would hide Screen 2). A shared engine under
  `tests/helpers/` (constitution VII). Adding assertions to the smoke
  file (mixes freshness with the golden walk).

## Decision: Open a screen by YAML title; apply date then filters

- **Decision**: `open_screen(title)` clicks the navigation control named
  by the YAML title. `apply_screen_filters(block)` applies `date`, then
  each `filters` entry in key order. `guidance_area` is a list and is
  applied item by item. Participants min/max are range inputs.
- **Rationale**: Authorities already opens screens by golden title.
  The Mass Events YAML has no Hebrew filter labels, only keys. The
  domain page maps keys to accessible names after the first live look.
  That map is report-specific and stays on the page.
- **Alternatives considered**: Hardcode Hebrew slicer names in the test
  (violates page-object discipline). Add labels to the YAML now
  (golden edit). Treat all-items labels as skips (they are selections).

## Decision: Compare listed rows; do not page through hidden Screen 1 rows

- **Decision**: Match the seven golden activity rows. Assert
  `visible_rows_count == 7` and `count == 90`. Do not scroll or export
  to invent the other 83 rows. Record them as a coverage gap.
- **Rationale**: The YAML itself says only seven rows are visible and
  lists only those seven. Fabricating the rest is forbidden.
- **Alternatives considered**: Require all 90 rows (the file does not
  contain them). Ignore `visible_rows_count` (the file records it).

## Decision: Truncation is a prefix match

- **Decision**: A golden string ending in `...` passes when the painted
  cell starts with the same prefix. Tooltip or detail-view expansion is
  `Blocked` unless the live reader can open it without guessing the
  hidden suffix.
- **Rationale**: The snapshot recorded the truncated paint. The full
  source value is not in the file.
- **Alternatives considered**: Require an exact `...` match only (fails
  if the UI later shows the full string). Guess the hidden suffix
  (fabrication).

## Decision: Chronology is a derived finding, not a YAML rewrite

- **Decision**: Compare `start_time` and `end_time` to the YAML. Then
  evaluate `start <= end`. If the painted row matches the YAML and
  start is after end, classify the inversion as Source Data Anomaly
  unless the UI reordered the fields, in which case it is an App/UI
  Bug.
- **Rationale**: The snapshot already contains the inversion. Snapshot
  mode must not "correct" goldens. The user's business-logic scope
  still requires the chronology check.
- **Alternatives considered**: Fail the snapshot compare because start
  is after end (mixes golden match with business logic). Edit the YAML
  end time (forbidden).

## Decision: No SQL client

- **Decision**: Do not add `db/clients/mass_events.py`.
- **Rationale**: The user named the YAML as the spec. Other dashboard
  sanity slices compare UI to golden files without a warehouse client.
  Principle V still holds: Layer 0 gains no business SQL.
- **Alternatives considered**: A read-only client the test does not
  call (unused surface).

## Decision: Plan phase does not execute the live suite

- **Decision**: `/speckit-plan` writes the design and the derived
  matrix. Live Actual / Status stay unexecuted. `/speckit-implement`
  runs `pytest tests/sanity/mass_events_dashboard/ -m sanity -v`.
- **Rationale**: The plan skill ends after design artifacts. The page
  cannot open the report until the indent is fixed, and the readers do
  not exist yet. Running now would not be the designed suite.
- **Alternatives considered**: Drive the live report ad hoc during
  planning (no page readers, and the skill stops at planning).

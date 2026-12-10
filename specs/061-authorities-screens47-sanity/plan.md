# Implementation Plan: Authorities Status Screens 4–7 YAML Sanity

**Branch**: `054-authorities-screen2-sanity` (git checkout stays; spec directory `061-authorities-screens47-sanity`) | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/061-authorities-screens47-sanity/spec.md`

**Remediation input** (run `result/runs/20261208_113256`, command
`pytest tests/sanity/authorities_status_dashboard -m sanity -v`): Screens 1–4
passed. Screens 5–7 failed in the readers below. This plan pass specifies
those three reader fixes. It does not switch the git checkout and it does
not edit `core/`.

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/060-authorities-screen3-sanity`.
That slice is the authorities Screen 3 test and already has a plan. This
command's input is Screens 4–7
(`dashboard.screen_4_protection_and_activation` through
`dashboard.screen_7_educational_institutions`), so planning created
`specs/061-authorities-screens47-sanity/` and repointed `feature.json` here.
Specs 054 and 056–060 are not edited. Planning does not switch the git checkout.

## Summary

Add YAML-driven sanity coverage for Screens 4, 5, 6, and 7 on the existing
authorities page. The four golden blocks already exist in
`data/reshuyot/db_sanity.yaml`. Screen 1–3 readers stay as they are. The new
path is one schema walker, not four copies of the Screen 3 test.

`AuthoritiesStatusPage` already opens הערכת מצב רשויות, already clicks a page
by title (`_page_nav_labels` / `_click_page_nav`), already selects a date
(`_select_date`), already composes `Slicer`, and already opens Show as a table
(`extract_visual_as_table` / `_open_show_as_table`, pattern
`הצג\s*כ?\s*טבלה`). `VisualTable.read_rows` matches only `הצג כטבלה` and
`Show as a table`, so Screens 4–7 do not call it. Layer 2 `KPI` already reads
a card by a caller-supplied title and already returns a gauge scale. The
domain page passes titles taken from the YAML keys. `core/` is not edited.

New page methods:

- `open_screen_by_title(title)` and thin `open_screen_4` … `open_screen_7`
- `apply_block_filters(block)` for `date` then `filters`, skipping `null`
- `read_block_metrics(block)` and thin `read_screen_4_metrics` …
  `read_screen_7_metrics`
- `wait_for_block_idle()` after navigation and after each selection

One helper in the authorities sanity package loads a single block and walks
it. `test_screen4_sanity.py` … `test_screen7_sanity.py` only name their block
and call that helper. The coverage catalog gains four tables in the Screen
1–3 shape.

`title`, nested `title`, `tab_name`, `active_tab`, `screen_number`,
`view_mode`, and visual `type` locate or dispatch. They are not data fields.
The string `X` means the UI node is present and non-empty. A golden `null`
filter is skipped. A golden `null` data cell is not compared and is not
written back. Empty, `NaN`, and `Error` fail when the golden value is real,
and they do not edit the file.

Screens 1–4 are green. Their tests, golden blocks, and current reader
results stay. The next implementation pass edits only the three readers
that failed:

1. **Screen 5 summary column.**
   `dashboard.screen_5_tasks_and_targets.show_as_table_summary.סך_הכל` is
   `ui=''` against golden `0`. The other summary fields on that Show-as-a-table
   export matched, including a real `0` in another column. `_align_record`
   writes `""` when no header folds to the golden key. The matrix summary
   header is read from the full painted text (every line, `title`, and
   `aria-label`), format characters are removed, and whitespace folds to
   `_`. Columns outside the first viewport merge by `aria-colindex` into
   one summary record, including a totals row that has no `רשות`. The
   header text is not a constant. Golden `0` stays. A remaining empty
   read fails and is not written into the YAML.

2. **Screen 6 role header.** `roles: card for '<first role>' was not visible`.
   `_mark_role_card` accepts only an element whose full `innerText` or
   `aria-label` equals the role, so the card header is missed. The match
   is the header's own normalized label, equal to the YAML `role`. A
   longer header that only contains that role is a different card.
   `summary` and `municipalities`, including `התייצב`, are read inside
   the matched card. The role string is not a Python constant.

3. **Screen 7 donut.** The screen opens (its date and title are on the
   page). `educational_institutions` is a `donut`. `סך_הכל` (golden `12`)
   is a measure inside it, painted as the total callout, and the visual
   title is the container heading. `_blob_for_schema` treats the first
   Hebrew leaf as a visual title and searches for `סך הכל`. The donut
   resolver locates the visual by that heading and parent context, reads
   `סך_הכל`, `אחוז_פתיחה`, and `פירוט` from inside it, then the existing
   walk continues to the tables and bottom tabs. Screen 4 donuts keep the
   Hebrew-key title path.

## Technical Context

**Language/Version**: Python 3.11+. Golden files are PyYAML. The page is the existing Playwright page object.

**Primary Dependencies**: `pytest`, `PyYAML`, Playwright through the existing `authorities_status_dashboard` fixture (`bind_dashboard`). Layer 2 `Slicer` for a non-null filter whose accessible name is the YAML key with `_` turned into a space. Existing `_select_date` for the `date` key. Existing `extract_visual_as_table` for `הצג טבלה`. Layer 2 `KPI.card`, `KPI.scale`, and `KPI.number` when the visual is a card or gauge; the title argument is the YAML key, not a constant in `core/`. Existing `collect_virtualized_rows` when a native grid is virtualized. No new package. No SQL client.

**Storage**: `data/reshuyot/db_sanity.yaml`, blocks `screen_4_protection_and_activation`, `screen_5_tasks_and_targets`, `screen_6_yaklar_attendance`, and `screen_7_educational_institutions`. The page does not load the file. Sibling blocks `screen_1_national_status`, `screen_2_service_targets`, and `screen_3_reference_yaklar` stay byte-stable.

**Testing**:

- Gate for this pass, and only these files:
  - `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`
- Marker `sanity`. Verbosity `-v` matches `pytest.ini` `addopts`.
- Screens 1–4 are already green and are not part of this gate. Screen 3 is re-run only when `extract_visual_as_table` or `_open_show_as_table` changes its default result. This pass does not change those methods, and it does not change `_read_screen3_visible`.
- Fleet smoke is not a gate: Layer 0, Layer 2, and the fleet page are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing sanity fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML `data/reshuyot/`. Sanity tests `tests/sanity/authorities_status_dashboard/`.

**Performance Goals**: N/A. Each file opens the catalog once, navigates once, applies the declared date and non-null filters, and reads the sections that block contains. Tab sections add one selection per tab the YAML lists. No new waits.

**Constraints**:

- `title` is an argument to `open_screen_by_title`. The walk skips every key named `title`. The page does not assert it and does not embed the four titles as constants.
- Apply `date` when the key is present, then `filters` in YAML key order. Skip a filter whose value is `null`. A string is one selection. A list is one selection per item. A later call does not clear the earlier label.
- Filter accessible name = YAML key with `_` replaced by a space (`בחירת_מחוז` → `בחירת מחוז`). Do not route these keys through `_role_name`. That map stays `date`, `district`, `sub_district` for Screens 1–3. The `date` key still uses `_select_date`.
- `view_mode` whose text matches the existing show-table pattern, the key `show_as_table_summary`, and a `table_data` visual that is not already a grid all use `extract_visual_as_table(..., prefer_native=False)` so the context menu runs. `VisualTable.read_rows` is not used.
- Header whitespace folds to a single `_`. For `show_as_table_summary`, the fold uses every painted header line plus `title` and `aria-label`, after bidi marks and Unicode format characters are removed. Cell text joins every visible line, the Screen 3 rule. `_read_plain_grid` keeps `split("\n")[0]` for Screen 2. `_read_screen3_visible` stays the Screen 3 reader.
- A Show-as-a-table summary merges horizontal viewports by `aria-colindex` so the matrix summary column stays on the same record as the columns that already matched. `_align_record` still copies a folded header onto the golden key and still returns `""` only when that header is absent after the full-width read. That empty string is a failure against a numeric golden value. It is not a YAML update.
- A role card matches when the header's own normalized label equals the YAML `role`. Normalization is the existing plain fold. Substring and `split(role)` are not a match, so a longer title that merely contains the role stays a different card. `summary` and `municipalities`, including `התייצב`, are read inside that card.
- A donut whose YAML key is Hebrew still uses that key as the visual title (Screen 4). A donut whose key is not Hebrew is located by the visual container's heading. Measure leaves are parsed inside that visual: the totals leaf from the total callout when the spaced key is not itself a caption, the percent leaf from the percent caption, and the breakdown mapping from each nested leaf's caption. The first Hebrew leaf is not a page-wide title search.
- Row identity is the tuple of identity keys present on the golden row: `רשות`, `פער`, `אזור_הנחייה`, `role`, `name`, `date`, `English_Date`, `מחוז`, `סיבות_לפערי_פתיחה`, plus `תפקיד_נוסף` when that key is present. `total` and a summary field `סך_הכל` are totals.
- A golden string `X` requires a non-empty UI value other than `NaN` or `Error`. It does not require the literal `X`.
- No `sleep`, `wait_for_timeout`, or `networkidle`.
- No hardcoded date, filter value, municipality name, role name, column header, tab name, visual title, or expected number in the page or the tests.
- Golden edits are in-place, UTF-8, one key per line, limited to the Screen 5, 6, or 7 block under test, and only after a corrected read shows the live export omitted the field. A different real number is a failure, not a rewrite. `NaN`, `Error`, an empty string against a real number, or a broken layout where rows are expected stop the slice. Screen 5 `סך_הכל: 0` is not replaced with `""`.
- Do not switch git branches. Do not edit `core/`, root `conftest.py`, Screen 1–4 tests, the Screen 4 golden block, or specs 054 and 056–060. Screen 4's Hebrew-key donut path, Screen 4 summaries, and `_read_screen3_visible` keep their current results.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT | Three reader fixes only: Screen 5 summary header fold and horizontal column merge; Screen 6 exact role-header match; Screen 7 donut container lookup. Screen 4's Hebrew-key donut path and Screens 1–3 public methods stay. |
| `tests/sanity/authorities_status_dashboard/yaml_screen.py` | NEW | Load one block, apply, read, recursive compare, `X` and `null` rules. |
| `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py` | NEW | Block `screen_4_protection_and_activation` only. |
| `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py` | NEW | Block `screen_5_tasks_and_targets` only. |
| `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py` | NEW | Block `screen_6_yaklar_attendance` only. |
| `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` | NEW | Block `screen_7_educational_institutions` only. |
| `docs/COVERAGE_CATALOG.md` | EDIT | Four tables beside Screen 3, same columns. Existing rows stay. |
| `data/reshuyot/db_sanity.yaml` | NO EDIT for these three failures | Empty UI, `NaN`, `Error`, or a different real number does not replace a golden value. Screen 1–4 blocks stay. |
| `tests/sanity/authorities_status_dashboard/conftest.py` | NONE | Existing `authorities_status_dashboard` fixture. |
| `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` | NONE | |
| `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` | NONE | |
| `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` | NONE | |
| `core/` | NONE | `KPI` and `Slicer` are composed. `VisualTable` stays limited to `הצג כטבלה`. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `AuthoritiesStatusPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. Navigation reuses `_click_page_nav` / `_page_nav_labels`. Date reuses `_select_date`. A non-null filter composes `Slicer` with a role name derived from the YAML key. Show as a table stays on the domain helper that already accepts `הצג טבלה`.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. Screen titles, filter labels, KPI titles, tab names, and Hebrew menu labels stay on `pages/authorities_status/page.py` and in `data/reshuyot/db_sanity.yaml`. The page receives them as arguments from the test, which loaded the YAML. `core/` is not edited and does not load the file. Root `conftest.py` does not import the page. `KPI` and `Slicer` receive opaque strings.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. New methods are additive. Screen 1–4 public results and their tests stay. `_role_name`, `_read_plain_grid`, and `_read_screen3_visible` keep their current results. Fleet smoke is not the gate because Layer 0, Layer 2, and the fleet page are not edited. A change to `extract_visual_as_table`'s default result would re-run Screen 3; this design does not require that change.
- **Page object discipline (IV)**: PASS. Tests call `open_screen_N`, `apply_block_filters`, `wait_for_block_idle`, and `read_screen_N_metrics`. Locators stay on the page. The shared helper asserts; it does not locate.
- **Warehouse as source of truth (V)**: PASS for this slice. The work is the existing authorities sanity contract: UI versus `data/reshuyot/db_sanity.yaml`. No business SQL is added to Layer 0 or to a new client. A later warehouse slice is out of scope.
- **Observability (VI)**: PASS. Each thin test is a normal pytest sanity test. The shared helper wraps the same `validation_step` stages Screen 3 uses (open, apply, idle, read, compare). CSV, screenshot, and trace hooks on the shared session stay. Failure text stays `<yaml path>: ui=... golden=...`. `--reportportal` stays opt-in in `pytest.ini`. Each test docstring keeps the Objective / Preconditions / Test Steps / Expected Result shape.
- **Extract shared behavior only (VII)**: PASS. The walker lives on the domain page because the sections are this report's tables, tabs, and role cards. `tests/helpers/` does not gain an authorities module. The assertion helper lives next to the four tests. `KPI` and `Slicer` are composed. `VisualTable` is left unchanged because widening its menu tuple would be a Layer 2 edit this screen does not need.

**Post-design re-check**: PASS. The three reader fixes stay on `pages/authorities_status/page.py`. They add no `core/` surface, no Screen 1–4 test edit, no Screen 4 golden edit, no SQL client, and no branch switch. Screen 4 donuts still resolve a Hebrew key as the visual title. Screen 3 still reads its export through `_read_screen3_visible`. Show as a table still uses `extract_visual_as_table` / `_open_show_as_table` and still returns through `חזרה לדוח`. A golden numeric field that reads empty, `NaN`, `Error`, or a different real number stays a failure and stays in the file.

## Project Structure

### Documentation (this feature)

```text
specs/061-authorities-screens47-sanity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── authorities-screens47-sanity.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT: Screen 5 summary header fold + aria-colindex merge,
  #       Screen 6 exact role-header match,
  #       Screen 7 donut container lookup for a non-Hebrew key
tests/sanity/authorities_status_dashboard/yaml_screen.py
  # NEW: assert_screen_matches_golden
tests/sanity/authorities_status_dashboard/test_screen4_sanity.py
tests/sanity/authorities_status_dashboard/test_screen5_sanity.py
tests/sanity/authorities_status_dashboard/test_screen6_sanity.py
tests/sanity/authorities_status_dashboard/test_screen7_sanity.py
docs/COVERAGE_CATALOG.md
  # EDIT: four tables under the authorities sanity section
data/reshuyot/db_sanity.yaml
  # NO EDIT for the three current failures (empty / NaN / Error / a different number)
core/                               # NOT touched
```

**Structure Decision**: Keep one authorities assertion helper and four thin
tests so each screen still runs alone. Keep the schema walker on
`AuthoritiesStatusPage`. Leave `VisualTable`, `KPI`, `Slicer`, and the
Screen 1–3 modules alone.

## Complexity Tracking

No constitution violations require justification.

The walker is one domain method because the four blocks share a shape and
the user required a generic reader. It does not move report labels into
`core/` or `tests/helpers/`. The show-as-a-table path stays on the domain
helper because `VisualTable.read_rows` does not offer `הצג טבלה`.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — why this slice is 061, how dispatch follows YAML shape, and the three reader decisions for the Screen 5 summary column, the Screen 6 card header, and the Screen 7 donut.
- [data-model.md](./data-model.md) — the four loaded blocks and the dict `read_block_metrics()` returns.
- [contracts/authorities-screens47-sanity.md](./contracts/authorities-screens47-sanity.md) — page methods, the walk, anchors, and the golden-edit rule.
- [quickstart.md](./quickstart.md) — files to touch and the four pytest commands.

# Phase 0 Research: Authorities Status Screens 4–7 YAML Sanity

Run `result/runs/20261208_113256` left Screens 1–4 green and failed Screens 5–7
in the readers below. No item is left as NEEDS CLARIFICATION.

## Decision: Screen 5 folds the full matrix summary header and merges columns by index

- **Decision**: `show_as_table_summary` builds one record per export row. Each header is the longest of the full `innerText` (every line), `title`, and `aria-label`, with bidi marks and Unicode format characters removed, then whitespace folded to `_`. Cells are stored by `aria-colindex` and merged across horizontal scroll positions, including a totals row that has no `רשות`. `_align_record` copies a folded header onto the golden key. This read lives on the block summary path (`_read_wide_menu_rows` / `_read_summary_record`). `_read_screen3_visible` stays the Screen 3 reader.
- **Rationale**: `dashboard.screen_5_tasks_and_targets.show_as_table_summary.סך_הכל` failed as `ui=''` against golden `0`. The other summary fields on that export matched, including a real `0` in another column, so the menu opened and the row was aligned. `_align_record` writes `""` when no header folds to the golden key. `_read_screen3_visible(..., matrix=True)` folds only the first line of `columnheader` `innerText`. `_read_wide_menu_rows` merges slices by `רשות` or by the join of the cells currently visible, so the matrix summary column, once it sits outside the first viewport or its header is wrapped or contains a format character, never lands on the same record. Addressing by `aria-colindex` and folding the full header text maps that column through the same fold as every other header. The header string stays in the export. Golden `0` stays in the YAML. An empty value after the full-width read is still a failure.
- **Alternatives considered**: Hardcode the totals header in the page (forbidden). Replace golden `0` with `""` (writes a reader failure over a real number). Change `_read_screen3_visible` or `_fold_header` for every caller (Screen 3's summary already matches `סך_הכל: 100` on that path). Treat the first matching scroll slice as complete (drops the column that appears only after the horizontal scroll).

## Decision: Screen 6 matches the card header's own label to the YAML role

- **Decision**: For each `roles` item, find the heading whose own normalized label equals that item's `role`. Normalization is the existing plain fold (bidi removed, whitespace collapsed, quote marks folded). The heading's own label is its full text, or its `aria-label` or `title` when that is the heading. A descendant whose text is only the trailing word is not a header when the heading ancestor's full label is a different string. The climb counts exact heading matches, then `summary` and `municipalities`, including `התייצב`, are read inside that container. The role string is the YAML value passed into the reader.
- **Rationale**: `_mark_role_card` walks the document and keeps the first node whose full `innerText` or `aria-label` equals the role. The first card failed that equality, so the reader raised `roles: card for '<role>' was not visible` before it could read `summary` or `התייצב`. The next card's title contains the shorter role as a suffix. `split(role)` and a substring test count that suffix and would attach the shorter role to the longer card. Exact equality of the heading's own label accepts the short header and rejects the longer one. No role literal is added to the page or the tests.
- **Alternatives considered**: Keep full-element `innerText` equality (misses a header whose text also contains the card's counts). Match with `includes` or `split(role)` (the longer title collides with the shorter role). Hardcode the first role (forbidden). Skip the card and edit the YAML (the card is on the page; the locator is wrong).

## Decision: Screen 7 locates the donut by its visual heading, then reads the measures inside it

- **Decision**: When `type` is `donut` and the YAML key is a Hebrew visual title, the existing title lookup stays (Screen 4). When the key is not Hebrew, the resolver does not search the page for the first Hebrew leaf. It chooses the visual container on the already-open page whose heading is the container title and whose body contains the mapping's measure labels. Inside that visual, a leaf whose spaced key is a caption supplies the adjacent number. The top-level numeric leaf that is not a percent and not inside the breakdown takes the donut's total callout when that spaced key is not itself a caption. The percent leaf takes the percent caption. The breakdown mapping takes each nested leaf's caption. `read_block_metrics` then continues with the following keys, including the tables and `bottom_tabs_section`.
- **Rationale**: Screen 7 opened on its date and title. `educational_institutions` is a `donut`. Its first Hebrew leaf is `סך_הכל`, and `_blob_for_schema` calls `_visual_blob` on the spaced form `סך הכל`. That string is a measure, painted in the total callout together with the number and the visual's subject, and the visual's title is the container heading. The search raises `'סך הכל' was not visible` and never reaches the tables or the bottom tabs. Screen 4 donuts are keyed by Hebrew titles and already pass, so that branch stays. The callout number is whatever the visual paints. It is not a constant, and golden `12` is not rewritten from an empty read.
- **Alternatives considered**: Search the whole page for the first Hebrew leaf (the current failure). Add the visual title as a Python constant (forbidden). Put the expected total into the page (forbidden). Change Screen 4's Hebrew-key path in the same edit (Screens 1–4 are green). Stop the walk at the donut (the block still requires the compliance table, the daily trend, and the bottom tabs).

## Decision: New spec directory `061-authorities-screens47-sanity`

- **Decision**: Plan this request in `specs/061-authorities-screens47-sanity`. Repoint `.specify/feature.json`. Leave the git checkout on `054-authorities-screen2-sanity`.
- **Rationale**: Setup resolved the pinned feature to `specs/060-authorities-screen3-sanity`. That spec is the Screen 3 sanity test. Its plan and tasks already exist. This command asks for Screens 4–7 against four different golden blocks. Overwriting 060 would erase a different slice. The same repoint was used when 060 was planned on top of 059.
- **Alternatives considered**: Fill 060's existing plan (contradicts its spec and its Screen 3 scope). Implement on the 054 Screen 2 spec (wrong blocks and a closed slice).

## Decision: Tests sit beside Screens 1–3

- **Decision**: `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py` through `test_screen7_sanity.py`. Commands use `-m sanity -v`.
- **Rationale**: `test_screen1_sanity.py`, `test_screen2_sanity.py`, and `test_screen3_sanity.py` already live in that directory and use the `authorities_status_dashboard` fixture. `pytest.ini` `addopts` already passes `-v`, and the Screen 3 quickstart still repeats `-v` and `-m sanity`. The example path `tests/test_screen4_sanity.py` does not match the suite. Putting the files at the repository `tests/` root would leave the authorities fixture and the coverage catalog section.
- **Alternatives considered**: `tests/test_screen4_sanity.py` as written in the short example (breaks the suite layout). One module with four tests (still runnable, but a file-level pytest path could not run one screen without `-k`).

## Decision: One suite-local assertion helper

- **Decision**: `tests/sanity/authorities_status_dashboard/yaml_screen.py` exposes `assert_screen_matches_golden(page, block_name)`. Each screen file passes its block name and calls `open_screen_N` / `read_screen_N_metrics`.
- **Rationale**: Screens 1–3 each copy the tree walk. This request asks for one generic assertion and forbids editing those three files. `tests/helpers/` is limited by the constitution to the parity engine and the dashboard opener. A domain walk next to the four tests stays inside the suite.
- **Alternatives considered**: Copy the Screen 3 walk into four files (rejects the generic requirement). Put the walk in `tests/helpers/` (constitution VII). Put assertions on the page object (locators and compares would mix; Screen 3 keeps compares in the test).

## Decision: Show as a table uses `extract_visual_as_table`

- **Decision**: `show_as_table_summary`, a block `view_mode` that matches `הצג טבלה`, and a `table_data` visual that is not already a grid call `extract_visual_as_table(..., prefer_native=False)`.
- **Rationale**: `_show_table_pattern` is `הצג\s*כ?\s*טבלה|Show as a table`, so `_open_show_as_table` clicks `הצג טבלה` (no כ) and `הצג כטבלה`. `_back_to_report` then waits until `חזרה לדוח` is gone. `core/components/visual_table.py` sets `_SHOW_TABLE` to `("הצג כטבלה", "Show as a table")` only. Screen 5's `view_mode` is the form without כ. Screen 7 bottom tabs are called out the same way. `prefer_native=True` returns an on-screen grid and never opens the menu. A native grid whose folded headers already cover the golden columns is read in place, which is how Screen 3 reads `table_data`. The fallback, when that grid is absent, is the same menu helper, not `VisualTable.read_rows`.
- **Alternatives considered**: Call `VisualTable.read_rows` (misses `הצג טבלה`). Edit `core/components/visual_table.py` (Layer 2 change this request leaves alone). Hardcode "Screen 5" and "Screen 7" as the only menu callers (rejects the generic rule; the YAML `view_mode` and the missing-grid fallback cover both).

## Decision: Locator keys are not data

- **Decision**: The walk does not compare `title` (top-level or nested), `tab_name`, `active_tab`, `screen_number`, `view_mode`, or a mapping's `type`. `active_tab` and `tab_name` are clicked. `view_mode` and `type` select a reader. `screen_number` is file metadata. `available_tabs`, `secondary_tab`, and `secondary_time_range` confirm the named control is visible.
- **Rationale**: Screen 2 and Screen 3 already skip `title`. Screen 4's `screen_number: 4` is not painted as a metric. Donut and gauge mappings include `type: donut` or `type: gauge` so the reader knows which fields to parse; echoing `type` back from the UI would assert the hint against itself. Screen 7's `secondary_tab` has no rows in the YAML, so inventing a table would assert data the block does not contain.
- **Alternatives considered**: Assert `title` against a heading (the request forbids it). Assert `type` equals `donut` (hardcodes a dispatch hint as a UI value). Drop `secondary_tab` from the read (the block lists it; the control must exist).

## Decision: Filters skip `null` and name themselves from the key

- **Decision**: `apply_block_filters` reads `date` then `filters`. `null` skips both the selection and the compare. A string selects once. A list selects each item without clearing the previous item. The slicer accessible name is the key with `_` replaced by a space. `date` uses `_select_date`.
- **Rationale**: Screen 4's filters are all `null` and it has no `date`. Screen 5's only selected filter is the list `בחירת_משימות_מתוך_יעדים`. Screen 6 selects `בחירת_מחוז` and a date. Screen 7 selects `מדיניות_התגוננות` and a date. `_role_name` only knows `date`, `district`, and `sub_district` and raises `KeyError` for these Hebrew keys. Screens 1–3 call `_role_name`; changing that map is unnecessary and risks their tests. Underscore-to-space reproduces the names already in `_FILTER_ROLES` (`בחירת_מחוז` → `בחירת מחוז`) and extends to `מדיניות_התגוננות`, `בחירת_רשות`, `בחירת_מגזר`, `בחירת_אזור_הנחייה`, and `בחירת_משימות_מתוך_יעדים` without a second table.
- **Alternatives considered**: Extend `_FILTER_ROLES` with every new key (a hardcoded catalog the request forbids, and a shared tuple Screens 1–3 also read). Translate Hebrew keys to `district` / `sub_district` (drops filters that have no English id, and hardcodes the mapping). Apply `null` as an empty selection (clears a slicer the golden file left unset).

## Decision: Dispatch follows shape, then the keys inside the node

- **Decision**: `read_block_metrics(block)` returns one dict. For each key it does not treat as a locator:
  - `date`: the selected date label, when the key exists.
  - `filters`: selected labels for keys whose golden value is not `null`. A list is returned as a list.
  - a list of strings: those visible labels.
  - a list of mappings that contain `role`: one card whose own header equals that `role`, then `summary` and `municipalities` from inside the card.
  - a list of other mappings: table rows.
  - a mapping with `type: donut`: `status`, `count`, `percentage`, a totals leaf, a percent leaf, and any nested breakdown. A Hebrew key scopes the visual. A non-Hebrew key scopes the visual container's heading, and the leaves are read inside it.
  - a mapping with `type: gauge`: `min`, `value`, `max` from `KPI.scale`, renamed from `minimum` / `maximum`.
  - a mapping with `type: card`: `value` from `KPI.number` or the scoped visual.
  - a mapping with `table_data`: section read. Nested `title` only locates it. `total`, when present, is a sibling mapping.
  - a mapping with `tab_name` or `available_tabs`: select each tab, apply `time_range_filter` when it is a non-null string, then read that tab's `table_data` and `total`.
  - `show_as_table_summary`: one mapping from the menu export, including `סך_הכל` when the golden mapping has it.
  - any other mapping: a summary. Each leaf is read by the label formed from its key.
- **Rationale**: The four blocks do not share one section list. Screen 4 has `summary`, `kpis`, and `optimal_protection`. Screen 5 has `table_data` and `show_as_table_summary`. Screen 6 has `roles`. Screen 7 has `summary`, `educational_institutions`, `pikud_haoref_compliance`, `daily_trend_summary`, and `bottom_tabs_section`. A `type` hint is present on donuts, gauges, and cards. Role cards are the list whose objects contain `role`. Tab sections are the mappings that contain `tab_name`. Hardcoding those section names as the only readable keys would miss a key added to the YAML later and would violate the generic rule. The reader still only reads keys the block actually contains.
- **Alternatives considered**: Four `read_screen_N_metrics` bodies with copied section lists (the thin wrappers would not be thin). A Python whitelist of Hebrew KPI titles (forbidden).

## Decision: Row identity is the tuple of identity keys on that row

- **Decision**: Identity keys, in order, are `רשות`, `פער`, `אזור_הנחייה`, `role`, `name`, `date`, `English_Date`, `מחוז`, `סיבות_לפערי_פתיחה`. Every one of those keys that the golden row contains is part of the match key. `תפקיד_נוסף` is included when the row has it. `total` is compared as a mapping and is not indexed by `רשות`. Inside `show_as_table_summary`, `סך_הכל` is a field of that mapping.
- **Rationale**: Screen 5 and most Screen 7 rows match on `רשות` alone. Gap rows match on `פער`. Daily-trend rows contain both `אזור_הנחייה` and `רשות`. Institution-analysis rows contain both `סיבות_לפערי_פתיחה` and `רשות`. Under role `אחר`, three rows share `רשות: עכו` and differ by `תפקיד_נוסף`. A single-key rule collides those three rows. Screen 3's helper only learned `רשות` and must not be edited; the new helper owns the tuple. Extra UI rows stay ignored, matching Screens 1–3. A missing golden row fails.
- **Alternatives considered**: Match by position (breaks when the UI has extra rows). Match only the first identity key (collides `עכו` under `אחר`, and collides a two-key institution row with another row of the same authority). Edit Screen 3's `_row_identity` (forbidden file).

## Decision: `X` is presence; `null` is not a write-back

- **Decision**: Expected string `X` passes when the plain UI text is non-empty and is not `NaN` or `Error`. Expected `null` on a filter is skipped. Expected `null` on a data cell is not compared. The test never writes the UI into the YAML. A real golden number or sentence that comes back empty, `NaN`, or `Error` fails and does not change the file.
- **Rationale**: The request treats `X` as masked or pending. None of the four blocks currently store `X`; the rule still belongs on the shared compare so a later masked cell does not require a Screen 3-style copy. Screen 7 alert rows store `null` on `סהכ_מוסדות_חינוך_סגורים_ופתוחים_חלקית`. Comparing that `null` to a live number would fail a cell the golden file left unset, and the forbidden fix would be to paste the UI into the file. Skipping `null` avoids that write. A real mismatch (the UI number differs from a real golden number) stays a failure so valid golden values are not overwritten.
- **Alternatives considered**: Require the UI to show the letter `X` (rejects the masked-value rule). Treat data `null` as "must be empty" (a populated cell fails and invites an automatic golden edit). Auto-update the YAML from the UI after a failure (the request forbids writing empty or error reads over valid values).

## Decision: Cards and gauges compose `KPI`; donuts and role cards stay scoped on the page

- **Decision**: Gauge mappings call `KPI.scale(title)` and rename `minimum`/`maximum` to the YAML keys `min`/`max`. Card mappings call `KPI.number(title)` for `value`. A donut whose key is Hebrew is parsed from the visual titled by that key. A donut whose key is not Hebrew is parsed from the visual container located in the decision above. Role summary counts are parsed inside the card whose own header equals `role`, because the same summary labels repeat on every card. `התייצב` is true for a check indicator and false for a cross indicator inside that municipality row.
- **Rationale**: `core/components/kpi.py` already finds a card by a caller-supplied title and already parses gauge minimum, value, and maximum. Putting the Hebrew titles into `KPI` would violate zero domain leakage. A donut is not the gauge scale shape. Screen 4's Hebrew keys are the visual titles. Screen 7's English key is not, and its first Hebrew leaf is a measure. Role cards repeat the same summary labels, so a page-wide search would attach one card's count to every role, and a substring match would attach a short role to a longer title.
- **Alternatives considered**: New Layer 2 donut type (core edit, and the field names are this report's YAML). Hardcode the nine Screen 6 role titles (forbidden). Read check/cross by a fixed icon file name (brittle; the accessible check vs cross mark is enough and is not a golden value).

## Decision: Cell text keeps every line

- **Decision**: The new table reader joins every visible line of a cell after bidi stripping. Header keys fold internal whitespace to `_`. `_read_plain_grid` is not given a new default.
- **Rationale**: Screen 3 already does this for `התייחסות_יקלר` because `_read_plain_grid` keeps `split("\n")[0]`. Screen 5's narrative target and Screen 6's `תפקיד_נוסף` can wrap. Changing `_read_plain_grid` would change Screen 2. The new reader is a new method, so Screen 2 and Screen 3 keep their current functions. A truncated Hebrew value is fixed in the new reader before any golden edit.
- **Alternatives considered**: Reuse `_read_plain_grid` unchanged (drops wrapped Hebrew). Change its default (breaks Screen 2's contract).

## Decision: Golden edits stay inside the block that was just read

- **Decision**: Implementation may edit `data/reshuyot/db_sanity.yaml` only inside `screen_4_protection_and_activation`, `screen_5_tasks_and_targets`, `screen_6_yaklar_attendance`, or `screen_7_educational_institutions`, and only to drop a field the corrected export does not contain. Screen 1–3 blocks stay byte-stable.
- **Rationale**: The request says to fix the reader when it drops, shifts, or truncates visible text, and to touch the golden file only when the live UI or export genuinely omits the field. Screen 6's summary counts and municipality booleans are both golden data. The compare checks each against the UI. It does not reconcile a summary count with the booleans, and it does not "correct" either side during planning.
- **Alternatives considered**: Refresh all four blocks from the first UI read (would overwrite valid values, including with a bad read). Leave a known omitted column in the file and xfail it (hides a real hole the request wants removed only after the reader is correct).

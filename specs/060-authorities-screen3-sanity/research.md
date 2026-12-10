# Phase 0 Research: Authorities Status Screen 3 YAML Sanity

## Decision: New spec directory `060-authorities-screen3-sanity`

- **Decision**: Plan this request in `specs/060-authorities-screen3-sanity`. Repoint `.specify/feature.json`. Leave the git checkout on `054-authorities-screen2-sanity`.
- **Rationale**: Setup resolved the pinned feature to `specs/059-screen3-golden-blocks`. That spec's FR-003 forbids adding an authorities Screen 3 test or `read_screen_3_metrics`. Its plan records an empty Screen 3 diff and a stop. This command asks for that test against `dashboard.screen_3_reference_yaklar`, which is now present in `data/reshuyot/db_sanity.yaml` (title, date, `table_data`, `show_as_table_summary`). Overwriting 059 would erase a different slice. The same repoint was used when 059 was planned on top of 058.
- **Alternatives considered**: Fill 059's existing plan (contradicts its spec). Implement on the 054 Screen 2 spec (wrong block and a closed slice).

## Decision: Show as a table uses `extract_visual_as_table`

- **Decision**: `read_screen_3_metrics` calls `extract_visual_as_table(..., prefer_native=False)` for `show_as_table_summary`.
- **Rationale**: `_show_table_pattern` is `הצג\s*כ?\s*טבלה|Show as a table`, so `_open_show_as_table` clicks `הצג טבלה` (no כ) and `הצג כטבלה`. `_back_to_report` then waits until `חזרה לדוח` is gone. `core/components/visual_table.py` sets `_SHOW_TABLE` to `("הצג כטבלה", "Show as a table")` only. Screen 3's menu uses the form without כ. `prefer_native=True` returns an on-screen grid and never opens the menu; the summary path needs the menu. `table_data` is the visible main grid and does not need that menu.
- **Alternatives considered**: Call `VisualTable.read_rows` (misses `הצג טבלה`). Edit `core/components/visual_table.py` to add the label (Layer 2 change the constitution and this request both leave alone). Read the summary from the native main table (that mapping is `table_data`, and the golden summary is a different flat mapping).

## Decision: `title` opens the page and is skipped by the walk

- **Decision**: The test passes `expected["title"]` to `open_screen_3`. `screen_3_section_visible("title")` is false. The walk also skips `title` before the visibility check. `read_screen_3_metrics` does not return `title`.
- **Rationale**: Screen 2 stores the argument on the page, clicks `_page_nav_labels` through `_click_page_nav`, and `screen_2_section_visible("title")` falls through to false, so the walk never asserts `title`. Screen 3 uses the same navigation helpers and the same skip. Quote variants stay in `_quote_spellings`, so `יקל"ר` matches gershayim without a second hardcoded title.
- **Alternatives considered**: Assert the golden title against a heading (the request forbids treating `title` as a data field). Hardcode `התייחסויות יקל"ר` on the page (the title must come from the block).

## Decision: `רשות` is recognized only in the new test

- **Decision**: `test_screen3_sanity.py` copies the Screen 2 tree walk and extends `_row_identity` to `name`, then `date`, then `English_Date`, then `מחוז`, then `רשות`, else `title`.
- **Rationale**: `_row_identity` in `test_screen2_sanity.py` stops at `מחוז` and then returns `title`. The Screen 3 golden row's first key is `רשות`. Putting `רשות` in the Screen 2 module would edit a test this slice must leave alone. There is no shared helper under `tests/helpers/`. The page may find the main grid by a `רשות` header, the same way `_read_table_data` finds `מחוז`. That is an identity key, not a value whitelist.
- **Alternatives considered**: Edit Screen 2's helper and re-run Screen 2 (forbidden file). Match rows by position (breaks when the UI has extra rows; Screen 2 ignores extra rows and matches by key).

## Decision: Screen 3 joins cell lines; Screen 2 stays first-line

- **Decision**: The Screen 3 table reader joins every visible line of a cell with a single space after `_plain`. Header keys fold internal whitespace to `_`. `_read_plain_grid` continues to store `split("\n")[0]` unless a new parameter defaults to that behavior.
- **Rationale**: `_read_plain_grid` (around the header and cell loops) keeps only the first line. `התייחסות_יקלר` is a narrative sentence that wraps in Power BI. Using the shared reader unchanged would truncate it. Changing the default would change Screen 2 district cells and force a Screen 2 golden edit, which is forbidden. Folding spaces to `_` maps a painted header such as `ציון סופי` onto the golden key `ציון_סופי` without listing columns. A header that is already underscored is unchanged.
- **Alternatives considered**: Update the golden narrative to the first line (hides truncation). Hardcode the four Screen 3 column names (forbidden). Change `_read_plain_grid` for every caller (changes Screen 2).

## Decision: Summary is one folded row from the export

- **Decision**: `show_as_table_summary` is one dict. After header folding, a one-row export is that row. A multi-row export uses the row that has no `רשות` value when other rows have it. The host is the Screen 3 visual that is not the authority grid already read as `table_data`. The method always returns through `חזרה לדוח`.
- **Rationale**: The golden summary is a mapping (`ציון_סופי`, `סך_הכל` in the current file), not a list of authority rows. `extract_visual_as_table` returns `list[dict]`. Reducing to the non-identity row keeps the totals line when the export includes the main rows, and keeps a one-row card export as the summary. Column names still come from the headers.
- **Alternatives considered**: Return the raw list and change the golden into a list (rewrites a block the file already shaped as a mapping). Pick a row by the literal `סך הכל` (hardcodes a label). Copy `table_data[0]` into the summary (drops `סך_הכל` and keeps authority columns the summary does not have).

## Decision: Filters are applied only when declared

- **Decision**: The test applies `date` when the key is present and non-empty, then each `filters` entry. The current file has `date: "10/06/2026"` and no `filters`. `read_screen_3_metrics` still returns `filters` (selected labels, or an empty mapping). The walk compares `filters` only when the golden block has that key.
- **Rationale**: Screen 2 applies `date` first through `select_screen_2_filter("date", ...)` and then `filters.items()`. Role names already live in `_FILTER_ROLES` (`date` / `בחירת תאריך`, `district` / `בחירת מחוז`, `sub_district` / `בחירת נפה`). Unknown slicer ids already raise `KeyError` from `_role_name`. Screen 3 reuses that table with a Screen 3 settle hook.
- **Alternatives considered**: Require a filters section on Screen 3 (the file has none). Invent a Screen 3 slicer id (none is declared).

## Decision: Golden updates are omission-only

- **Decision**: Run the new sanity command. If a visible column or wrapped cell is truncated, fix the Screen 3 reader and re-read. Edit `dashboard.screen_3_reference_yaklar` only to drop a field the corrected export does not return. Stop on empty data, `NaN`, `Error`, or a broken layout where rows are expected.
- **Rationale**: The request treats the live read as the source after the reader is faithful, and treats a broken UI as a product bug. Screen 1 and Screen 2 blocks are out of scope. In-place edits keep indent, quotes, and key order. A YAML dump would reformat the whole file.
- **Alternatives considered**: Refresh every Screen 3 value from the first read before fixing truncation (would store a clipped `התייחסות_יקלר`). Weaken `assert_value` so a prefix matches (forbidden).

## Decision: Pytest command

- **Decision**: `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`. Re-run `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v` only when a shared helper's default output changed.
- **Rationale**: Both authorities sanity modules use `@pytest.mark.sanity`. `pytest.ini` already adds `-v`. Sibling slices report the explicit `-m sanity -v` command. `--reportportal` is opt-in and is not part of this command. A new test file with its own `_row_identity`, plus a Screen 3 reader that does not change `_read_plain_grid`'s default, leaves Screen 2's output alone, so the Screen 2 run is conditional.
- **Alternatives considered**: Always run the full authorities suite (includes Screen 1, which this slice must not need to touch). Add `--reportportal` (not in `addopts`, and the request asks for the marker and verbosity already in use).

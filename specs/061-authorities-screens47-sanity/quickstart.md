# Quickstart: Authorities Status Screens 4–7 YAML Sanity

## What this pass fixes

Screens 1–4 already pass. This pass fixes three readers on `pages/authorities_status/page.py`:

- Screen 5 `show_as_table_summary`: fold the matrix summary header from its full painted text and merge off-screen columns by column index, so the totals field is on the same record as the columns that already matched.
- Screen 6 `roles`: match each card by exact equality of the header's own label to the YAML `role`, then read `summary` and `municipalities`, including `התייצב`, inside that card.
- Screen 7 `educational_institutions`: locate the donut by its visual heading, read `סך_הכל`, `אחוז_פתיחה`, and `פירוט` inside it, then continue to the tables and bottom tabs.

The page and the tests do not gain a date, a role name, a column header, a visual title, or an expected number. The golden file is not updated when the UI is empty, `NaN`, `Error`, or a different real number.

## What this slice does

Adds one schema-driven reader and four golden-YAML checks for הערכת מצב רשויות Screens 4, 5, 6, and 7:

- The report still opens through `AuthoritiesStatusPage` (`DASHBOARD_SEARCH_TERM = הערכת מצב רשויות`).
- `open_screen_by_title(title)` uses the block `title` as a navigation target only. The tests do not assert `title`.
- `apply_block_filters(block)` applies `date` when that key exists, then each non-null filter. `null` is skipped. A string is one selection. A list is one selection per item. A later selection does not clear the first.
- The slicer name is the YAML key with `_` replaced by a space. `date` still uses `_select_date`.
- After every selection, and once more before the read, the page waits until a visible spinner is gone and the opened title is visible. No sleep and no network-idle wait.
- `read_block_metrics(block)` walks the keys that block contains: summaries, donuts, gauges, cards, tables, `show_as_table_summary`, `roles`, and `bottom_tabs_section`.
- `הצג טבלה` is opened by `extract_visual_as_table` / `_open_show_as_table` and closed with `חזרה לדוח`. `VisualTable.read_rows` is not used.
- Four thin tests each load one block and call `assert_screen_matches_golden`. A golden `X` checks that the UI value is non-empty. A golden `null` is not compared. Empty, `NaN`, and `Error` do not get written into the YAML.

Screen 1, Screen 2, and Screen 3 sanity, and the smoke test, stay as they are.

## Prerequisites

- Portal auth configured (each sanity test opens the live Power BI report).
- Python env with `pytest`, `PyYAML`, and Playwright (already in `requirements.txt`).
- Windows workstation; Chromium driven by `bind_dashboard`.
- Stay on git branch `054-authorities-screen2-sanity`. Do not switch branches.

## Files you will touch

- `pages/authorities_status/page.py` — the Screen 5 summary header read, the Screen 6 role-header match, and the Screen 7 donut container lookup. Reuse `_click_page_nav`, `_select_date`, `Slicer`, `KPI`, and `extract_visual_as_table`. Comments inside functions stay English. Screen 1–4 results stay. `_read_plain_grid` keeps the first-line result. `_read_screen3_visible` stays. `_FILTER_ROLES` stays the Screen 1–3 map. Screen 4's Hebrew-key donut path stays.
- `tests/sanity/authorities_status_dashboard/yaml_screen.py` — load one block, walk it, `X` and `null` rules, `validation_step` stages.
- `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py` — `screen_4_protection_and_activation`.
- `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py` — `screen_5_tasks_and_targets`.
- `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py` — `screen_6_yaklar_attendance`.
- `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` — `screen_7_educational_institutions`.
- `docs/COVERAGE_CATALOG.md` — four YAML tables beside Screen 3, same columns. Existing rows stay.

Numbers, authority names, dates, filter values, role names, tab names, and column names stay in the YAML. They are not copied into the page or the tests.

## Do NOT touch

- `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`
- `dashboard.screen_4_protection_and_activation` in `data/reshuyot/db_sanity.yaml`
- `dashboard.screen_1_national_status`, `dashboard.screen_2_service_targets`, and `dashboard.screen_3_reference_yaklar` in `data/reshuyot/db_sanity.yaml`
- `core/portal/` and `core/components/`, including `VisualTable.read_rows` and `KPI`
- Root `conftest.py`
- `tests/helpers/`
- `tests/ui/authorities_status_dashboard/` (smoke fixture name stays `dashboard`)
- Specs `054` and `056` through `060`

## Golden edits

Leave the YAML unchanged for these three failures. Screen 5 `סך_הכל` stays `0` when the UI string is empty. The Screen 7 totals leaf stays its golden number when the callout was not read. Role rows stay when the card was not found.

A later edit is allowed only when the corrected reader still has no such field in the live export. Then delete that field under the one Screen 5, 6, or 7 block that was read. Edit in place. Keep UTF-8, Hebrew, one key per line, and the existing list indent. Screen 1–4 blocks stay.

Stop, and do not edit the file, when the live UI returns an empty value, `NaN`, `Error`, or a broken layout where the block expects a real value. Do not replace a real golden value with a different live number from a single run; that difference is a failure to report.

## Run

From the repo root, after the three reader fixes, and only these files:

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
```

Screens 1–4 are already green and are not part of this gate.

Run Screen 3 as well only when `extract_visual_as_table` or `_open_show_as_table` no longer returns the same rows for an existing caller:

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v
```

A new reader method that leaves those two helpers unchanged does not by itself require the Screen 3 run.

Report each command, pass or fail, and any YAML path under the four `dashboard.screen_*` blocks that was updated.

## Done when

- Each thin test calls the shared helper and no other block.
- `title` is navigation only. `null` filters are skipped. `X` does not require the literal `X`.
- Show as a table was opened by `extract_visual_as_table` and closed with `חזרה לדוח`.
- Role rows that share `רשות` still match when `תפקיד_נוסף` differs.
- A bottom tab with `time_range_filter` is read after that value is selected.
- The three pytest commands above have been run once after the last reader fix.
- Screen 5 `סך_הכל` is read from the folded matrix summary header.
- Screen 6 matches each YAML `role` on that card's own header.
- Screen 7 reads the donut measures inside the visual, then the tables and bottom tabs.
- `data/reshuyot/db_sanity.yaml` is unchanged unless a corrected export truly omits a field.

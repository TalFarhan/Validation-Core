---
description: "Task list for the Marsal category row pair read"
---

# Tasks: Marsal Category Row Pair Read

**Input**: Design documents from `/specs/081-marsal-row-pair-read/`

## Phase 1: Setup

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/081-marsal-row-pair-read"`. Implementation stayed on checkout `fix/marael` and did not switch branches. Did not edit `core/`, `data/marsel/db_sanity.yaml`, or `tests/sanity/marsal_dashboard/yaml_screen.py`.
- [X] T002 [P] Inventory without editing. Confirmed `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` opens, applies filters, reads, and compares. Confirmed `data/marsel/db_sanity.yaml` category values `שינוע=0`, `מזון=5`, `רפואי=0`, `כ"א=0`, `אמצעים=0`, `אחר=0`, and dark card `value: 10`. Confirmed run `result/runs/20261223_120524` failed with `שינוע` `ui='10' golden=0`.

## Phase 2: Foundational

- [X] T003 Confirmed in `pages/marsal/page.py` that untitled `_read_card` uses `_needle_scope` and `_read_measure_row`, `_row_text` returned the first ancestor pair with a number, and `_ROW_PAIR_JS` leftover climb stopped before the evaluate root. `_items_scope` was not called from `_read_card`.

## Phase 3: User Story 1

- [X] T004 [US1] In `pages/marsal/page.py` `_ROW_PAIR_JS`, return the leftover number when the evaluate root contains the needle and exactly one number.
- [X] T005 [US1] In `pages/marsal/page.py` `_row_text`, when host 0 paints exactly one leftover number, use `_ROW_JS` on host 0 before climbing.
- [X] T006 [US1] Source-checked that the pair path is not `שינוע`-only and that `data/marsel/db_sanity.yaml` still has `שינוע` `value: 0`.

## Phase 4: User Story 2

- [X] T007 [US2] Confirmed `_read_card` still scopes every untitled category through `_needle_scope` and `_quote_variants`. Live read of the six cards is `0`, `5`, `0`, `0`, `0`, `0`.

## Phase 5: User Story 3

- [X] T008 [US3] The live suite first failed on chart row `אחר` `ui='12'`. In `pages/marsal/page.py` `_ROW_PAIR_JS`, kept bar pairs on the same row with an 18px vertical gate and 2D distance. `_visible_rows` and `_metric_card_number` still use the shared helpers. `_needle_scope` still caps at 40.
- [X] T009 [P] [US3] `git diff --name-only` product file is `pages/marsal/page.py`. `core/`, `data/marsel/db_sanity.yaml`, and `yaml_screen.py` have no diff. `read_dashboard` keeps its contract.

## Phase 6: Polish

- [X] T010 Confirmed `specs/081-marsal-row-pair-read/quickstart.md` names `pages/marsal/page.py` as the product edit, and the golden category values are unchanged.
- [X] T011 Ran `.\.venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/ -m sanity -v`. Run `result/runs/20261223_131516` passed. Earlier attempts `20261223_125736` and `20261223_125934` were a district-option load miss and the exposed chart-row mismatch.
- [X] T012 `git diff --name-only -- core/` is empty. Fleet smoke was not required.

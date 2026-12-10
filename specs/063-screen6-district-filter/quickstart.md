# Quickstart: Screen 6 District Filter Read

## What this pass fixes

Screen 6 selects `בחירת_מחוז`. The blue chip is visible in the sandbox frame, and its title is the golden district. The filter read returns `""`, so `test_authorities_screen6_matches_golden` fails on `dashboard.screen_6_yaklar_attendance.filters.בחירת_מחוז`.

The placeholder `בחירת מחוז` is gone after the selection, so the reader never reaches the token list. The later sandbox script sees the chip title and drops it unless that title is the only one in the frame.

This pass reads the chip title from the token container that belongs to that filter. A single-value read returns the string. A many-value read returns the list. No chip returns an empty string or an empty list. The district label is not hardcoded. The golden file is not updated.

## What stays

- The click that selects the chip (`apply_block_filters` / `_select_sandbox`).
- The chip list parsed from inner text while `input[placeholder='בחירת מחוז']` is still present (Screen 1).
- Checked checkbox slicers, including Screen 5's task list.
- `null` filters: they are not applied and not compared.
- Screens 4, 5, and 7 golden blocks, including their non-null filters.

## Prerequisites

- Portal auth configured (the sanity test opens the live Power BI report).
- Python env with `pytest`, `PyYAML`, and Playwright (already in `requirements.txt`).
- Windows workstation; Chromium driven by `bind_dashboard`.
- Stay on git branch `054-authorities-screen2-sanity`. Do not switch branches.

## Files you will touch

- `pages/authorities_status/page.py` — `_chips` and `_sandbox_chip` (and only the lookup they share). When the placeholder input is gone, find the `ul.TokensContainer` for that role name and read token `title`s inside it. `_read_block_filter("בחירת_מחוז", many=False)` then returns that title. `many=True` returns the list. Comments inside the page stay English.

The role name remains the YAML key with `_` replaced by a space. `_FILTER_ROLES` stays the Screen 1–3 map.

## Do NOT touch

- `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`
- `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`
- `data/reshuyot/db_sanity.yaml`
- `core/portal/` and `core/components/`
- Root `conftest.py`
- Specs `054` and `056` through `062`

## Verify

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
```

Screen 6 passes only when `filters.בחירת_מחוז` equals the golden district (`מחוז צפון` in the file today). An empty read is still a failure. Screens 4, 5, and 7 must stay green, including Screen 5's task list and Screen 7's `מדיניות_התגוננות`.

If the placeholder-present branch of `_chips` changes, also run:

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v
```

That re-run is not part of the default gate.

## Done when

- The Screen 6 command passes on `בחירת_מחוז`.
- A control with no chip still reads as `""` or `[]`.
- The Screen 4, 5, and 7 commands pass.
- `data/reshuyot/db_sanity.yaml` and `core/` have no edits from this pass.

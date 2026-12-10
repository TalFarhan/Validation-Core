# Quickstart: Screen 7 Policy Filter Read

## What this pass fixes

Screen 7 selects `מדיניות_התגוננות`. The blue chip is visible, and its label is the golden policy. The filter read returns `בחירת שורה`, so `test_authorities_screen7_matches_golden` fails on `dashboard.screen_7_educational_institutions.filters.מדיניות_התגוננות`.

`בחירת שורה` is the table row selector. The chip scan only accepts an unnamed token when the filter name starts with `בחיר`, and `מדיניות התגוננות` does not. The host container then returns its first line. The guard `בחר` (bet, het, resh) does not match `בחירת` (bet, het, yod, resh).

This pass reads that chip from the token container for a label that does not start with `בחיר`, and it rejects both chrome spellings plus `גלול` before any host line is kept. A single-value read returns the string. A many-value read returns the list. No chip returns an empty string or an empty list. The policy label is not hardcoded. The golden file is not updated.

## What stays

- The click that selects the chip (`apply_block_filters` / `_select_sandbox`).
- The unnamed-chip scan for a role name that already starts with `בחיר` (Screen 6's district).
- The chip list parsed from inner text while the placeholder input is still present (Screen 1).
- Checked checkbox slicers, including Screen 5's task list, when `_chips` is empty.
- The `_filter_host` climb to `visualContainer`.
- `null` filters: they are not applied and not compared.
- Screen 6's golden district and Screens 4 and 5.

## Prerequisites

- Portal auth configured (the sanity test opens the live Power BI report).
- Python env with `pytest`, `PyYAML`, and Playwright (already in `requirements.txt`).
- Windows workstation; Chromium driven by `bind_dashboard`.
- Stay on git branch `054-authorities-screen2-sanity`. Do not switch branches.

## Files you will touch

- `pages/authorities_status/page.py` — `_sandbox_tokens`, `_chips`, and the chrome checks inside `_read_block_filter` (plus the same prefixes on the sandbox fallbacks). A label that does not start with `בחיר` can still return its selected token when siblings are still prompting and this role was not already found empty. Host text skips `בחירת שורה`. `_read_block_filter("מדיניות_התגוננות", many=False)` then returns the chip. Comments inside the page stay English.

The role name remains the YAML key with `_` replaced by a space. `_FILTER_ROLES` stays the Screen 1–3 map.

## Do NOT touch

- `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen4_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`
- `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py`
- `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`
- `data/reshuyot/db_sanity.yaml`
- `core/portal/` and `core/components/`
- Root `conftest.py`
- Spec `063`

## Verify

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v
pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v
```

Screen 7 passes only when `filters.מדיניות_התגוננות` equals the golden policy (`חלקית` in the file today). `בחירת שורה` is still a failure. Screen 6 must still match `בחירת_מחוז` (`מחוז צפון` in the file today). Screens 4 and 5 must stay green, including Screen 5's task list.

If the placeholder-present branch of `_chips` changes which labels it returns, also run:

```powershell
pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v
```

That re-run is not part of the default gate.

## Done when

- The Screen 7 command passes on `מדיניות_התגוננות` with `חלקית`.
- The read does not return `בחירת שורה`.
- A control with no chip still reads as `""` or `[]`.
- The Screen 6, 4, and 5 commands pass.
- `data/reshuyot/db_sanity.yaml` and `core/` have no edits from this pass.

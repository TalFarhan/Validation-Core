# Phase 0 Research: Screen 7 Policy Filter Read

`assert_screen_matches_golden` fails in
`tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` with
`dashboard.screen_7_educational_institutions.filters.מדיניות_התגוננות: ui='בחירת שורה' golden='חלקית'`.
The apply path has already selected the chip. The blue chip is visible.
Screen 6 passes in the same tree. No item is left as NEEDS CLARIFICATION.

## Decision: The miss is the read, and the row selector is not the chip

- **Decision**: Treat the failure as a read bug in `_chips` / `_sandbox_tokens` and in the host-text fallback inside `_read_block_filter`. Leave `_select_sandbox` and `apply_block_filters` as they are.
- **Rationale**: The chip `חלקית` is on screen, so the click succeeded. The string that comes back is `בחירת שורה`, which is already listed as table chrome in `_SKIP_CELL` and `_is_list_chrome` (about lines 37 and 7018). Those helpers are not on the filter-read path. The golden value is a string, so `read_block_metrics` calls `_read_block_filter("מדיניות_התגוננות", many=False)`.
- **Alternatives considered**: Re-click the policy during the read (the chip is already selected). Rewrite the golden value to `בחירת שורה` (records the row selector as the policy).

## Decision: `_chips` returns nothing because the role name does not start with `בחיר`

- **Decision**: Extend the unnamed token acceptance so a role name that does not start with `בחיר` can still return the one selected token container. Do not change the branch that already runs when the name does start with `בחיר`.
- **Rationale**: `_read_block_filter` (about line 6370) tries `_chips` first. `_chips` (about line 897) uses `_sandbox_input` for `input[placeholder='<role name>']`. After the selection that placeholder is gone, so the inner-text parse does not run. `_sandbox_tokens` (about line 932) then:
  1. Matches a container whose placeholder or accessible name equals `מדיניות התגוננות`. That match fails once the placeholder has been replaced by the chip.
  2. Runs the unnamed scan only inside `if wanted.startswith("בחיר")` (about line 1055). The prefix `בחיר` is U+05D1 U+05D7 U+05D9 U+05E8. `מדיניות התגוננות` does not start with it, so the scan is skipped.
  3. Returns `(False, [])`. `_chips` returns `[]`.
  The unnamed scan is exactly the rule Screen 6 needs: sibling containers still show a `בחיר…` prompt, and exactly one container holds accepted titles. Screen 7 has the same shape. Its other filters are `null` (still prompting) and the policy chip is the one selected token. `_checked_slicer_labels` and the combobox named `מדיניות התגוננות` do not yield `חלקית` either, or the host text would not be what the assertion shows.
- **Alternatives considered**: Delete the `startswith("בחיר")` gate for every caller with no further condition (an unselected control whose placeholder still equals the role name could then inherit the one selected sibling). Always take the first `[title]` in the frame (role cards and the row selector also have titles). Hardcode `חלקית` (forbidden; the golden file is the expected value).

## Decision: `startswith("בחר")` does not match `בחירת שורה`

- **Decision**: On the filter read, treat both spellings as chrome. `בחר` is U+05D1 U+05D7 U+05E8. `בחיר` is U+05D1 U+05D7 U+05D9 U+05E8. `בחירת שורה` starts with the second spelling and not the first. Also keep rejecting `גלול`.
- **Rationale**: Confirmed against `pages/authorities_status/page.py`. The source has 20 checks for `בחר` (no yod) and 3 checks for `בחיר` (with yod). `"בחירת שורה".startswith("בחר")` is false. `"בחירת שורה".startswith("בחיר")` is true. `"בחר שורה".startswith("בחיר")` is false, so both prefixes are required. `_sandbox_tokens._accepted` already drops `בחיר` (about line 1027). The host loop in `_read_block_filter` (about lines 6408–6430) drops only `בחר` and `גלול`. `_filter_host` (about lines 5785–5796) climbs to the first `visualContainer`. That container's `inner_text` lists `בחירת שורה` before `חלקית`. The line survives the guard, and `lines[0]` returns it. The same no-yod check sits on `_chips` (about line 919), the chip filter at the top of `_read_block_filter` (about line 6376), and the JavaScript `startsWith('בחר')` inside `_sandbox_chip` and `_value_for_filter_label`.
- **Alternatives considered**: Compare the whole string to `בחירת שורה` only (misses `בחירת מחוז` and the rest of the prompt family, and misses `בחר שורה`). Change only the host loop and leave the chip path returning `[]` (the next non-chrome line in a large visual can still be a table header rather than the chip). Narrow `_filter_host` itself (that locator is also how checkbox slicers are found).

## Decision: Scope the new acceptance, and filter chrome on the fallback

- **Decision**:
  1. Leave the `wanted.startswith("בחיר")` branch in `_sandbox_tokens` as it is, including its place relative to `named_empty`. Screen 6's `בחירת מחוז` read stays on that branch.
  2. When the role name does not start with `בחיר` and no container was already matched to that name and left empty (`named_empty` is false), run the same sibling-prompt scan: at least one other token container still shows a prompt that starts with `בחיר` or `בחר`, and exactly one container yields accepted titles. Return those titles.
  3. When a container was matched to this role and it has no accepted title, keep returning `(True, [])`. Do not fill it from a sibling.
  4. Accepted titles already drop `בחיר` and `גלול`. Also drop `בחר`, so `בחר שורה` cannot become a chip.
  5. In `_read_block_filter`, drop a chip, a checked label, a combobox line, and a host line that starts with `בחר`, `בחיר`, or `גלול` before choosing `lines[0]`. `בחירת שורה` is then skipped. If the chip path already returned `חלקית`, the host text is not consulted.
  6. Apply the same two prefixes in the `_sandbox_chip` / `_value_for_filter_label` chrome checks that currently use only `בחר`, so a fallback cannot return the row selector either. Do not change when those fallbacks run.
  7. Do not edit `_filter_host`, `_SKIP_CELL`, or `_is_list_chrome`. The row selector is already named there for table reads. The filter read does not call them.
- **Rationale**: Screen 7's policy label is not a `בחירת …` prompt, so the Screen 6 gate never sees its chip. Reusing the sibling-prompt rule only when this role was not found empty gets `חלקית` from the token container and leaves an identified empty control empty. The host guard is the backstop the failure screenshot requires: even if the chip scan misses, `בחירת שורה` is not the value returned ahead of the chip. Leaving `_filter_host` unchanged keeps Screen 5's checkbox host and the apply path on the same visual climb.
- **Alternatives considered**: Return the host's first remaining line and skip the chip change (a wide `visualContainer` can still surface a header before `חלקית`). Move the row-selector string into `core/` (report chrome does not belong in Layer 2).

## Decision: Screen 6 and Screens 4–5 stay on their current success paths

- **Decision**: Do not reorder or retune the `בחיר` branch. Do not make `_chips` return a value for Screen 5's task slicer. `_checked_slicer_labels` still wins when `_chips` is empty. A chrome-prefix filter on that list only drops labels that start with `בחר`, `בחיר`, or `גלול`.
- **Rationale**: Screen 6 passes today because `בחירת מחוז` starts with `בחיר` and the unnamed scan returns `מחוז צפון`. That prefix check stays. Screen 5's `בחירת_משימות_מתוך_יעדים` also starts with `בחיר`; `_chips` still returns `[]` for it, and the task names do not start with those chrome prefixes. Screen 4's filters are all `null`, so `read_block_metrics` does not read them. Screen 1 still parses inner text while `input[placeholder='בחירת מחוז']` exists; dropping `בחר` / `בחיר` / `גלול` lines there still drops the prompt and still keeps a real district label.
- **Alternatives considered**: Replace every `startswith("בחר")` in the page, including table and selection code (those paths already name `בחירת שורה` explicitly, and a blanket edit can change a click). Gate the new scan on the Screen 7 title (hardcodes the screen and misses the next non-`בחיר` filter).

## Decision: New spec directory `064-screen7-filter-read`

- **Decision**: Plan this request in `specs/064-screen7-filter-read`. Repoint `.specify/feature.json`. Leave the git checkout on `054-authorities-screen2-sanity`.
- **Rationale**: Setup resolved the pinned feature to `specs/063-screen6-district-filter`. That spec is the district chip read. Its plan and tasks already exist, and Screen 6 passes. This command asks for the policy filter on Screen 7. Overwriting 063 would erase a different slice. The same repoint was used when 063 was planned on top of 062.
- **Alternatives considered**: Fill 063's existing plan (contradicts its Screen 6 spec). Extend 061 in place (that slice is already planned and tasked; this failure is a later read bug with its own acceptance check).

## Decision: The golden file and the test stay

- **Decision**: No edit to `data/reshuyot/db_sanity.yaml`, `test_screen7_sanity.py`, or `yaml_screen.py`.
- **Rationale**: The assertion is already `ui` versus the golden string `חלקית`, and the failure text is the one this pass must clear. Writing `בחירת שורה` into the YAML would record the bug. The test docstring already says the one non-null policy filter is applied.
- **Alternatives considered**: Loosen the compare to skip `מדיניות_התגוננות` (hides the field the check exists to cover). Put `חלקית` in the test body (duplicates the YAML and hardcodes the label).

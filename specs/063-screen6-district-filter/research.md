# Phase 0 Research: Screen 6 District Filter Read

`assert_screen_matches_golden` fails in
`tests/sanity/authorities_status_dashboard/test_screen6_sanity.py` with
`dashboard.screen_6_yaklar_attendance.filters.בחירת_מחוז: ui='' golden='מחוז צפון'`.
The apply path has already selected the chip. The blue chip is visible in the
`cvSandbox` frame with `title="מחוז צפון"`. No item is left as NEEDS CLARIFICATION.

## Decision: The miss is the read, and the title is dropped after the placeholder is gone

- **Decision**: Treat the failure as a read bug in `_chips` / `_sandbox_chip`. Leave `_select_sandbox` and `apply_block_filters` as they are.
- **Rationale**: The chip is on screen, so the click succeeded. `_read_block_filter("בחירת_מחוז", many=False)` is what returns `""`. `read_block_metrics` calls it for every non-null filter (`many` is true only when the golden value is a list). Screen 6's value is a string, so `many` is false.
- **Alternatives considered**: Re-click the district during the read (the chip is already selected). Rewrite the golden value to `""` (replaces a real label with the bug).

## Decision: `_chips` never sees the token once the placeholder input is gone

- **Decision**: `_sandbox_input` stays the lookup for a control that still has `input[placeholder='<role name>']`. It is not a sufficient lookup after that attribute disappears.
- **Rationale**: `_chips` (about line 897) calls `_sandbox_input` (about line 856), which keeps only sandbox frames whose URL contains `sandbox` and then requires `input[placeholder='בחירת מחוז']`. After the selection the placeholder is gone, so the method returns `(None, None)` and `_chips` returns `[]` without reading `ul.TokensContainer`. The selected token is no longer an inner-text line on that input. It is a node whose `title` is `מחוז צפון`. Screen 1 `read_screen_1_metrics` still calls `_chips("בחירת מחוז")` while the prompt is showing, and that call must keep today's inner-text result.
- **Alternatives considered**: Delete the placeholder query (breaks Screen 1 and `section_anchor_visible`, which use the same input to decide the filter block is on screen). Parse every `title` in the frame from `_chips` (role cards and municipality rows also have titles).

## Decision: `_sandbox_chip` collects `מחוז צפון` and then discards it

- **Decision**: Stop using "the only qualifying `title` in the frame" as the way to name this filter. Read `title` from the token container that belongs to `בחירת מחוז`.
- **Rationale**: `_read_block_filter` (about line 6211) tries `_chips`, then `_checked_slicer_labels`, then a combobox named `בחירת מחוז`, then `_filter_host` text, then `_value_for_filter_label`. The first four miss a sandbox chip that is only a `title`. `_value_for_filter_label` (about lines 6034–6209) calls `_sandbox_chip` first. The evaluate script in `_sandbox_chip` (about lines 5955–6019) does the following:
  1. `chipText` keeps `מחוז צפון`. The string does not start with `בחר` or `גלול`, it is shorter than 40 characters, and it is not a clear verb.
  2. `if (!text || text === wanted) continue` does not drop it. `wanted` is the role name `בחירת מחוז`, not the district.
  3. The proximity walk runs only when some `input` or `textarea` still has `placeholder === בחירת מחוז`. That anchor is gone, so the walk does not run.
  4. The remaining branch runs because the placeholder list no longer contains `בחירת מחוז` and the role name starts with `בחר`. It returns a title only when `unique.length === 1`, and otherwise only when the body has exactly one chip-like line. Screen 6 still paints the other slicers, the role cards, and the municipality rows, so the frame has more than one `[title]`. The collected district title is discarded and the script returns `''`.
  5. The rest of `_value_for_filter_label` searches by placeholder, by combobox name, and by a shadow walk that also requires the placeholder. None of those see a title-only chip.
- **Alternatives considered**: Return the first `title` that is not the role name (that title can be a card header or another slicer). Keep the unique-title rule and hide every other title (those titles are real UI, and Screen 5 / Screen 7 filters that already pass must stay). Treat `text === wanted` as the bug (it compares against `בחירת מחוז`, which is the correct rejection of the prompt).

## Decision: Scope the title to the token container for this filter

- **Decision**: Add one container lookup, used by `_chips` when the placeholder input is absent and by `_sandbox_chip` before the document-wide fallback.
  1. In frames whose URL contains `sandbox`, take `ul.TokensContainer` (the same list `_select_sandbox` and `_chips` already climb to).
  2. The container belongs to this filter when, in order: its input placeholder equals the role name; else its input `aria-label` or the container's accessible name equals the role name; else the role name starts with `בחר`, this container's input has no `בחירת …` placeholder, sibling token containers still show theirs, and this container holds a token `title`.
  3. Read each token's `title` inside that container. Skip an empty title, the role name, a `בחר…` or `גלול…` prompt, and the clear glyphs. Keep DOM order. Drop duplicates.
  4. If the placeholder input is still present and the existing inner-text parse already returned chips, return those chips and do not replace them with titles.
  5. `_sandbox_chip` returns the first scoped title. Only when that scoped read is empty does the current document-wide "exactly one title" fallback run, so a filter that already succeeds that way still can.
  6. `_read_block_filter` is unchanged as a dispatcher. `many=False` returns the first chip string or `""`. `many=True` returns the list or `[]`.
- **Rationale**: The docstring on `_sandbox_chip` already says the selected control is the one whose placeholder was replaced, while empty siblings still show `בחירת …`. The script implements that idea by scanning every `[title]` in the document. Restricting the scan to the one `TokensContainer` makes `מחוז צפון` the value even when role cards also have titles, and it returns nothing when that container has no token. Binding by `aria-label` or accessible name covers the case where the input node remains and only the placeholder attribute is cleared. The sibling-placeholder rule covers the case where the accessible name is gone and exactly one container holds a token, which is Screen 6 (the other three filters are `null`).
- **Alternatives considered**: Hardcode `title="מחוז צפון"` (forbidden; the golden file is the expected value). Walk every shadow root in the frame for any title (still frame-wide, same collision). Change `_checked_slicer_labels` (Screen 5's list already returns there; this bug is not a checkbox slicer). Change `read_block_metrics` to skip the second filter pass (the second pass only fills keys that are still empty; fixing the read makes that pass return the district too).

## Decision: Empty and already-matching filters stay on their current branches

- **Decision**: Do not change a branch that already returns a value. The new title read runs only when the placeholder input is missing or when `_sandbox_chip` would otherwise return `""`.
- **Rationale**: `read_block_metrics` skips a golden `null`, so Screens 4, 5, and 7 never compare `בחירת_מחוז`. They do compare their non-null filters through the same methods. Screen 5's `בחירת_משימות_מתוך_יעדים` is a list and is a checkbox slicer (`_checked_slicer_labels` runs before `_sandbox_chip`). Screen 7's `מדיניות_התגוננות` is a string. Screen 1 reads district chips while the placeholder input exists. Leaving those success paths intact is what keeps the other blocks stable. An unselected container has the prompt and no token title, so the new path returns `[]` / `""` rather than a sibling's title.
- **Alternatives considered**: Always prefer `title` over inner text (a control that already matches via inner text could change). Remove the unique-title fallback (a filter that currently depends on it would start returning empty).

## Decision: New spec directory `063-screen6-district-filter`

- **Decision**: Plan this request in `specs/063-screen6-district-filter`. Repoint `.specify/feature.json`. Leave the git checkout on `054-authorities-screen2-sanity`.
- **Rationale**: Setup resolved the pinned feature to `specs/062-marsal-dashboard-sanity`. That spec is the Marsal dashboard sanity suite. Its plan and tasks already exist. This command asks for an authorities Screen 6 filter read. Overwriting 062 would erase a different slice. The same repoint was used when 061 was planned on top of 060 and when 062 was planned without moving the checkout.
- **Alternatives considered**: Fill 062's existing plan (contradicts its Marsal spec). Extend 061 in place (that slice is already planned and tasked; this failure is a later read bug with its own acceptance check).

## Decision: The golden file and the test stay

- **Decision**: No edit to `data/reshuyot/db_sanity.yaml`, `test_screen6_sanity.py`, or `yaml_screen.py`.
- **Rationale**: The assertion is already `ui` versus the golden string, and the failure text is the one this pass must clear. The golden district is a real selected label. Writing `""` into the YAML would record the bug. The test docstring already says the one non-null district filter is applied.
- **Alternatives considered**: Loosen the compare to skip `בחירת_מחוז` (hides the field the check exists to cover). Put the expected district in the test body (duplicates the YAML and hardcodes the label).

# Phase 0 Research: Marsal Filter Dropdown

`test_marsal_dashboard_matches_golden` stops in `apply_dashboard_filters` because the district combobox is looked up by the Hebrew caption. The live combobox name is the Power BI field id. No item is left as NEEDS CLARIFICATION.

## Decision: New directory `073-marsal-filter-dropdown`

- **Decision**: Create this directory and point `.specify/feature.json` here. Leave the git checkout on `test/rescue-dashborad`. Do not edit spec 072, spec 062, or spec 071.
- **Rationale**: Setup first resolved the pinned feature to `specs/072-yaml-sanity-suite`. That plan is Rescue Capabilities only. Its spec says Marsal keeps its current sanity module, and its tasks list `pages/marsal/page.py` as off limits. The input is `tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden` failing at `dashboard.right_sidebar.filters[district]`. Spec 062 already planned the Marsal suite. Spec 071 already planned the brand logo. Folding a Marsal dropdown fix into the rescue plan would describe the wrong page.
- **Alternatives considered**: Revise 072 (Marsal is outside that slice). Rewrite 062 in place (its plan is the finished suite, and this pass changes one lookup). Switch the git branch (this repo's Marsal plans keep the current checkout).

## Decision: The golden filter leaves stay in the YAML

- **Decision**: Do not edit `data/marsel/db_sanity.yaml`. District stays `id: district`, `label: מחוז`, `selected_value: מחוז דן`. The other five filters keep their labels and selected values.
- **Rationale**: Spec 062 allows no further edit of that file after the `bottom_action` move. The page receives `label` and `selected_value` from the loaded block. `MahoznamePQR` is an internal field name, not a golden value.
- **Alternatives considered**: Store `MahoznamePQR` on the district entry (the file would then carry a locator the next model rename would stale, and the other filters' field names were not provided). Change `label` to `MahoznamePQR` (the visible caption would no longer be what the YAML names).

## Decision: The caption is `span.textRun`, and the combobox name is the dropdown `aria-label`

- **Decision**: For each sidebar filter, find a visible `span.textRun` whose folded text equals the YAML `label`. From that span, take the nearest ancestor that contains exactly one visible `div.slicer-dropdown-menu[role="combobox"][data-testid="slicer-dropdown"]` whose `aria-label` is not `SlicerDate`. Pass that `aria-label` to `Slicer` as `role_name`. On the current report the district value of that attribute is `MahoznamePQR`. The page reads it and does not embed it.
- **Rationale**: `apply_dashboard_filters` (about line 403) raises `_anchor` when `Slicer.control` is not visible. `_slicer_for` sets `live_name` from `_combobox_name_for_caption(role_name) or role_name`. `_caption_boxes` only queries `.visual-textbox`. The district caption is `span.textRun` with text `מחוז`, so the lookup returns empty and `role_name` stays `מחוז`. `Slicer.control` then calls `get_by_role("combobox", name="מחוז", exact=True)`. The dropdown's accessible name is `aria-label="MahoznamePQR"`. The Hebrew span is a separate node, so the role lookup misses and the anchor fires: `dashboard.right_sidebar.filters[district]: העוגן לא נמצא ולכן הבלוק לא נבדק`.
- **Alternatives considered**: Pass the Hebrew label as the combobox name (that is the current miss). Hardcode `MahoznamePQR` for district only (the loop's next filters use the same DOM and their field names are not in the request). Put the field name in `core/components/slicer.py` (constitution II: a report field name stays off Layer 2).

## Decision: Association is the one-dropdown ancestor, not the horizontal row

- **Decision**: Replace the row geometry in this lookup. Accept the caption only when an ancestor of the `span.textRun` contains exactly one filter dropdown. An ancestor that contains several filter dropdowns is not a match. A `span.textRun` with no such ancestor is not a match.
- **Rationale**: `_row_combobox` keeps a combobox whose vertical center is within 28px of the caption and whose right edge sits 0–80px to the caption's left. A dropdown slicer's caption is the header text, and the combobox is the control in that slicer, so they share a container and do not sit on one horizontal line inside that window. Exact text `מחוז` also occurs in chart and table copy (`מחוז דן`, `מחוזות`, and a bare `מחוז`). Requiring exactly one dropdown in the ancestor keeps those cells out. The report frame itself contains every sidebar dropdown, so a walk that stops on the first ancestor with any dropdown would bind the wrong control. Stopping only on an ancestor with exactly one dropdown binds the slicer that owns the caption.
- **Alternatives considered**: Widen the 28px / 80px window (a larger window still pairs a caption with a neighboring slicer). Take the first combobox in DOM order (district would depend on paint order). Click the `span.textRun` (the span does not open the list; `Slicer.select` clicks the combobox).

## Decision: An undiscovered name raises the existing anchor

- **Decision**: When the lookup returns an empty name, `apply_dashboard_filters` raises `_anchor` for `dashboard.right_sidebar.filters[<id>]` before it builds a `Slicer`. Remove the `or role_name` fallback that substitutes the Hebrew label.
- **Rationale**: An empty `role_name` makes `get_by_role("combobox", name="", exact=True)` a broad query. The Hebrew fallback is the path that produced this failure. The anchor text is already what the test prints, so the failure stays recognizable.
- **Alternatives considered**: Keep the Hebrew fallback for filters the new lookup misses (that recreates the district failure for any caption that is a `span.textRun`). Add a second error string (the suite already documents this anchor).

## Decision: `Slicer.select` stays the operator

- **Decision**: After the accessible name is known, keep the current call sequence: `Slicer` with `kind="dropdown"`, `control(slicer_id)` for the visibility check, `select(slicer_id, selected_value)` when the shown text does not contain the value, then Escape and `wait_for_dashboard_idle`. Do not edit `core/components/slicer.py`.
- **Rationale**: `Slicer.control` and `option_by_role` both match `role_name` with `exact=True`. The page comment on `_combobox_name_for_caption` already states that the combobox and its listbox share the field id. Supplying `MahoznamePQR` (once read from the district dropdown) makes both lookups hit that field. The date control stays excluded because its `aria-label` is `SlicerDate` and the date range has its own writer.
- **Alternatives considered**: Reimplement the click on `MarsalPage` (constitution I: the page composes `Slicer` and does not copy click-and-retry). Teach `Slicer` to search by `data-testid` plus a Hebrew caption (that puts this report's caption rule in Layer 2).

## Decision: The Marsal golden test is the gate

- **Decision**: The implementation gate is `.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden -m sanity -v`. Edit `yaml_screen.py` or the test only when the page lookup cannot satisfy the current comparison. Do not edit the smoke test, `core/`, or other dashboards. Fleet smoke is not a gate. If the run fails after district on a different YAML path, stop and report that path. Do not change a golden number.
- **Rationale**: The reported failure is this test at `apply_dashboard_filters`. `navigate` on `ReportShell` is unchanged, so principle III's fleet suite is outside this slice. The same lookup runs for every sidebar filter, so the gate is the whole golden test rather than a district-only stub.
- **Alternatives considered**: A new test that only clicks district (the golden test would still use the old lookup). Run the rescue suite or fleet smoke (those pages are not edited).

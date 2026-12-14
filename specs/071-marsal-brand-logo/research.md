# Phase 0 Research: Marsal Brand Logo and Visible Text

The sidebar logo is a raster image, and the golden brand phrases are visible text elsewhere on the dashboard. No item is left as NEEDS CLARIFICATION.

## Decision: New directory `071-marsal-brand-logo`

- **Decision**: Create this directory and point `.specify/feature.json` here. Leave the git checkout on `test/dashboards-sanity`. Do not edit spec 070 or spec 062.
- **Rationale**: Setup resolved the pinned feature to `specs/070-screen7-gap-tab-scope`. That plan is Screen 7's split grid and gap tab. This input is `dashboard.right_sidebar.brand` in `data/marsel/db_sanity.yaml`. Spec 062 already planned the Marsal suite, including a text compare of `brand.name` and `brand.subtitle`, and that plan is done. Folding a logo rule into Screen 7 would describe the wrong page. Rewriting 062 would reopen a finished suite plan for one reader.
- **Alternatives considered**: Revise 070 (different report). Rewrite 062 in place (its success criterion is the whole dashboard, and this pass touches one reader). Stay on the checkout branch only, which this decision already does.

## Decision: The golden brand leaves stay in the YAML

- **Decision**: Do not edit `data/marsel/db_sanity.yaml`. `right_sidebar.brand.name` stays the single-quoted `'מרס"ל'` at the brand block. `right_sidebar.brand.subtitle` stays `"מרכז סיוע לאזרח"`.
- **Rationale**: The file is the source the sanity helper loads. Spec 062 already forbids a second edit after the `bottom_action` move. The page receives the loaded node and does not open the file. Putting the phrases into Python would create a second copy that can drift from the YAML.
- **Alternatives considered**: Change the YAML to a locator-only brand block (the user required those two leaves to stay, and the comparer already compares them). Assert the phrases only in the test body (locators and the text search belong on the page).

## Decision: The logo is `div.imageContainer img`, and it is not a text source

- **Decision**: In the report frame, the sidebar logo is `div.imageContainer img`. It must be visible, and `evaluate` of `naturalWidth` must be greater than 0, inside `self.timeout`. Do not read `alt`, `innerText`, or `textContent` of that image as `brand.name` or `brand.subtitle`. Empty `alt` is expected and is not a match.
- **Rationale**: Power BI paints an image visual as `div.imageContainer` around an `img`. The user identified that node as the sidebar logo and identified `alt=""` as the reason the phrases are not in the element. `pages/marsal/page.py` has no `imageContainer` locator today. `_read_brand` (about line 426) only calls `_visible_phrase`. An image with an empty `alt` has no text for that helper to equal. `naturalWidth` stays 0 until the raster has loaded, so visibility alone can pass on a broken image. The wait uses the page timeout already passed to `expect`. It does not use `sleep`, `wait_for_timeout`, or `networkidle`.
- **Alternatives considered**: Match the brand strings against `img[alt]` (the alt is empty, so the strings cannot be there). Treat any visible `img` as the logo (chart marks and icons are not this sidebar logo). Skip the load check once the element is visible (an unloaded image has `naturalWidth` 0).

## Decision: Several image containers resolve to the sidebar logo

- **Decision**: When more than one `div.imageContainer img` is visible in the report frame, the logo is the one in the sidebar that contains the filter comboboxes this page already locates. An image inside a chart visual is not the logo.
- **Rationale**: The brand block sits under `right_sidebar` beside `filters`. The filter controls are the sidebar the page already knows how to find, without a new Hebrew literal. Other Marsal visuals are KPI cards, charts, and tables. They are not the brand image.
- **Alternatives considered**: Always take the first `img` in DOM order (a chart image earlier in the frame would win). Hardcode the brand name to find the sidebar (that copies the YAML into Python).

## Decision: Brand phrases match by containment in report-frame visible text

- **Decision**: For each string value on the brand node (`name`, `subtitle`), search visible text in the report frame. A match is the folded phrase contained in that text, including a longer header or footer line. Exclude the logo `img`. Return the on-screen slice that matched. Reuse `_fold` and `_quote_variants`. Do not add the golden phrases as literals.
- **Rationale**: `_visible_phrase` (about line 437) walks `self.page.frames`, then requires `_fold(raw) == _fold(variant)` on the element's whole inner text (about line 455). A header line that contains `מרס"ל` together with the subtitle fails that equality for each leaf. `get_by_text` cannot recover the words from an `img` whose `alt` is empty. Containment is what "visible anywhere on the dashboard" requires. `_fold` (about line 66) and `_quote_variants` (about line 84) already map ASCII `"` and Hebrew gershayim `״` (U+05F4) from the argument they are given. `yaml_screen._fold_quotes` (about line 34) applies the same fold when it compares the returned slice to the YAML leaf (about line 135). Returning the slice keeps a real mismatch visible as `ui=` versus `golden=`. Returning the YAML argument itself would hide a reader that never saw the glyphs.
- **Alternatives considered**: Keep whole-element equality (a combined header line never equals one leaf). Search `alt` (empty). Copy the two phrases into the page as the expected text (the user forbade hardcoded strings). Add a new quote normalizer (the suite already has one).

## Decision: The text search does not include the portal page

- **Decision**: Limit the visible-text search to the report frame from `_report_frame` (and frames inside that report). Do not treat the host page, the catalog search box, or `DASHBOARD_SEARCH_TERM` as proof of `brand.name`.
- **Rationale**: `MarsalPage.DASHBOARD_SEARCH_TERM` is `'מרס"ל'`, the same characters as `brand.name`. `_visible_phrase` walks every frame on `self.page`, which includes the portal. A containment search there can pass because the catalog term is on screen even when the dashboard header and footer do not show the phrase. The user scoped the text to the dashboard. `_report_frame` (in `core/portal/page.py`, about line 160) is the hosted report iframe. Header and footer of that report are inside it. This pass calls that method. It does not change it, and it does not change the search term.
- **Alternatives considered**: Keep the all-frames walk (the catalog term false-passes `name`). Compare `brand.name` to `DASHBOARD_SEARCH_TERM` (that never looks at the dashboard, and it hardcodes the relationship in Python).

## Decision: Failures stay specific

- **Decision**: When a brand string is absent from report visible text, omit that key. `assert_dashboard_matches` then raises `dashboard.right_sidebar.brand.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק`. When the logo is missing, hidden, or `naturalWidth` is still 0 at timeout, raise from `_read_brand` with path `dashboard.right_sidebar.brand`, whether the image was visible, and the width that was read. Do not fill the phrases from the YAML to force a pass.
- **Rationale**: The test contract in `test_dashboard_sanity.py` already documents the Hebrew anchor. The image has no YAML leaf, so the comparer cannot see it. The page has to fail that check itself, or a run with the right words and a broken logo stays green. The two failures name different facts.
- **Alternatives considered**: Add an image field to the YAML (the file is frozen). Fold the image failure into the Hebrew anchor (the next run would not show `naturalWidth`). Return the YAML strings whenever the image loaded (the text check would be skipped).

## Decision: The Marsal sanity test is the gate

- **Decision**: The implementation gate is `.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py -m sanity -v`. Edit `yaml_screen.py` or the test only when `_read_brand` cannot satisfy the current comparison. Do not edit the smoke test, `core/`, or other dashboards. Fleet smoke is not a gate.
- **Rationale**: `test_marsal_dashboard_matches_golden` already loads the YAML, calls `read_dashboard`, and compares the tree. `read_dashboard` already routes `brand` to `_read_brand` (about line 826). `navigate` on `ReportShell` is unchanged, so principle III's fleet suite is outside this slice. The smoke module calls `verify_freshness` and does not read `brand`.
- **Alternatives considered**: A new test that only checks the logo (the golden comparison would still use the old text equality). Run fleet smoke (Layer 0 and the fleet page are not edited).

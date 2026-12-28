# Comparison of Existing Power BI Actions

Recorded from the working tree on 2026-12-27, before consolidation. Line numbers refer to that working tree. Every difference below is preserved through options, supplied data, or a narrow dashboard callback. Reconcile this inventory with the working tree before each delivery step.

## 1. Visual container lookup

Target: `core/components/visual.py`, public `find_visual_container`.

| ID | Existing implementation | Current behavior | Missing or fallback result |
| --- | --- | --- | --- |
| V01 | `pages/alerts_analysis/population_page.py:1560` `_visual_container` | Starts at the page's title anchor and checks the anchor itself, then up to 11 visual ancestors. Requires a number and rejects a box containing another chart title. | Raises `AssertionError`; no page-wide fallback. |
| V02 | `pages/credit_consumption/credit_consumption_page.py:1474` `_visual_container` | First visible substring text match; otherwise first visible named group. Selects the nearest visual ancestor. | Returns the title node if it has no visual ancestor; raises `AssertionError` if no title is found. |
| V03 | `pages/credit_consumption/credit_consumption_page.py:835` `_kpi_host` | Starts at visible title text and climbs at most 12 levels, stopping when the node contains a button. | Returns `None` if the title is absent; otherwise falls back to V02 inside a retry. |
| V04 | `pages/marsal/page.py:789` `_visual_container` | Uses the page's title node or a named KPI variant, preferring a button over a group. Tries `data-testid="visual-container"`, `visual-container-component`, exact `visualContainer` class on a `div`, then `role=group`, with retries. | Returns `None` if no anchor exists; returns the anchor if no ancestor matches. |
| V05 | `pages/status_picture/status_picture_page.py:550` `_titled_container` | Visible exact text first, then visible substring text. Checks the title node and up to 11 ancestors, including groups. Requires the title, a digit, and any required phrase; rejects blocked phrases. | Returns `None`. |
| V06 | `pages/public_inquiries/page.py:2664` `_visual_container` | Examines at most 12 visible containers containing the title. Requires a paintable box of at least 40×40 and chooses the smallest area. Falls back to text or a named group outside tooltips, then ordered host and container ancestors. `charts_only=True` delegates to V09. | Returns the fallback title node if no ancestor matches; raises `AssertionError` if no title is found. |
| V07 | `pages/public_inquiries/page.py:1615` `_ancestor_visual_host` | From a given node, tries visual host classes first, then visual container classes, retrying each count. | Returns the original node. |
| V08 | `pages/public_inquiries/page.py:2547` `_grid_visual_host` | Collects the same four ancestor candidates, keeps paintable boxes of at least 40×40, and chooses the smallest. | Returns the original grid. |
| V09 | `pages/public_inquiries/page.py:2759` `_chart_visual_container` | Dashboard-specific chart selection: platform plots, title chips, detached titles, report chrome, and a 160×80 chart minimum. | Remains on the dashboard; its generic container lookups use the shared action. |
| V10 | `pages/fleet_dashboard/main_dashboard_page.py:1313` `_chart_visual_host` | Searches all containers having the chart title. Requires at least 80×80. Prefers the smallest host without other chart titles. | Falls back to the smallest eligible host, or the first host; uses `chart_section` if no host exists. |
| V11 | `pages/hosen_status/page.py:1705` `_mark_visual_host` | Walks up to 16 parents in the browser for `vcGroupBody` at least 200×120, and marks it with a caller-supplied attribute. | Returns `None`. |
| V12 | `pages/hosen_status/page.py:2476` `_title_visual` | Walks up to 14 parents for a 220–1100 by 140–480 element containing an SVG or canvas plot at least 120×80. Marks the result. | Returns `None`. The marker attribute remains supplied by the dashboard. |
| V13 | `pages/authorities_status/page.py:3301` `_visual_for_phrase` and `:8632` `_visual_blob` | Uses the nearest ancestor whose class list contains the exact token `visualContainer`. Phrase lookup falls back to named sections. Blob lookup tries visible text, then quote variants. | Phrase lookup returns the node or `None`; blob lookup raises a diagnostic `AssertionError`. Text reading and diagnostic text stay on the page. |
| V14 | `core/components/chart.py:251` `Chart._container` | Searches within `scope_host`; tries host classes, container classes, then groups, with retries. | Falls back to a named group, then the title node. |
| V15 | Other inline ancestor lookups, such as `pages/fleet_dashboard/main_dashboard_page.py:502` `chart_section`, `pages/public_inquiries/page.py` related hosts, and grid or chip lookups in authorities, Hosen, Marsal, and credit consumption | Some locate a generic visual; others locate grids, chips, or dashboard-specific sections. | Classify each during reconciliation. Migrate generic visual-container portions; retain specialized grid, chip, and section logic with a recorded reason. |

All area-based selections keep the first candidate when areas are equal, because they replace the current best only for a strictly smaller area. Preserve that tie behavior.

## 2. Overlay dismissal

Target: `core/portal/page.py`, `ReportShell.dismiss_overlay`.

| ID | Existing implementation | Current behavior | Error handling |
| --- | --- | --- | --- |
| O01 | `pages/alerts_analysis/population_page.py:1675` `_dismiss_overlay` | Clicks the first visible backdrop in the report frame only if one exists. Sends no Escape key. | Propagates errors. |
| O02 | `pages/status_picture/status_picture_page.py:697` `_dismiss_overlay` | Same as O01. | Propagates errors. |
| O03 | `pages/credit_consumption/credit_consumption_page.py:701` `_dismiss_overlay` | Sends Escape to the page, then clicks the first backdrop if present. | Handles Escape and backdrop failures separately through `handle_cleanup_error`; continues to the backdrop when the Escape failure is attached to an already active error; otherwise raises. |
| O04 | `pages/authorities_status/page.py:5782` `_dismiss_context_menu` | Sends Escape twice, waiting 150 ms after each successful press. | Handles the failure and returns immediately. |
| O05 | `pages/public_inquiries/page.py:2428` `_dismiss_menu` | Sends Escape once. | `handle_cleanup_error`, then returns. |
| O06 | `core/components/visual_table.py:924` `VisualTable._dismiss_menu` | Same as O05, on a standalone component. | Same as O05. |
| O07 | `core/components/slicer.py:144` `Slicer.close_open` | Sends Escape twice without waiting. | Propagates errors. |
| O08 | `pages/credit_consumption/credit_consumption_page.py:499` `_close_period_menu` | Restores the visual header, toggles the period control if expanded, then sends Escape to that control because page-level Escape does not reach it. | Handles the Escape failure through `handle_cleanup_error`. Header restoration and toggling remain on the page. |
| O09 | Inline Escape presses in authorities, Hosen, Marsal, portal, and rescue capabilities filter flows | Single or repeated Escape presses, sometimes followed by raising a filter error. | Mostly propagate errors. Preserve surrounding control flow. |
| O10 | `pages/fleet_dashboard/main_dashboard_page.py:1281` `dismiss_tooltip` | Sends Escape, hovers fleet-specific elements, moves the pointer, and polls until the tooltip disappears or the deadline expires. | Collects cleanup errors and raises immediately if the browser is closed. Keep fleet tooltip logic on the fleet page; use the shared action for its Escape presses. |
| O11 | `core/portal/page.py:181` `_dismiss_powerbi_refresh_popup`; credit consumption `_close_info_popup`; portal OAuth popup handling | Specialized close controls for a refresh popup, an information popup, and authentication popups. | Retain as documented specialized behavior. These do not close generic menus or backdrops. |

## 3. Input filling

Target: new `core/components/input.py`, public `fill_input`. No existing component owns generic input filling.

| ID | Existing implementation | Field lookup | Entry and submission |
| --- | --- | --- | --- |
| I01 | `pages/alerts_analysis/population_page.py:1662` `_fill_input`, `:1671` `_fill_exact`, `:1682` `_commit_field` | Hebrew accessible-label prefix, optionally combined with an English prefix; exact-label variant also exists. | Dismiss overlay, wait for visibility, force-click, fill, press Enter, dismiss overlay. |
| I02 | `pages/status_picture/status_picture_page.py:691` `_fill_input`, `:704` `_commit_field` | Single accessible-label prefix. | Same entry and submission as I01. |
| I03 | `pages/credit_consumption/credit_consumption_page.py:686` `_fill_input` | Hebrew or English accessible-label prefix. | Returns without changes if the field is not visible within 1,000 ms, with retries. Otherwise same as I01. |
| I04 | `pages/public_inquiries/page.py:3512` `_fill_date_input` | Bilingual date input resolved by the page. Returns `False` if absent. | Force-click, fill, press Tab, then resolve the field again because the dashboard may replace it. Converts interaction errors to `ReadError`. Returns `True`. Does not dismiss overlays. |
| I05 | `pages/hosen_status/page.py:2024` `_fill_date_textbox` | Resolves a date textbox by label on each of up to two attempts; raises `KeyError` if absent. | Force-click and fill; press Enter with a 3,000 ms timeout. On failure, resolve a fresh field and check its value; retry Enter on that field or send page-level Enter. Settles, checks the value for 8,000 ms, and accepts a matching displayed value. Raises after two unsuccessful attempts. |
| I06 | `pages/marsal/page.py:881` `_write_input` | Receives a field. | Converts the value to text. Returns if a nonempty value is already displayed. Triple-clicks the field center, selects all, types, presses Enter and Escape, and waits for idle. Raises if the field has no bounding box. |
| I07 | `pages/authorities_status/page.py:8044` `_type_into_date` | Receives coordinates relative to the report frame. | Adds the frame offset, triple-clicks, selects all, types, presses Enter and Tab, then settles. Raises if the frame has no bounding box. |
| I08 | `pages/credit_consumption/credit_consumption_page.py:635` `_select_period` | Search field inside the period popup. | Normal click, clear, then type sequentially with a 40 ms delay. |
| I09 | `pages/hosen_status/page.py:419`, `pages/rescue_capabilities/page.py:864`, `pages/authorities_status/page.py:7844` | Inline filter search fields. | Hosen and rescue use forced clicks and forced fills followed by Enter. Authorities fills a search field and later clears it directly. Preserve each caller's exception handling. |
| I10 | `core/components/slicer.py:236` `search`, `:245` `clear_search` | Slicer search parts. | Search waits for visibility, force-clicks, fills, and clicks a submit control between settle callbacks. Clearing skips an already empty field; otherwise clicks Clear or fills an empty value and presses Enter. |
| I11 | Portal login and catalog search in `core/portal/page.py`; secondary authentication fields in `pages/secondary_auth.py` | Authentication and portal navigation fields. | Retain existing portal and authentication flows, including secret redaction. Record them as excluded specialized inputs. |

## 4. KPI reading

Target: existing `core/components/kpi.py`, `KPI`.

| ID | Existing implementation | Current behavior | Return and missing-value behavior |
| --- | --- | --- | --- |
| K01 | `core/components/kpi.py:203` `KPI` | Prefers a button card, then a group, within an optional scope. Reads the last paragraph of a button, or a group's image label, title, or text. Normalizes directional marks, commas, and whitespace. | Text, normalized text, integer or float, or gauge scale. Numeric conversion raises for an empty value. |
| K02 | `core/base_page.py:23` `_read_kpi_value`; `pages/fleet_dashboard/main_dashboard_page.py:174`, `:276`, `:287` | Fleet locates a button on its dashboard. Base page reads the last paragraph and converts directly to `int` after removing commas. Fleet optionally logs the reading. The same base reader supports waiting for updates. | Integer. Invalid text raises. The base reader will delegate through a lazy import of a public KPI function, because the components already import `core/base_page.py`. |
| K03 | `pages/alerts_analysis/population_page.py:494`, `pages/status_picture/status_picture_page.py:467`, `pages/authorities_status/page.py:9174`, `:9215` | Already use `KPI`, sometimes with a scope. | Preserve existing scoped calls and the frame originally supplied to `KPI`. |
| K04 | `pages/credit_consumption/credit_consumption_page.py:949`, `:897`, `:988` | Prefers text from ancestors containing the visual title and a digit, excluding other KPI titles, up to 12 levels. Otherwise selects the closest visible matching button by card title and numeric or percentage kind. Removes currency symbols and limits extraction to 80 characters after a nested card title. | Returns a percentage string, a parsed number, or `None`. Dashboard-level assembly of metric dictionaries remains on the page. |
| K05 | `pages/public_inquiries/page.py:1628`, `:1638` | Reads visible card text and a visible measure image inside a supplied widget, with retries. Visible text wins if they disagree. | Display string or `None`. The page omits missing captions from its result dictionary. |
| K06 | `pages/hosen_status/page.py:1172` `_read_card` | Uses `KPI.card`; prefers an SVG grade, then `KPI.read_text`. Falls back to a marked host and its accessibility snapshot, clearing the mark in `finally`. Also reads trend signals. | Dictionary with title, percentage, and trend, or `None`. Trend interpretation and aggregation remain on the page. |
| K07 | `pages/marsal/page.py:1321-1411` | Uses a named KPI variant when available. Otherwise reads the metric visual, then row text, then up to eight images, then a nearby group. | Number, unparsed token, empty string, or the page's omission sentinel. |
| K08 | `pages/authorities_status/page.py:3417` `_metric_from_visual` | Reads heading visual text with retries on browser errors and assertion errors. Extracts a percentage, a Hebrew text line, or a number. | String; empty string if the section or matching value is absent. |
| K09 | `pages/status_picture/status_picture_page.py:609` `_gauge_scale`, `:632` `_gauge_current` | Reads a gauge image selected by a dashboard-specific label prefix and already uses shared `extract_gauge_scale`. | Gauge scale, integer current value, or `None`. |
| K10 | `pages/rescue_capabilities/page.py:254` `_card_value` | Reads a captured snapshot: finds the smallest visible visual around a matching heading, prefers the callout line, then an SVG integer. | Snapshot-derived value. Migrate generic selection and extraction only where it overlaps with K01; preserve snapshot semantics. |

Zero remains a valid value in every reader that supports numeric values. Do not convert a missing value to zero.

## 5. Secondary authentication

Target: generic dispatch in `core/portal/page.py`, `ReportShell._bypass_secondary_auth`; existing authentication flow remains in `pages/secondary_auth.py`.

| ID | Existing implementation | Current behavior |
| --- | --- | --- |
| A01 | `core/portal/page.py:100` `ReportShell._bypass_secondary_auth` | Default no-op. Called by navigation after opening the report and before waiting for the ready element. |
| A02 | `pages/mass_events/page.py:28`, `pages/life_saving_guidelines/page.py:28`, `pages/maya_system/page.py:28`, `pages/public_shelters/page.py:28` | Four identical overrides call `bypass_secondary_auth(self.page, retry_page=self)`. The dashboards differ only in their other navigation settings. |
| A03 | `pages/secondary_auth.py:216` `bypass_secondary_auth` | Already a single flow. Returns if no secondary prompt exists. Otherwise confirms the dialog, selects the account, enters configured credentials or waits for manual entry, requires manual SMS verification when prompted, and restores the portal tab. |
| A04 | `pages/portal/portal_page.py` | Detects the secondary authentication screen and closes certain OAuth popups. It does not run the secondary sign-in flow. Preserve this distinction. |
| A05 | All other dashboards, including `pages/power_outages/page.py` | Use the default no-op. |

## 6. Private imports from core

| ID | Existing use | Target |
| --- | --- | --- |
| P01 | `pages/authorities_status/page.py:14` imports `_scroll` and `_wait_for_paint` from `core/components/virtual_grid.py`. | Public `scroll_grid(grid, mode) -> bool` and `wait_for_grid_paint(grid) -> None`. |

Authorities calls `_scroll` at lines 10867, 10884, 11042, 11045, 11048, 11050, 11052, 11220, 11232, 11239, 11240, 11245, and 11252, using modes `top`, `down`, `x-start`, and `x`. It calls `_wait_for_paint` at lines 11221, 11234, 11241, 11246, and 11253. The collector in `virtual_grid.py` uses both functions internally.

These were the only private core imports found in `pages/`. Inherited calls such as `self._report_frame()` are existing extension points and remain permitted. The final audit must rescan for direct, aliased, re-exported, module-attribute, and dynamic access.

## 7. Implementation reconciliation

The working tree was rescanned before implementation. The named implementations match the entries above.

| Inline occurrences | Disposition |
| --- | --- |
| Escape presses in authorities, Hosen, Marsal, portal, rescue capabilities, fleet tooltip dismissal, and `core/components/visual_table.py:468` | Migrate to the shared overlay action, preserving the caller's error handling. |
| Grid, chip, dropdown, and SVG group ancestors in authorities, Hosen, Marsal, and fleet | Retain as specialized lookups; they locate controls or subelements rather than generic visual containers. |
| `pages/alerts_analysis/population_page.py:1622` `_node_in_visual` | Retain: checks whether a node belongs to a visual, rather than selecting a visual container. |
| `pages/credit_consumption/credit_consumption_page.py:860` `_button_in_visual` and `pages/fleet_dashboard/main_dashboard_page.py:502` `chart_section` | Migrate the generic visual-container lookup portions. |
| Portal search and secondary authentication inputs | Retain specialized authentication and portal navigation behavior, including secret redaction. |

## 8. Migration status

| Entries | Status |
| --- | --- |
| P01 | Verified offline and live; public functions replace both private imports. |
| O01–O10 | Verified offline and live; all callers use ReportShell overlay dismissal. |
| O11 | Retained; specialized popup controls. |
| I01–I10 | Verified offline and live; all callers use core/components/input.py. |
| I11 | Retained; specialized portal and authentication inputs. |
| V01–V08, V10–V14 | Verified offline and live; callers use find_visual_container. |
| V09 | Retained specialized chart selection; delegates generic lookups to find_visual_container. |
| V15 | Verified offline and live; generic authorities, credit, and fleet lookups migrated. Specialized grid, chip, dropdown, SVG, and membership checks retained as recorded in section 7. |
| K01–K10 | Verified offline and live; generic readers use core/components/kpi.py, and existing shared KPI calls remain unchanged. |
| A01–A05 | Verified offline and live; the four gated dashboards keep their pre-existing setup errors. Four gated dashboards register the existing flow, and other dashboards retain the default no-op. |

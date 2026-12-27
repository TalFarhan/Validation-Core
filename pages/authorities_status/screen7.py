"""Authorities Status report — Screen 7."""

from __future__ import annotations

import re
import time
from collections.abc import Sequence
from playwright.sync_api import Locator, expect
from core.components.virtual_grid import collect_virtualized_rows
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, restore_read_state, save_read_state

from pages.authorities_status.common import (
    AuthoritiesStatusCommon,
    HEBREW,
    fold_quotes,
    load_script,
    measure_text,
    plain,
    quote_spellings,
    summary_mapping,
)


HOLIDAY_AUTHORITY_COUNT_JS = load_script("screen7/holiday_authority_count.js")
BRACKET_NEAR_LABEL_JS = load_script("screen7/bracket_near_label.js")
HEADER_CANDIDATE_TEXTS_JS = load_script("screen7/header_candidate_texts.js")
MARK_HEADER_VISUAL_JS = load_script("screen7/mark_header_visual.js")
READ_HEADER_VIEWPORT_JS = load_script("screen7/read_header_viewport.js")
READ_LABELED_BARS_JS = load_script("screen7/read_labeled_bars.js")
COLUMN_BAND_BELOW_TAB_JS = load_script("screen7/column_band_below_tab.js")
COLUMN_PAIRS_IN_VISUAL_JS = load_script("screen7/column_pairs_in_visual.js")
DESCRIBE_GAP_CHART_JS = load_script("screen7/describe_gap_chart.js")



class AuthoritiesStatusScreen7(AuthoritiesStatusCommon):
    def _open_tab_chart(self) -> Locator:
        """Lowest visual in the open bottom tab that is not already a data grid.

        The alerts chart is a bar visual, not an ``svg`` the report frame
        can see, and it is wider than the Show-as-a-table candidate cap.
        A container that already holds a grid is the compliance table or
        the daily trend, not that chart.
        """
        frame = self._report_frame()
        nodes = frame.locator("[class*='visualContainer']")
        best: Locator | None = None
        best_y = -1.0
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 40)),
            description='AuthoritiesStatusPage._open_tab_chart: read for nodes',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                box = None
            def _read_attempt_E141(_retry_step):
                nonlocal box
                if not node.is_visible():
                    return ("continue", None)
                box = node.bounding_box()
            _read_signal_E141 = self.retry_with_backoff(_read_attempt_E141, description='AuthoritiesStatusPage._open_tab_chart: read for node', retry_on=(PlaywrightError,))
            if _read_signal_E141 is not None:
                if _read_signal_E141[0] == 'continue':
                    continue
            if box is None or box["width"] < 280 or box["height"] < 160:
                continue
            grids = node.locator("[role='grid'], [role='table'], [role='treegrid']")
            grid_count = self.retry_with_backoff(
                lambda _retry_step: (min(grids.count(), 6)),
                description='AuthoritiesStatusPage._open_tab_chart: read for grids',
                retry_on=(PlaywrightError,),
            )
            has_grid = False
            for grid_index in range(grid_count):
                grid = grids.nth(grid_index)
                if self.retry_with_backoff(lambda _retry_step: (grid.is_visible()), description='AuthoritiesStatusPage._open_tab_chart: read for grid', retry_on=(PlaywrightError,)):
                    has_grid = True
                    break
            if has_grid:
                continue
            if box["y"] > best_y:
                best_y = box["y"]
                best = node
        if best is None:
            raise AssertionError("alerts chart was not visible")
        return best

    def open_screen_7(self, title: str) -> None:
        """Open Screen 7 from the golden title."""
        self.open_screen_by_title(title)

    def _click_named(self, label: str) -> None:
        """Click a visible tab, button, or text node named ``label``."""
        frame = self._report_frame()
        for variant in quote_spellings(str(label)):
            for role in ("tab", "button", "option", "menuitem", "link"):
                node = frame.get_by_role(role, name=variant, exact=False)
                try:
                    if node.count() > 0 and node.first.is_visible():
                        node.first.click(force=True, timeout=self.timeout)
                        return
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"AuthoritiesStatusPage._click_named: read for label={redact_read_error(label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            node = frame.get_by_text(variant, exact=True)
            try:
                if node.count() > 0 and node.first.is_visible():
                    node.first.click(force=True, timeout=self.timeout)
                    return
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._click_named: read for label={redact_read_error(label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        raise AssertionError(f"Control {label!r} was not visible")

    def _confirm_label(self, label: str) -> str:
        """Return ``label`` once a quote-variant of it is visible."""
        node = self._visible_text(str(label))
        if node is None:
            node = self._first_visible_phrase(quote_spellings(str(label)))
        if node is None:
            raise AssertionError(f"Control {label!r} was not visible")
        return plain(str(label))

    def _holiday_authority_count(self, blob: str) -> str:
        """Count in the 'holiday or Sabbath' caption under the survey card.

        The caption is a sibling of the ``1/14`` line, so the card visual's
        own text often stops at that fraction.
        """
        script = HOLIDAY_AUTHORITY_COUNT_JS
        texts = [re.sub(r"\s+", " ", plain(blob))]
        for frame in self.page.frames:
            found = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(script) or []),
                description=f"AuthoritiesStatusPage._holiday_authority_count: read for blob={redact_read_error(blob)}",
                retry_on=(PlaywrightError,),
            )
            if isinstance(found, list):
                texts.extend(str(item) for item in found)
        patterns = (
            r"מתוך\S*\s+(\d+)\s+רשויות",
            r"(\d+)\s+מתוך\S*\s+רשויות",
            r"מתוך\S*\s+(\d+)",
            r"(\d+)\s+מתוך",
        )
        ranked = sorted(
            texts,
            key=lambda text: ("שבת" in text or "חג" in text, "רשויות" in text),
            reverse=True,
        )
        for text in ranked:
            if "שבת" not in text and "חג" not in text:
                continue
            for pattern in patterns:
                match = re.search(pattern, text)
                if match:
                    return match.group(1)
            digit = re.search(r"\d+", text)
            if digit and "רשויות" in text:
                return digit.group(0)
        return ""

    def _bracket_near_label(self, label: str) -> str:
        """Bracketed caption closest to ``label``, such as a policy card."""
        script = BRACKET_NEAR_LABEL_JS
        frames = sorted(
            self.page.frames,
            key=lambda frame: "sandbox" not in (frame.url or "").lower(),
        )
        for frame in frames:
            picked = self.retry_with_backoff(
                lambda _retry_step: (plain(frame.evaluate(script, label) or "")),
                description=f"AuthoritiesStatusPage._bracket_near_label: read for label={redact_read_error(label)}",
                retry_on=(PlaywrightError,),
            )
            if picked.startswith("["):
                return picked
        return ""

    def _named_control(self, label: str) -> Locator | None:
        """Visible tab, button, or text node named ``label``.

        The lookup order matches ``_click_named``. A selected tab wins
        when ``aria-selected`` is present.
        """
        frame = self._report_frame()
        fallback: Locator | None = None
        for variant in quote_spellings(str(label)) or (str(label),):
            for role in ("tab", "button", "option", "menuitem", "link"):
                nodes = frame.get_by_role(role, name=variant, exact=False)
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(nodes.count(), 8)),
                    description=f"AuthoritiesStatusPage._named_control: read for label={redact_read_error(label)}",
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    node = nodes.nth(index)
                    if False:  # Keep callback assignments local to the enclosing function.
                        selected_attr = None
                    def _read_attempt_E331(_retry_step):
                        nonlocal selected_attr
                        if not node.is_visible():
                            return ("continue", None)
                        selected_attr = node.get_attribute("aria-selected")
                    _read_signal_E331 = self.retry_with_backoff(_read_attempt_E331, description=f"AuthoritiesStatusPage._named_control: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,))
                    if _read_signal_E331 is not None:
                        if _read_signal_E331[0] == 'continue':
                            continue
                    if selected_attr == "true":
                        return node
                    if fallback is None:
                        fallback = node
            if fallback is not None:
                return fallback
            text = frame.get_by_text(variant, exact=True)
            found = self._first_visible_node(text)
            if found is not None:
                return found
        return fallback

    def _required_header_keys(self, headers: Sequence[str] | None) -> list[str]:
        """Schema headers that must appear together. ``רשות`` is not enough."""
        skip = {"רשות", "type", "title", "tab_name", "active_tab"}
        required: list[str] = []
        for header in headers or []:
            key = str(header)
            if key in skip or key in required:
                continue
            required.append(key)
        return required

    def _header_key_folds(self, header: str) -> set[str]:
        """Folded forms of one schema header, including its spaced label."""
        folds = self._header_folds(str(header))
        folds.update(self._header_folds(self._filter_role_name(str(header))))
        folds.discard("")
        return folds

    def _header_line_pattern(self, header: str) -> re.Pattern[str]:
        """Line-anchored text of one schema header, spaced or underscored."""
        labels: list[str] = []
        for label in (str(header), self._filter_role_name(str(header))):
            cleaned = " ".join(label.split())
            if cleaned and cleaned not in labels:
                labels.append(cleaned)
        body = "|".join(re.escape(label) for label in labels)
        return re.compile(rf"(?:^|\n)\s*(?:{body})\s*(?:\n|$)")

    def _visible_header_folds(self, root: Locator) -> set[str]:
        """Folded visible column headers inside ``root``."""
        found: set[str] = set()
        nodes = root.get_by_role("columnheader")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 40)),
            description=f"AuthoritiesStatusPage._visible_header_folds: read for root={redact_read_error(root)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                raw = None
            def _read_attempt_E333(_retry_step):
                nonlocal raw
                if not node.is_visible():
                    return ("continue", None)
                raw = node.inner_text(timeout=500) or ""
            _read_signal_E333 = self.retry_with_backoff(_read_attempt_E333, description=f"AuthoritiesStatusPage._visible_header_folds: read for root={redact_read_error(root)}", retry_on=(PlaywrightError,))
            if _read_signal_E333 is not None:
                if _read_signal_E333[0] == 'continue':
                    continue
            found.update(self._header_folds(raw))
        found.discard("")
        return found

    def _folds_cover_headers(self, found: set[str], headers: Sequence[str] | None) -> bool:
        """True when ``found`` includes every schema header except ``רשות``."""
        required = self._required_header_keys(headers)
        if not required:
            return False
        for header in required:
            if not (self._header_key_folds(header) & found):
                return False
        return True

    def _visible_data_grids(self, root: Locator) -> list[Locator]:
        """Visible grid, table, and treegrid nodes inside ``root``."""
        found: list[Locator] = []
        nodes = root.locator("[role='grid'], [role='table'], [role='treegrid']")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 40)),
            description=f"AuthoritiesStatusPage._visible_data_grids: read for root={redact_read_error(root)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if self.retry_with_backoff(lambda _retry_step: (node.is_visible()), description=f"AuthoritiesStatusPage._visible_data_grids: read for root={redact_read_error(root)}", retry_on=(PlaywrightError,)):
                found.append(node)
        return found

    def _box_covers_tab(self, region: dict, box: dict) -> bool:
        """True when ``region`` is a page-level ancestor of the tab."""
        tab_bottom = box["y"] + box["height"]
        return region["y"] < box["y"] - 120 and region["y"] + region["height"] > tab_bottom

    def _tab_box_and_scope(self, tab_name: str) -> tuple[dict | None, Locator | None]:
        """Selected tab box, and a panel scope that is not a page ancestor.

        The report frame is the scope when the tab has no tighter panel.
        """
        frame = self._report_frame()
        selected = self._named_control(tab_name)
        if selected is None:
            return None, None
        box = self.retry_with_backoff(
            lambda _retry_step: (selected.bounding_box()),
            description=f"AuthoritiesStatusPage._tab_box_and_scope: read for tab_name={redact_read_error(tab_name)}",
            retry_on=(PlaywrightError,),
        )
        if box is None:
            return None, None
        scope: Locator = frame
        controls = self.retry_with_backoff(
            lambda _retry_step: (selected.get_attribute("aria-controls") or ""),
            description=f"AuthoritiesStatusPage._tab_box_and_scope: read for tab_name={redact_read_error(tab_name)}",
            retry_on=(PlaywrightError,),
        )
        control_id = controls.split()[0] if controls.split() else ""
        if not control_id:
            return box, scope
        safe = control_id.replace("\\", "\\\\").replace("'", "\\'")
        panel = frame.locator(f"[id='{safe}']")
        if self.retry_with_backoff(lambda _retry_step: (panel.count() > 0 and panel.first.is_visible()), description=f"AuthoritiesStatusPage._tab_box_and_scope: read for tab_name={redact_read_error(tab_name)}", retry_on=(PlaywrightError,)):
            region = panel.first.bounding_box()
            if region is not None and not self._box_covers_tab(region, box):
                scope = panel.first
        return box, scope

    def _await_tab_measure_grid(
        self, tab_name: str, distinctive: set[str]
    ) -> Locator | None:
        """Visible tab grid whose headers include the golden measure.

        A grid that only shows ``סה\"כ אירועים`` is not a match. The wait
        stays inside the page timeout.
        """
        deadline = time.monotonic() + self.timeout / 1000
        while True:
            for visual in self._visuals_under_tab(tab_name):
                for role in ("grid", "table", "treegrid"):
                    nodes = visual.get_by_role(role)
                    count = self.retry_with_backoff(
                        lambda _retry_step: (min(nodes.count(), 8)),
                        description=f"AuthoritiesStatusPage._await_tab_measure_grid: read for tab_name={redact_read_error(tab_name)}",
                        retry_on=(PlaywrightError,),
                    )
                    for index in range(count):
                        candidate = nodes.nth(index)
                        if self.retry_with_backoff(lambda _retry_step: (not candidate.is_visible()), description=f"AuthoritiesStatusPage._await_tab_measure_grid: read for tab_name={redact_read_error(tab_name)}", retry_on=(PlaywrightError,)):
                            continue
                        if self._grid_matches_distinctive(candidate, distinctive):
                            return candidate
            if time.monotonic() >= deadline:
                return None
            self.page.wait_for_timeout(250)

    def _visuals_under_tab(self, tab_name: str) -> list[Locator]:
        """Visible visuals under the tab, closest first.

        A container whose box covers the tab from above is skipped. The
        report frame itself is not a visual.
        """
        box, scope = self._tab_box_and_scope(tab_name)
        if box is None or scope is None:
            return []
        containers = scope.locator("[class*='visualContainer']")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(containers.count(), 40)),
            description=f"AuthoritiesStatusPage._visuals_under_tab: read for tab_name={redact_read_error(tab_name)}",
            retry_on=(PlaywrightError,),
        )
        tab_bottom = box["y"] + box["height"]
        tab_right = box["x"] + box["width"]
        ranked: list[tuple[float, int, Locator]] = []
        for index in range(count):
            node = containers.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                region = None
            def _read_attempt_E342(_retry_step):
                nonlocal region
                if not node.is_visible():
                    return ("continue", None)
                region = node.bounding_box()
            _read_signal_E342 = self.retry_with_backoff(_read_attempt_E342, description=f"AuthoritiesStatusPage._visuals_under_tab: read for tab_name={redact_read_error(tab_name)}", retry_on=(PlaywrightError,))
            if _read_signal_E342 is not None:
                if _read_signal_E342[0] == 'continue':
                    continue
            if region is None or self._box_covers_tab(region, box):
                continue
            below = region["y"] >= tab_bottom - 8
            overlaps_x = (
                region["x"] < tab_right + 8 and region["x"] + region["width"] > box["x"] - 8
            )
            if below:
                if not overlaps_x:
                    continue
            elif region["y"] + region["height"] < tab_bottom - 4 or not overlaps_x:
                continue
            ranked.append((max(0.0, region["y"] - tab_bottom), index, node))
        ranked.sort(key=lambda item: (item[0], item[1]))
        return [node for _, _, node in ranked]

    def _node_covers_headers(self, root: Locator, headers: Sequence[str] | None) -> bool:
        """True when visible column headers in ``root`` cover ``headers``."""
        return self._folds_cover_headers(self._visible_header_folds(root), headers)

    def _read_target_for_headers(
        self, root: Locator, headers: Sequence[str] | None
    ) -> Locator | None:
        """Grid to read inside a visual that covers ``headers``.

        A single child grid that covers the set is that grid. When several
        children cover it, the smallest one is the matrix and the wrapper
        is not. When the headers are split across children, the visual
        itself is the read target.
        """
        if not self._node_covers_headers(root, headers):
            return None
        covering = [
            grid
            for grid in self._visible_data_grids(root)
            if grid != root and self._node_covers_headers(grid, headers)
        ]
        best: Locator | None = None
        best_area: float | None = None
        for grid in covering:
            region = self.retry_with_backoff(
                lambda _retry_step: (grid.bounding_box()),
                description=f"AuthoritiesStatusPage._read_target_for_headers: read for root={redact_read_error(root)}, headers={redact_read_error(headers)}",
                retry_on=(PlaywrightError,),
            )
            if region is None:
                continue
            area = float(region["width"] * region["height"])
            if best_area is None or area < best_area:
                best = grid
                best_area = area
        if best is not None:
            return best
        return root

    def _active_tab_root(
        self, tab_name: str, headers: Sequence[str] | None = None
    ) -> Locator | None:
        """Smallest visual under the tab that shows every schema header except ``רשות``.

        The report frame is not this region. A container whose top sits
        above the tab and whose box also covers the tab is a page-level
        ancestor and is skipped. A shared panel is not returned merely
        because it contains a grid. Headers may be split across child
        grids. Among visuals in the closest band under the tab, the
        smallest one wins.
        """
        box, _scope = self._tab_box_and_scope(tab_name)
        if box is None:
            return None
        tab_bottom = box["y"] + box["height"]
        ranked: list[tuple[float, float, Locator]] = []
        for node in self._visuals_under_tab(tab_name):
            if not self._node_covers_headers(node, headers):
                continue
            region = self.retry_with_backoff(
                lambda _retry_step: (node.bounding_box()),
                description=f"AuthoritiesStatusPage._active_tab_root: read for tab_name={redact_read_error(tab_name)}",
                retry_on=(PlaywrightError,),
            )
            if region is None:
                continue
            gap = max(0.0, region["y"] - tab_bottom)
            area = float(region["width"] * region["height"])
            ranked.append((gap, area, node))
        if not ranked:
            return None
        closest = min(item[0] for item in ranked)
        near = [item for item in ranked if item[0] <= closest + 24]
        near.sort(key=lambda item: item[1])
        return near[0][2]

    def _covering_grid_below_tab(
        self, tab_name: str, headers: Sequence[str] | None
    ) -> Locator | None:
        """Closest covering grid below the tab when no visual container qualifies.

        A grid elsewhere in the frame is not selected. The smallest grid
        in the closest band wins, so a page-level wrapper loses.
        """
        box, _scope = self._tab_box_and_scope(tab_name)
        if box is None:
            return None
        tab_bottom = box["y"] + box["height"]
        tab_right = box["x"] + box["width"]
        ranked: list[tuple[float, float, Locator]] = []
        for grid in self._visible_data_grids(self._report_frame()):
            if not self._node_covers_headers(grid, headers):
                continue
            region = self.retry_with_backoff(
                lambda _retry_step: (grid.bounding_box()),
                description=f"AuthoritiesStatusPage._covering_grid_below_tab: read for tab_name={redact_read_error(tab_name)}",
                retry_on=(PlaywrightError,),
            )
            if region is None or self._box_covers_tab(region, box):
                continue
            overlaps_x = (
                region["x"] < tab_right + 8 and region["x"] + region["width"] > box["x"] - 8
            )
            if not overlaps_x or region["y"] + region["height"] < tab_bottom - 4:
                continue
            gap = max(0.0, region["y"] - tab_bottom)
            area = float(region["width"] * region["height"])
            ranked.append((gap, area, grid))
        if not ranked:
            return None
        closest = min(item[0] for item in ranked)
        near = [item for item in ranked if item[0] <= closest + 24]
        near.sort(key=lambda item: item[1])
        return near[0][2]

    def _tab_has_visual(self, tab_name: str) -> bool:
        """True when a visual sits under the tab, before its grid has painted."""
        return bool(self._visuals_under_tab(tab_name))

    def _mark_tab_visuals(self, tab_name: str) -> Locator | None:
        """Mark visuals under the tab so a later wait stays inside them."""
        frame = self._report_frame()
        self.retry_with_backoff(
            lambda _retry_step: (frame.locator("[data-authorities-tab-visual]").evaluate_all(
                "(els) => els.forEach((el) => el.removeAttribute('data-authorities-tab-visual'))"
            )),
            description=f"AuthoritiesStatusPage._mark_tab_visuals: read for tab_name={redact_read_error(tab_name)}",
            retry_on=(PlaywrightError,),
        )
        marked = 0
        for node in self._visuals_under_tab(tab_name):
            _read_state_E347 = {}
            def _read_attempt_E347(_retry_step):
                nonlocal marked
                if _read_state_E347:
                    if 'marked' in _read_state_E347:
                        marked = restore_read_state(_read_state_E347['marked'])
                else:
                    _read_state_E347['__saved__'] = True
                    try:
                        _read_state_E347['marked'] = save_read_state(marked)
                    except NameError:
                        pass  # The variable is initialized by this read.
                node.evaluate("(el) => el.setAttribute('data-authorities-tab-visual', '1')")
                marked += 1
            self.retry_with_backoff(_read_attempt_E347, description=f"AuthoritiesStatusPage._mark_tab_visuals: read for tab_name={redact_read_error(tab_name)}", retry_on=(PlaywrightError,))
        if marked == 0:
            return None
        return frame.locator("[data-authorities-tab-visual]")

    def _await_active_tab_root(
        self, tab_name: str, headers: Sequence[str] | None
    ) -> Locator | None:
        """Wait inside the page timeout for one grid under ``tab_name``.

        The grid must show every schema header except ``רשות``. The report
        frame is not scanned. One matching header does not end the wait.
        """
        required = self._required_header_keys(headers)
        scope = self._mark_tab_visuals(tab_name)
        if scope is None or not required:
            return None
        grid = scope.locator("[role='grid'], [role='table'], [role='treegrid']")
        frame = self._report_frame()
        for header in required:
            grid = grid.filter(
                has=frame.get_by_role("columnheader").filter(
                    has_text=self._header_line_pattern(header)
                )
            )
        self.retry_with_backoff(
            lambda _retry_step: (expect(grid.first).to_be_visible(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._await_active_tab_root: read for tab_name={redact_read_error(tab_name)}",
            retry_on=(PlaywrightError, AssertionError,),
        )
        return self._active_tab_root(tab_name, headers)

    def _distinctive_headers(self, schema: dict) -> set[str]:
        """Folded headers that are not an identity field. A null leaf is skipped."""
        if not isinstance(schema, dict):
            return set()
        identity = set(self._identity_keys(schema))
        found: set[str] = set()
        for key, value in schema.items():
            if key in identity or value is None:
                continue
            if key in {"type", "title", "tab_name", "active_tab"}:
                continue
            found.update(self._header_folds(str(key)))
            found.update(self._header_folds(self._filter_role_name(str(key))))
        found.discard("")
        return found

    def _header_candidate_texts(self, root: Locator) -> list[str]:
        """Header texts inside ``root``, including a group header above the body."""
        texts = self.retry_with_backoff(
            lambda _retry_step: (root.evaluate(
                HEADER_CANDIDATE_TEXTS_JS
            )),
            description=f"AuthoritiesStatusPage._header_candidate_texts: read for root={redact_read_error(root)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(texts, list):
            return []
        return [str(item) for item in texts if item]

    def _grid_matches_distinctive(self, grid: Locator, wanted: set[str]) -> bool:
        """True when this grid shows one non-identity header."""
        for text in self._header_candidate_texts(grid):
            if wanted & self._header_folds(text):
                return True
        return False

    def _mark_header_visual(self, schema: dict) -> Locator | None:
        """Mark the visual that contains one distinctive header.

        The header may sit above the grid role. A container that holds
        several grids is skipped, so a page-level ancestor cannot select
        the compliance table.
        """
        frame = self._report_frame()
        self.retry_with_backoff(
            lambda _retry_step: (frame.locator("[data-authorities-header-visual]").evaluate_all(
                "(els) => els.forEach((el) => el.removeAttribute('data-authorities-header-visual'))"
            )),
            description=f"AuthoritiesStatusPage._mark_header_visual: read for schema={redact_read_error(schema)}",
            retry_on=(PlaywrightError,),
        )
        identity = set(self._identity_keys(schema))
        labels: list[str] = []
        for key, value in schema.items():
            if key in identity or value is None:
                continue
            if key in {"type", "title", "tab_name", "active_tab"}:
                continue
            label = self._filter_role_name(str(key))
            if label and label not in labels:
                labels.append(label)
        for label in labels:
            nodes = frame.get_by_text(label, exact=False)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(nodes.count(), 8)),
                description=f"AuthoritiesStatusPage._mark_header_visual: read for schema={redact_read_error(schema)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = nodes.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    shown = None
                def _read_attempt_E355(_retry_step):
                    nonlocal shown
                    if not node.is_visible():
                        return ("continue", None)
                    shown = fold_quotes(node.inner_text(timeout=500) or "")
                _read_signal_E355 = self.retry_with_backoff(_read_attempt_E355, description=f"AuthoritiesStatusPage._mark_header_visual: read for schema={redact_read_error(schema)}", retry_on=(PlaywrightError,))
                if _read_signal_E355 is not None:
                    if _read_signal_E355[0] == 'continue':
                        continue
                if shown and len(shown) > len(label) + 24:
                    continue
                if shown and not (self._header_folds(shown) & self._header_folds(label)):
                    continue
                marked = self.retry_with_backoff(
                    lambda _retry_step: (node.evaluate(
                        MARK_HEADER_VISUAL_JS
                    )),
                    description=f"AuthoritiesStatusPage._mark_header_visual: read for schema={redact_read_error(schema)}",
                    retry_on=(PlaywrightError,),
                )
                if not marked:
                    continue
                chosen = frame.locator("[data-authorities-header-visual='1']")
                if self.retry_with_backoff(lambda _retry_step: (chosen.count() > 0 and chosen.first.is_visible()), description=f"AuthoritiesStatusPage._mark_header_visual: read for schema={redact_read_error(schema)}", retry_on=(PlaywrightError,)):
                    return chosen.first
        return None

    def _visual_for_headers(self, schema: dict) -> Locator | None:
        """Grid whose headers include a non-identity schema column.

        A grid that only shares an identity field such as ``רשות`` is not
        eligible. One matching header is enough, including a group header
        in the top band that is not ``role=columnheader``.
        """
        wanted = self._distinctive_headers(schema)
        if not wanted:
            return None
        frame = self._report_frame()
        marked = self._mark_header_visual(schema)
        if marked is not None:
            return marked
        for role in ("grid", "table", "treegrid"):
            nodes = frame.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(nodes.count(), 40)),
                description=f"AuthoritiesStatusPage._visual_for_headers: read for schema={redact_read_error(schema)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                grid = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not grid.is_visible()), description=f"AuthoritiesStatusPage._visual_for_headers: read for schema={redact_read_error(schema)}", retry_on=(PlaywrightError,)):
                    continue
                if self._grid_matches_distinctive(grid, wanted):
                    return grid
        return None

    def _schema_key_for_header(self, label: str, schema: dict) -> str:
        """Schema key whose folded header equals ``label``."""
        folds = self._header_folds(label)
        if not folds or not isinstance(schema, dict):
            return ""
        for key, value in schema.items():
            if isinstance(value, (dict, list)):
                continue
            if key in {"type", "title", "tab_name", "active_tab"}:
                continue
            key_folds = self._header_folds(str(key)) | self._header_folds(
                self._filter_role_name(str(key))
            )
            if folds & key_folds:
                return str(key)
        return ""

    def _read_header_viewport(self, visual: Locator, schema: dict) -> list[dict]:
        """One viewport. The row header is the identity, not the first measure."""
        payload = self.retry_with_backoff(
            lambda _retry_step: (visual.evaluate(
                READ_HEADER_VIEWPORT_JS
            )),
            description=f"AuthoritiesStatusPage._read_header_viewport: read for visual={redact_read_error(visual)}, schema={redact_read_error(schema)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(payload, list) or not payload:
            return []
        id_keys = self._identity_keys(schema)
        id_key = id_keys[0] if id_keys else ""
        distinctive = [
            key
            for key, value in schema.items()
            if key not in set(id_keys)
            and value is not None
            and key not in {"type", "title", "tab_name", "active_tab"}
        ]
        found: list[dict] = []
        if payload and isinstance(payload[0], dict):
            for item in payload:
                built: dict[str, str] = {}
                row_headers = item.get("rowHeaders") or []
                cells = item.get("cells") or []
                headers = list(item.get("headers") or [])
                if row_headers and id_key:
                    built[id_key] = plain(row_headers[0])
                if headers and id_key:
                    first_key = self._schema_key_for_header(str(headers[0]), schema)
                    if first_key == id_key:
                        headers = headers[1:]
                for index, cell in enumerate(cells):
                    label = headers[index] if index < len(headers) else ""
                    key = self._schema_key_for_header(str(label), schema)
                    if not key and len(cells) == 1 and len(distinctive) == 1:
                        key = distinctive[0]
                    if key and key != id_key and key not in built:
                        built[key] = plain(cell)
                if any(plain(value) for value in built.values()):
                    found.append(self._align_record(built, schema))
            return found
        header_index = None
        for index, line in enumerate(payload):
            if not isinstance(line, list):
                continue
            folded = set()
            for cell in line:
                folded.update(self._header_folds(str(cell)))
            if folded & self._distinctive_headers(schema):
                header_index = index
                break
        if header_index is None:
            return []
        headers = [str(cell) for cell in payload[header_index]]
        for line in payload[header_index + 1 :]:
            if not isinstance(line, list):
                continue
            built = {}
            offset = 0
            if line and id_key and not measure_text(str(line[0])):
                built[id_key] = plain(line[0])
                offset = 1
            values = line[offset:]
            measure_headers = headers[offset:] if offset else headers
            if headers and id_key and self._schema_key_for_header(headers[0], schema) == id_key:
                measure_headers = headers[1:]
            for index, cell in enumerate(values):
                label = measure_headers[index] if index < len(measure_headers) else ""
                key = self._schema_key_for_header(str(label), schema)
                if not key and len(values) == 1 and len(distinctive) == 1:
                    key = distinctive[0]
                if key and key != id_key and key not in built:
                    built[key] = plain(cell)
            if any(plain(value) for value in built.values()):
                found.append(self._align_record(built, schema))
        return found

    def _read_header_rows(self, visual: Locator, schema: dict) -> list[dict]:
        """Body rows of ``visual``. A single body row is kept."""
        id_keys = self._identity_keys(schema)
        id_key = id_keys[0] if id_keys else ""

        def read_view(current: Locator) -> list[dict]:
            return self._read_header_viewport(current, schema)

        self.retry_with_backoff(
            lambda _retry_step: (visual.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._read_header_rows: read for visual={redact_read_error(visual)}, schema={redact_read_error(schema)}",
            retry_on=(PlaywrightError,),
        )
        return collect_virtualized_rows(
            visual,
            read_view,
            lambda row: plain(row.get(id_key, ""))
            or "\x1f".join(str(value) for value in row.values()),
            timeout_ms=self.timeout,
        )

    def _measure_keys(self, schema: dict) -> list[str]:
        """Schema columns that are neither identity nor a null leaf."""
        if not isinstance(schema, dict):
            return []
        identity = set(self._identity_keys(schema))
        return [
            str(key)
            for key, value in schema.items()
            if key not in identity
            and value is not None
            and key not in {"type", "title", "tab_name", "active_tab"}
        ]

    def _rows_carry_measure(self, rows: list, schema: dict) -> bool:
        """True when one row aligns onto a non-empty distinctive measure."""
        keys = self._measure_keys(schema)
        if not keys:
            return bool(rows)
        for row in rows:
            if not isinstance(row, dict):
                continue
            aligned = self._align_record(row, schema)
            if any(plain(aligned.get(key, "")) for key in keys):
                return True
        return False

    def _rows_with_measure(self, rows: list, schema: dict) -> list[dict]:
        """Export rows that carry the distinctive measure.

        A row header kept as ``_label`` is copied onto the identity key.
        A grid that only shares ``רשות`` is dropped.
        """
        if not isinstance(schema, dict):
            return [row for row in rows if isinstance(row, dict)]
        identity = self._identity_keys(schema)
        identity_key = identity[0] if identity else ""
        promoted: list[dict] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            item = dict(row)
            label = plain(item.get("_label", ""))
            if identity_key and label and not self._row_is_detail(item, schema):
                item[identity_key] = label
            promoted.append(item)
        return [row for row in promoted if self._rows_carry_measure([row], schema)]

    def _read_total(self, raw_rows: list[dict], schema: dict) -> dict:
        """Totals mapping beside a detail table."""
        summary = summary_mapping(raw_rows)
        aligned = self._align_record(summary, schema)
        if any(plain(value) for value in aligned.values()):
            return aligned
        if raw_rows:
            return self._align_record(raw_rows[-1], schema)
        return aligned

    def _read_section(self, key: str, expected: dict, block: dict) -> dict:
        """A titled section, optional active tab, table, and totals."""
        found: dict = {}
        section_title = expected.get("title") if isinstance(expected.get("title"), str) else None
        if section_title:
            self._confirm_label(section_title)
        active = expected.get("active_tab")
        if isinstance(active, str) and active:
            self._click_named(active)
            self.wait_for_block_idle()
        secondary = expected.get("secondary_tab")
        if isinstance(secondary, str) and secondary:
            found["secondary_tab"] = self._confirm_label(secondary)
        raw_rows: list[dict] = []
        if isinstance(expected.get("table_data"), list):
            if section_title or active:
                grid = self._grid_for_headers(
                    list(expected["table_data"][0].keys())
                    if expected["table_data"] and isinstance(expected["table_data"][0], dict)
                    else []
                )
                if grid is not None:
                    raw_rows = collect_virtualized_rows(
                        grid,
                        self._read_screen3_visible,
                        lambda row: "\x1f".join(str(value) for value in row.values()),
                        timeout_ms=self.timeout,
                    )
            if not raw_rows:
                host = (
                    self._visual_for_phrase(quote_spellings(section_title))
                    if section_title
                    else None
                )
                visual = host if host is not None else self._menu_host()
                if self._grid_for_headers(
                    list(expected["table_data"][0].keys())
                    if expected["table_data"] and isinstance(expected["table_data"][0], dict)
                    else []
                ) is None:
                    raw_rows = self._read_menu_rows(visual, key)
            schema = expected["table_data"][0] if expected["table_data"] else {}
            details = raw_rows
            if isinstance(schema, dict) and self._identity_keys(schema):
                details = [row for row in raw_rows if self._row_is_detail(row, schema)]
            if expected["table_data"] and not details:
                raise AssertionError(f"{key}.table_data: table returned no rows")
            found["table_data"] = [
                self._align_record(row, schema) for row in details if isinstance(schema, dict)
            ]
        if isinstance(expected.get("total"), dict):
            found["total"] = self._read_total(raw_rows, expected["total"])
        for child, child_expected in expected.items():
            if child in {"title", "active_tab", "secondary_tab", "table_data", "total", "type"}:
                continue
            if child_expected is None:
                continue
            found[child] = self._read_block_value(child, child_expected, block)
        return found

    def _read_labeled_bars(self, schema: dict) -> list[dict]:
        """Category and value pairs painted as columns when the tab has no grid.

        A column's accessible name is the category plus its value. An axis
        caption with no column is zero.
        """
        identities = self._identity_keys(schema)
        if len(identities) != 1:
            return []
        label_key = identities[0]
        value_key = next(
            (
                key
                for key in schema
                if key != label_key and key not in {"type", "title", "tab_name"}
            ),
            "",
        )
        if not value_key:
            return []
        script = READ_LABELED_BARS_JS
        texts: list[str] = []
        for frame in self.page.frames:
            found = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(script)),
                description=f"AuthoritiesStatusPage._read_labeled_bars: read for schema={redact_read_error(schema)}",
                retry_on=(PlaywrightError,),
            )
            if isinstance(found, list):
                texts.extend(str(item) for item in found if item)
        rows: list[dict] = []
        seen: set[str] = set()
        valued = re.compile(r"^(?P<label>.+?)\s+(?P<num>-?\d+(?:\.\d+)?)$")
        for text in texts:
            cleaned = plain(text).strip(" .:")
            match = valued.match(cleaned)
            if match is None or not HEBREW.search(match.group("label")):
                continue
            label = match.group("label").strip(" .:")
            if label in seen or label.startswith("בחר"):
                continue
            seen.add(label)
            rows.append({label_key: label, value_key: match.group("num")})
        for text in texts:
            label = plain(text).strip(" .:")
            if not label or not HEBREW.search(label) or measure_text(label):
                continue
            if label in seen or label.startswith("בחר") or len(label) < 3:
                continue
            if any(label in existing or existing in label for existing in seen):
                continue
            seen.add(label)
            rows.append({label_key: label, value_key: "0"})
        return rows

    def _describe_tab_visuals(self, tab_name: str) -> str:
        """Column headers and visuals under the tab when the header raise fires.

        The string is diagnostic only. It does not click or choose a grid.
        """
        parts: list[str] = []
        header_budget = 12
        for visual in self._visuals_under_tab(tab_name)[:8]:
            has_grid = False
            for role in ("grid", "table", "treegrid"):
                nodes = visual.get_by_role(role)
                try:
                    count = min(nodes.count(), 4)
                except PlaywrightError:
                    # Cleanup: Counts grids only to build diagnostic details for a missing-header failure.
                    continue
                for index in range(count):
                    try:
                        if nodes.nth(index).is_visible():
                            has_grid = True
                            break
                    except PlaywrightError:
                        # Cleanup: Checks grid visibility only for diagnostic details of a header failure.
                        continue
                if has_grid:
                    break
            headers: list[str] = []
            if header_budget > 0:
                header_nodes = visual.get_by_role("columnheader")
                try:
                    header_count = min(header_nodes.count(), header_budget)
                except PlaywrightError:
                    # Cleanup: Counts headers only to build diagnostic details for a header failure.
                    header_count = 0
                for index in range(header_count):
                    try:
                        node = header_nodes.nth(index)
                        if not node.is_visible():
                            continue
                        raw = node.inner_text(timeout=300) or ""
                    except PlaywrightError:
                        # Cleanup: Reads header text only for diagnostic details of a header failure.
                        continue
                    first = raw.splitlines()[0].strip() if raw.splitlines() else raw.strip()
                    if not first:
                        continue
                    headers.append(first)
                    header_budget -= 1
                    if header_budget <= 0:
                        break
            parts.append(f"grid={has_grid}, headers={headers}")
        return "; ".join(parts)

    def _schema_is_gap(self, schema: dict) -> bool:
        """True for the gap-reasons schema, which has both gap columns."""
        return (
            isinstance(schema, dict)
            and "פער" in schema
            and "פער_מופיע" in schema
        )

    def _column_header_labels(self, root: Locator, limit: int = 12) -> list[str]:
        """Visible column-header texts on ``root``, first line only."""
        labels: list[str] = []
        nodes = root.get_by_role("columnheader")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), max(limit, 1))),
            description=f"AuthoritiesStatusPage._column_header_labels: read for root={redact_read_error(root)}, limit={redact_read_error(limit)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            if False:  # Keep callback assignments local to the enclosing function.
                raw = None
            def _read_attempt_E387(_retry_step):
                nonlocal raw
                node = nodes.nth(index)
                if not node.is_visible():
                    return ("continue", None)
                raw = node.inner_text(timeout=300) or ""
            _read_signal_E387 = self.retry_with_backoff(_read_attempt_E387, description=f"AuthoritiesStatusPage._column_header_labels: read for root={redact_read_error(root)}, limit={redact_read_error(limit)}", retry_on=(PlaywrightError,))
            if _read_signal_E387 is not None:
                if _read_signal_E387[0] == 'continue':
                    continue
            first = raw.splitlines()[0].strip() if raw.splitlines() else raw.strip()
            if not first or first in labels:
                continue
            labels.append(first)
            if len(labels) >= limit:
                break
        return labels

    def _split_grid_for_distinctive(self, wanted: set[str]) -> Locator | None:
        """Lower visible grid in the open report view that exposes ``wanted``.

        The search uses the same frames as the Back to report control.
        A visual under the tab title is not this grid.
        """
        if not wanted:
            return None
        best: Locator | None = None
        best_y = -1.0
        for root in self._export_search_roots():
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(nodes.count(), 12)),
                    description=f"AuthoritiesStatusPage._split_grid_for_distinctive: read for wanted={redact_read_error(wanted)}",
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    candidate = nodes.nth(index)
                    if False:  # Keep callback assignments local to the enclosing function.
                        box = None
                    def _read_attempt_E389(_retry_step):
                        nonlocal box
                        if not candidate.is_visible():
                            return ("continue", None)
                        box = candidate.bounding_box()
                    _read_signal_E389 = self.retry_with_backoff(_read_attempt_E389, description=f"AuthoritiesStatusPage._split_grid_for_distinctive: read for wanted={redact_read_error(wanted)}", retry_on=(PlaywrightError,))
                    if _read_signal_E389 is not None:
                        if _read_signal_E389[0] == 'continue':
                            continue
                    if box is None or not self._grid_matches_distinctive(candidate, wanted):
                        continue
                    if best is None or box["y"] > best_y:
                        best = candidate
                        best_y = box["y"]
        return best

    def _await_split_grid(self, wanted: set[str]) -> Locator | None:
        """Split grid once Show as a table has painted its column header."""
        found = self._split_grid_for_distinctive(wanted)
        if found is not None or not wanted:
            return found
        labels: list[str] = []
        for label in sorted(wanted):
            if not label:
                continue
            spaced = label.replace("_", " ")
            for text in (label, spaced):
                if text not in labels:
                    labels.append(text)
        pattern = re.compile("|".join(re.escape(label) for label in labels))
        deadline = time.monotonic() + (self.timeout / 1000)
        while time.monotonic() < deadline:
            found = self._split_grid_for_distinctive(wanted)
            if found is not None:
                return found
            remaining = int((deadline - time.monotonic()) * 1000)
            if remaining <= 0:
                break
            for root in self._export_search_roots():
                slice_ms = min(remaining, 1000)
                self.retry_with_backoff(
                    lambda _retry_step: (root.get_by_role("columnheader").filter(has_text=pattern).first.wait_for(
                        state="visible", timeout=slice_ms
                    )),
                    description=f"AuthoritiesStatusPage._await_split_grid: read for wanted={redact_read_error(wanted)}",
                    retry_on=(PlaywrightError,),
                )
                break
        return self._split_grid_for_distinctive(wanted)

    def _open_view_column_headers(self, limit: int = 12) -> list[str]:
        """Column headers visible while Show as a table is still open."""
        found: list[str] = []
        for root in self._export_search_roots():
            for label in self._column_header_labels(root, limit=limit):
                if label in found:
                    continue
                found.append(label)
                if len(found) >= limit:
                    return found
        return found

    def _frame_grid_covering_headers(self, headers: Sequence[str] | None) -> Locator | None:
        """Smallest visible frame grid that shows every required header.

        A grid with no column headers does not qualify. One shared header
        is not enough.
        """
        best: Locator | None = None
        best_area: float | None = None
        for grid in self._visible_data_grids(self._report_frame()):
            if not self._column_header_labels(grid):
                continue
            if not self._node_covers_headers(grid, headers):
                continue
            region = self.retry_with_backoff(
                lambda _retry_step: (grid.bounding_box()),
                description=f"AuthoritiesStatusPage._frame_grid_covering_headers: read for headers={redact_read_error(headers)}",
                retry_on=(PlaywrightError,),
            )
            if region is None:
                continue
            area = float(region["width"] * region["height"])
            if best_area is None or area < best_area:
                best = grid
                best_area = area
        return best

    def _nearest_grid_under_tab(self, tab_name: str) -> Locator | None:
        """Closest visible grid under the tab, even when its headers do not match."""
        for visual in self._visuals_under_tab(tab_name):
            grids = self._visible_data_grids(visual)
            if grids:
                return grids[0]
        box, _scope = self._tab_box_and_scope(tab_name)
        if box is None:
            return None
        tab_bottom = box["y"] + box["height"]
        best: Locator | None = None
        best_gap: float | None = None
        for grid in self._visible_data_grids(self._report_frame()):
            region = self.retry_with_backoff(
                lambda _retry_step: (grid.bounding_box()),
                description=f"AuthoritiesStatusPage._nearest_grid_under_tab: read for tab_name={redact_read_error(tab_name)}",
                retry_on=(PlaywrightError,),
            )
            if region is None or self._box_covers_tab(region, box):
                continue
            if region["y"] + region["height"] < tab_bottom - 4:
                continue
            gap = max(0.0, region["y"] - tab_bottom)
            if best_gap is None or gap < best_gap:
                best = grid
                best_gap = gap
        return best

    def _identity_row_text(self, grid: Locator, identity: str) -> str:
        """Cell text of the visible row that carries ``identity``."""
        rows = self._read_screen3_visible(grid, matrix=True)
        if not rows:
            rows = self._read_screen3_visible(grid, matrix=False)
        for row in rows:
            if not isinstance(row, dict):
                continue
            blob = " | ".join(f"{key}={value}" for key, value in row.items())
            if identity in blob:
                return blob
        return ""

    def _gap_mismatch_text(self, tab_name: str, grid: Locator | None) -> str:
        """Headers and the gap identity row when the chosen grid is not the gap matrix."""
        headers: list[str] = []
        sample = ""
        if grid is not None:
            headers = self._column_header_labels(grid)
            sample = self._identity_row_text(grid, "סיום לימודים")
        return (
            f"{tab_name}.table_data: gap grid mismatch "
            f"(headers={headers}, row={sample}, chart={getattr(self, '_gap_chart_debug', '')})"
        )

    def _visuals_opening_below_tab(self, tab_name: str) -> list[Locator]:
        """Visuals whose top sits at or below the tab, closest and smallest first.

        ``_visuals_under_tab`` can be empty when the tab panel does not
        contain the chart. Page-sized ancestors and visuals that start
        above the tab are skipped.
        """
        found = self._visuals_under_tab(tab_name)
        if found:
            return found
        box, _scope = self._tab_box_and_scope(tab_name)
        if box is None:
            return []
        containers = self._report_frame().locator(
            "[class*='visualContainer'], [class*='visual-container'], [class*='visualWrapper']"
        )
        count = self.retry_with_backoff(
            lambda _retry_step: (min(containers.count(), 40)),
            description=f"AuthoritiesStatusPage._visuals_opening_below_tab: read for tab_name={redact_read_error(tab_name)}",
            retry_on=(PlaywrightError,),
        )
        tab_bottom = box["y"] + box["height"]
        tab_right = box["x"] + box["width"]
        ranked: list[tuple[float, float, int, Locator]] = []
        for index in range(count):
            node = containers.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                region = None
            def _read_attempt_E394(_retry_step):
                nonlocal region
                if not node.is_visible():
                    return ("continue", None)
                region = node.bounding_box()
            _read_signal_E394 = self.retry_with_backoff(_read_attempt_E394, description=f"AuthoritiesStatusPage._visuals_opening_below_tab: read for tab_name={redact_read_error(tab_name)}", retry_on=(PlaywrightError,))
            if _read_signal_E394 is not None:
                if _read_signal_E394[0] == 'continue':
                    continue
            if region is None or region["height"] > 640 or region["height"] < 40:
                continue
            if region["y"] + region["height"] < tab_bottom + 8:
                continue
            if region["y"] < box["y"] - 220:
                continue
            overlaps_x = (
                region["x"] < tab_right + 80 and region["x"] + region["width"] > box["x"] - 80
            )
            if not overlaps_x:
                continue
            gap = abs((region["y"] + region["height"] / 2) - (tab_bottom + 80))
            area = float(region["width"] * region["height"])
            ranked.append((gap, area, index, node))
        ranked.sort(key=lambda item: (item[0], item[1]))
        return [node for _, _, _, node in ranked]

    def _read_gap_column_chart(self, tab_name: str, schema: dict) -> list[dict]:
        """Category values painted as columns under the gap tab.

        The tab shows a column chart, not a matrix. The measure is the bar
        height against the axis on that visual. Summary cards and another
        tab's grid are not read. A missing number is not stored as zero.
        """
        identities = self._identity_keys(schema)
        if len(identities) != 1:
            return []
        label_key = identities[0]
        value_key = next(
            (
                key
                for key in schema
                if key != label_key and key not in {"type", "title", "tab_name"}
            ),
            "",
        )
        if not value_key:
            return []
        notes: list[str] = []
        visuals = self._visuals_opening_below_tab(tab_name)
        for visual in visuals:
            pairs = self._column_pairs_in_visual(visual)
            if not pairs:
                continue
            notes.append(", ".join(f"{label}={value}" for label, value in pairs[:12]))
            self._gap_chart_debug = "; ".join(notes)
            return [{label_key: label, value_key: value} for label, value in pairs]
        band = self._column_band_below_tab(tab_name)
        pairs = self._gap_pairs_from_band(band) if isinstance(band, dict) else []
        if not pairs:
            pairs = self._pairs_from_column_payload(band) if isinstance(band, dict) else []
        if pairs:
            self._gap_chart_debug = ", ".join(f"{label}={value}" for label, value in pairs[:12])
            return [{label_key: label, value_key: value} for label, value in pairs]
        sample = ""
        bar_count = 0
        if isinstance(band, dict):
            bar_count = len(band.get("bars") or [])
            bits = []
            for item in band.get("texts") or []:
                if isinstance(item, dict) and item.get("text"):
                    bits.append(str(item["text"]))
                if len(bits) >= 8:
                    break
            sample = "|".join(bits)
        self._gap_chart_debug = (
            self._describe_gap_chart(tab_name, visuals)
            + f" band_bars={bar_count} sample={sample}"
        )
        return []

    def _column_band_below_tab(self, tab_name: str) -> dict | None:
        """Texts and bars in the strip directly under the gap tab title."""
        payload = self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame().evaluate(
                COLUMN_BAND_BELOW_TAB_JS,
                tab_name,
            )),
            description=f"AuthoritiesStatusPage._column_band_below_tab: read for tab_name={redact_read_error(tab_name)}",
            retry_on=(PlaywrightError,),
        )
        return payload if isinstance(payload, dict) else None

    def _column_pairs_in_visual(self, visual: Locator) -> list[tuple[str, str]]:
        """Hebrew category and bar value inside one visual."""
        payload = self.retry_with_backoff(
            lambda _retry_step: (visual.evaluate(
                COLUMN_PAIRS_IN_VISUAL_JS
            )),
            description=f"AuthoritiesStatusPage._column_pairs_in_visual: read for visual={redact_read_error(visual)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(payload, dict):
            return []
        return self._pairs_from_column_payload(payload)

    def _describe_gap_chart(self, tab_name: str, visuals: list) -> str:
        """Short inventory when the gap chart did not yield rows."""
        box, _scope = self._tab_box_and_scope(tab_name)
        tab = "none"
        if box:
            tab = f"y={int(box['y'])},h={int(box['height'])},x={int(box['x'])}"
        samples: list[str] = []
        if not visuals:
            containers = self._report_frame().locator(
                "[class*='visualContainer'], [class*='visual-container'], [class*='visualWrapper']"
            )
            try:
                count = min(containers.count(), 8)
            except PlaywrightError:
                # Cleanup: Counts containers only to record diagnostics after the gap chart yields no rows.
                count = 0
            samples.append(f"frame={count}")
            for index in range(count):
                node = containers.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    region = node.bounding_box()
                except PlaywrightError:
                    # Cleanup: Reads container geometry only for gap-chart failure diagnostics.
                    continue
                if not region:
                    continue
                samples.append(
                    f"y={int(region['y'])},h={int(region['height'])},w={int(region['width'])}"
                )
        for visual in visuals[:3]:
            try:
                sample = visual.evaluate(
                    DESCRIBE_GAP_CHART_JS
                )
            except (PlaywrightError, ReadError, LoadTimeoutError) as exc:
                # Cleanup: Samples chart text only for gap-chart failure diagnostics.
                sample = type(exc).__name__
            samples.append(str(sample)[:180])
        return f"under={len(visuals)} tab={tab} " + " || ".join(samples)

    def _gap_pairs_from_band(self, payload: dict) -> list[tuple[str, str]]:
        """Gap category and painted column value from the band under the tab."""
        texts = payload.get("texts") if isinstance(payload.get("texts"), list) else []
        bars = payload.get("bars") if isinstance(payload.get("bars"), list) else []
        skip = {
            "פער מופיע",
            "תמונה",
            "כל הרשויות",
            "ניתן למיון",
            "תוויות סידרה",
        }
        fragments: list[dict] = []
        for item in texts:
            if not isinstance(item, dict):
                continue
            text = plain(item.get("text", "")).strip(" .:")
            if not text or text in skip or not HEBREW.search(text):
                continue
            if (
                "מקור הנתונים" in text
                or "פריטים" in text
                or "ניתן למיון" in text
                or "תוויות" in text
                or "התוויית" in text
                or text.startswith("פותח")
            ):
                continue
            try:
                x = float(item.get("x"))
                y = float(item.get("y"))
            except (TypeError, ValueError) as parse_error:
                raise ReadError(f"AuthoritiesStatusPage._gap_pairs_from_band: parse chart coordinates failed: {type(parse_error).__name__}: {redact_read_error(parse_error)}") from parse_error
            fragments.append({"text": text, "x": x, "y": y})
        groups: list[dict] = []
        for item in sorted(fragments, key=lambda part: (part["x"], part["y"])):
            placed = False
            for group in groups:
                if abs(group["x"] - item["x"]) <= 18:
                    group["parts"].append(item)
                    placed = True
                    break
            if not placed:
                groups.append({"x": item["x"], "parts": [item]})
        pairs: list[tuple[str, str]] = []
        seen: set[str] = set()
        for group in groups:
            parts = sorted(group["parts"], key=lambda part: part["y"])
            label = " ".join(dict.fromkeys(part["text"] for part in parts))
            label = " ".join(label.split())
            if len(label) < 3 or label in seen:
                continue
            value = "0"
            best = None
            for bar in bars:
                if not isinstance(bar, dict):
                    continue
                try:
                    distance = abs(float(bar.get("x")) - group["x"])
                except (TypeError, ValueError) as parse_error:
                    raise ReadError(f"AuthoritiesStatusPage._gap_pairs_from_band: parse chart coordinates failed: {type(parse_error).__name__}: {redact_read_error(parse_error)}") from parse_error
                if distance > 42:
                    continue
                if best is None or distance < best:
                    best = distance
                    aria = plain(str(bar.get("aria") or ""))
                    value = aria if re.fullmatch(r"-?\d+(?:\.\d+)?", aria) else "0"
            seen.add(label)
            pairs.append((label, value))
        return pairs if len(pairs) >= 2 else []

    def _pairs_from_column_payload(self, payload: dict) -> list[tuple[str, str]]:
        """Map axis labels to the column above them."""
        texts = payload.get("texts") if isinstance(payload.get("texts"), list) else []
        bars = payload.get("bars") if isinstance(payload.get("bars"), list) else []
        try:
            top = float(payload.get("top"))
            height = float(payload.get("height"))
            left = float(payload.get("left"))
            width = float(payload.get("width"))
        except (TypeError, ValueError) as parse_error:
            raise ReadError(f"AuthoritiesStatusPage._pairs_from_column_payload: parse chart coordinates failed: {type(parse_error).__name__}: {redact_read_error(parse_error)}") from parse_error
        if height <= 0:
            return []
        valued = re.compile(r"^(?P<label>.+?)\s+(?P<num>-?\d+(?:\.\d+)?)$")
        named: list[tuple[str, str]] = []
        seen_named: set[str] = set()
        sources = list(bars)
        for item in texts:
            if isinstance(item, dict):
                sources.append({"aria": item.get("text", "")})
        for source in sources:
            if not isinstance(source, dict):
                continue
            match = valued.match(plain(source.get("aria", source.get("text", ""))).strip(" .:"))
            if match is None or not HEBREW.search(match.group("label")):
                continue
            label = match.group("label").strip(" .:")
            if label in {"כל הרשויות", "שינוי מגמה חיובי"} or label in seen_named:
                continue
            seen_named.add(label)
            named.append((label, match.group("num")))
        if len(named) >= 2:
            return named
        if not bars:
            return named
        axis: list[tuple[float, float]] = []
        for item in texts:
            if not isinstance(item, dict):
                continue
            text = plain(item.get("text", ""))
            if not measure_text(text):
                continue
            try:
                x = float(item.get("x"))
                y = float(item.get("y"))
                number = float(text.replace(",", ""))
            except (TypeError, ValueError) as parse_error:
                raise ReadError(f"AuthoritiesStatusPage._pairs_from_column_payload: parse chart coordinates failed: {type(parse_error).__name__}: {redact_read_error(parse_error)}") from parse_error
            if x > left + width * 0.35:
                continue
            axis.append((y, number))
        if not axis:
            return []
        axis.sort(key=lambda item: item[0])
        max_y, max_value = axis[0]
        zero_y = next((y for y, number in axis if number == 0), top + height * 0.75)
        span = zero_y - max_y
        if span < 8:
            return []
        floor = top + height * 0.55
        fragments: list[dict] = []
        for item in texts:
            if not isinstance(item, dict):
                continue
            text = plain(item.get("text", "")).strip(" .:")
            if not text or not HEBREW.search(text) or measure_text(text):
                continue
            if text in {"כל הרשויות", "שינוי מגמה חיובי"}:
                continue
            try:
                y = float(item.get("y"))
                x = float(item.get("x"))
            except (TypeError, ValueError) as parse_error:
                raise ReadError(f"AuthoritiesStatusPage._pairs_from_column_payload: parse chart coordinates failed: {type(parse_error).__name__}: {redact_read_error(parse_error)}") from parse_error
            if y < floor:
                continue
            fragments.append({"text": text, "x": x, "y": y})
        groups: list[dict] = []
        for item in fragments:
            placed = False
            for group in groups:
                if abs(group["x"] - item["x"]) <= 16:
                    group["parts"].append(item)
                    placed = True
                    break
            if not placed:
                groups.append({"x": item["x"], "parts": [item]})
        pairs: list[tuple[str, str]] = []
        seen: set[str] = set()
        for group in groups:
            parts = sorted(group["parts"], key=lambda part: part["y"])
            label = " ".join(part["text"] for part in parts)
            label = " ".join(label.split())
            if len(label) < 3 or label in seen:
                continue
            bar = None
            best = None
            for candidate in bars:
                if not isinstance(candidate, dict):
                    continue
                try:
                    distance = abs(float(candidate.get("x")) - group["x"])
                    bar_h = float(candidate.get("h"))
                    bar_top = float(candidate.get("top"))
                except (TypeError, ValueError) as parse_error:
                    raise ReadError(f"AuthoritiesStatusPage._pairs_from_column_payload: parse chart coordinates failed: {type(parse_error).__name__}: {redact_read_error(parse_error)}") from parse_error
                if distance > 42:
                    continue
                if best is None or distance < best:
                    best = distance
                    bar = (bar_h, bar_top)
            if bar is None:
                continue
            bar_h, bar_top = bar
            if bar_h < span * 0.12:
                shown = "0"
            else:
                ratio = (zero_y - bar_top) / span
                number = max(0.0, ratio) * max_value
                shown = str(int(round(number))) if abs(number - round(number)) < 0.2 else f"{number:.2f}"
            seen.add(label)
            pairs.append((label, shown))
        return pairs

    def _read_tab_section(self, expected: dict, block: dict) -> dict:
        """Each tab named in the block, then that tab's table and total."""
        found: dict = {}
        tabs = expected.get("available_tabs")
        if isinstance(tabs, list):
            found["available_tabs"] = [self._confirm_label(str(label)) for label in tabs]
        for child, spec in expected.items():
            if child == "available_tabs" or not isinstance(spec, dict):
                continue
            if "tab_name" not in spec:
                found[child] = self._read_block_value(child, spec, block)
                continue
            self._click_named(str(spec["tab_name"]))
            self.wait_for_block_idle()
            tab_out: dict = {}
            time_range = spec.get("time_range_filter")
            if isinstance(time_range, str) and time_range:
                self._click_named(time_range)
                self.wait_for_block_idle()
                tab_out["time_range_filter"] = self._confirm_label(time_range)
            secondary_range = spec.get("secondary_time_range")
            if isinstance(secondary_range, str) and secondary_range:
                tab_out["secondary_time_range"] = self._confirm_label(secondary_range)
            raw_rows: list[dict] = []
            if isinstance(spec.get("table_data"), list):
                schema = spec["table_data"][0] if spec["table_data"] and isinstance(spec["table_data"][0], dict) else {}
                headers = list(schema.keys()) if isinstance(schema, dict) else []
                distinctive = (
                    self._distinctive_headers(schema) if isinstance(schema, dict) else set()
                )
                use_header_visual = (
                    isinstance(time_range, str) and bool(time_range) and bool(distinctive)
                )
                gap_schema = self._schema_is_gap(schema) if isinstance(schema, dict) else False
                open_headers: list[str] = []
                rejected_grid: Locator | None = None
                gap_grid: Locator | None = None
                if use_header_visual:
                    # A grid already under this tab is the table. Show as a table
                    # runs only when that grid is absent. The split table lives in
                    # the open report view, so the tab title is not its locator.
                    tab_name = str(spec["tab_name"])
                    grid = self._await_tab_measure_grid(tab_name, distinctive)
                    if grid is not None:
                        raw_rows = self._read_header_rows(grid, schema)
                    else:
                        opened = False
                        try:
                            self._open_show_as_table(self._open_tab_chart(), tab_name)
                            opened = True
                            open_headers = self._open_view_column_headers()
                            if not self._export_back_visible(self.timeout):
                                raise AssertionError(
                                    f"{tab_name}: 'חזרה לדוח' was not visible after Show as a table"
                                )
                            split = self._await_split_grid(distinctive)
                            if split is not None:
                                raw_rows = self._rows_with_measure(
                                    self._read_header_rows(split, schema),
                                    schema,
                                )
                        finally:
                            if opened:
                                self._back_to_report(tab_name)
                            else:
                                # A menu miss must stay the original error.
                                self._dismiss_context_menu()
                else:
                    tab_name = str(spec["tab_name"])
                    # Stay inside the tab region until its own grid is painted.
                    root = self._active_tab_root(tab_name, headers)
                    if root is None and self._tab_has_visual(tab_name):
                        root = self._await_active_tab_root(tab_name, headers)
                    grid = (
                        self._read_target_for_headers(root, headers)
                        if root is not None
                        else None
                    )
                    if grid is None:
                        grid = self._covering_grid_below_tab(tab_name, headers)
                    if grid is None:
                        grid = self._frame_grid_covering_headers(headers)
                    if grid is not None and (
                        not self._column_header_labels(grid)
                        or not self._node_covers_headers(grid, headers)
                    ):
                        rejected_grid = grid
                        grid = None
                    if grid is not None:
                        gap_grid = grid
                        raw_rows = collect_virtualized_rows(
                            grid,
                            self._read_screen3_visible,
                            lambda row: "\x1f".join(str(value) for value in row.values()),
                            timeout_ms=self.timeout,
                        )
                    elif gap_schema:
                        rejected_grid = rejected_grid or self._nearest_grid_under_tab(tab_name)
                    elif not raw_rows:
                        raw_rows = self._read_menu_rows(
                            self._menu_host(), tab_name
                        )
                    if gap_schema and not raw_rows:
                        raw_rows = self._read_gap_column_chart(tab_name, schema)
                details = raw_rows
                if isinstance(schema, dict) and self._identity_keys(schema):
                    details = [row for row in raw_rows if self._row_is_detail(row, schema)]
                if (
                    spec["table_data"]
                    and not details
                    and isinstance(schema, dict)
                    and not use_header_visual
                    and not gap_schema
                ):
                    details = self._read_labeled_bars(schema)
                if use_header_visual and not details:
                    export_keys: list[str] = []
                    for row in raw_rows:
                        if not isinstance(row, dict):
                            continue
                        for key in row:
                            label = str(key)
                            if label in export_keys:
                                continue
                            export_keys.append(label)
                            if len(export_keys) >= 12:
                                break
                        if len(export_keys) >= 12:
                            break
                    raise AssertionError(
                        f"{spec['tab_name']}.table_data: header was not visible "
                        f"(export_keys={export_keys}, headers={open_headers})"
                    )
                if gap_schema and spec["table_data"] and not details:
                    logged = rejected_grid or gap_grid
                    if logged is None:
                        logged = self._nearest_grid_under_tab(str(spec["tab_name"]))
                    raise AssertionError(
                        self._gap_mismatch_text(str(spec["tab_name"]), logged)
                    )
                if spec["table_data"] and not details:
                    raise AssertionError(
                        f"{spec['tab_name']}.table_data: table returned no rows"
                    )
                tab_out["table_data"] = [
                    self._align_record(row, schema) for row in details if isinstance(schema, dict)
                ]
            if isinstance(spec.get("total"), dict):
                tab_out["total"] = self._read_total(raw_rows, spec["total"])
            found[child] = tab_out
        return found

    def read_screen_7_metrics(self, block: dict) -> dict:
        """Screen 7 metrics for the keys present on ``block``."""
        return self.read_block_metrics(block)

"""Applying and reading filters for golden screen blocks."""

from __future__ import annotations

import re
from playwright.sync_api import Locator
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error
from core.components.input import InputOptions, fill_input
from core.components.visual import (
    EXACT_VISUAL_ANCESTOR,
    VisualContainerOptions,
    find_visual_container,
)
from pages.authorities_status.helpers import (
    CHECKED_SLICER_LABELS_JS,
    CLEAR_BLOCK_FILTER_JS,
    HEADER_DATES_JS,
    SANDBOX_CHIP_JS,
    SELECT_TITLED_CHECKBOX_JS,
    VALUE_FOR_FILTER_LABEL_2_JS,
    VALUE_FOR_FILTER_LABEL_3_JS,
    VALUE_FOR_FILTER_LABEL_JS,
    canon_date,
    filter_chrome,
    fold_quotes,
    plain,
)


class AuthoritiesBlockFilters:
    """Applying and reading filters for golden screen blocks."""

    def _filter_role_name(self, key: str) -> str:
        """Accessible slicer name: the YAML key with underscores as spaces."""
        return str(key).replace("_", " ")

    def _select_block_label(self, key: str, value: str) -> str:
        """Select one label. A later call does not clear labels already chosen."""
        role_name = self._filter_role_name(key)
        slicer = self._slicer(key, role_name, settle=self._block_settle)
        control = slicer.control(key)
        has_combo = self.retry_with_backoff(
            lambda _retry_step: (control.count() > 0),
            description=f"AuthoritiesStatusPage._select_block_label: read for key={redact_read_error(key)}, value={redact_read_error(value)}",
            retry_on=(PlaywrightError,),
        )
        if has_combo:
            try:
                slicer.select(key, value)
                self.wait_for_block_idle()
                return "combo"
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._select_block_label: read for key={redact_read_error(key)}, value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        try:
            self._select_sandbox(role_name, value)
        except KeyError:
            host_only = key == "בחירת_משימות_מתוך_יעדים"
            if host_only:
                self._expect_task_row(role_name, value)
            if not self._select_titled_checkbox(role_name, value, host_only=host_only):
                raise AssertionError(
                    f"Slicer {role_name!r} had no option {value!r}"
                ) from None
            self.wait_for_block_idle()
            return "checkbox"
        self.wait_for_block_idle()
        return "sandbox"

    def _filter_host(self, role_name: str) -> Locator | None:
        """Visual that carries this filter title."""
        node = self._visible_text(role_name)
        if node is None:
            return None
        climbed = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._filter_host: read for role_name={redact_read_error(role_name)}'), retry_page=self)
        if climbed is not None:
            return climbed
        return node

    def _checkbox_score(self, wanted: str, shown: str) -> int:
        """Higher when ``shown`` is the same filter option as ``wanted``."""
        text = (
            fold_quotes(shown)
            .replace("…", "")
            .replace("...", "")
            .strip()
        )
        target = fold_quotes(wanted)
        if not text or "בחר הכל" in text or text.casefold() == "select all":
            return -1
        if text == target:
            return 10000 + len(text)
        if len(text) >= 8 and (target.startswith(text) or text in target):
            return len(text)
        if text.startswith(target):
            return len(target) - 1
        return -1

    def _select_titled_checkbox(
        self, role_name: str, value: str, host_only: bool = False
    ) -> bool:
        """Check one option in a titled checkbox list. Search narrows the list.

        Power BI paints these rows as slicer items, not only ``role=checkbox``.
        ``host_only`` stays inside the filter visual and uses its search field.
        """
        host = (
            self._task_slicer_host(role_name)
            if host_only
            else self._filter_host(role_name)
        )
        roots: list[Locator] = []
        if host is not None:
            roots.append(host)
        frame = self._report_frame()
        if not host_only:
            roots.append(frame)
        search = None
        search_roots = (host,) if host_only else (host, frame)
        for root in search_roots:
            if root is None:
                continue
            field = root.locator("input[placeholder='חיפוש']")
            if root is host and not host_only:
                field = root.locator("input")
            if self.retry_with_backoff(lambda _retry_step: (field.count() > 0 and field.first.is_visible()), description=f"AuthoritiesStatusPage._select_titled_checkbox: read for role_name={redact_read_error(role_name)}, value={redact_read_error(value)}", retry_on=(PlaywrightError,)):
                search = field.first
                break
        if search is not None:
            try:
                fill_input(self.page, search, value, options=InputOptions(click="force"))
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._select_titled_checkbox: read for role_name={redact_read_error(role_name)}, value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        best_root = None
        best_index = -1
        best_score = -1
        for root in roots:
            rows = root.locator("[class*='slicerItem'], [role='checkbox']")
            info = self.retry_with_backoff(
                lambda _retry_step: (rows.evaluate_all(
                    SELECT_TITLED_CHECKBOX_JS
                )),
                description=f"AuthoritiesStatusPage._select_titled_checkbox: read for role_name={redact_read_error(role_name)}, value={redact_read_error(value)}",
                retry_on=(PlaywrightError,),
            )
            for index, item in enumerate(info):
                if not item.get("visible"):
                    continue
                label = item.get("title") or item.get("text") or ""
                score = self._checkbox_score(value, label)
                if score > best_score:
                    best_root = rows
                    best_index = index
                    best_score = score
            if best_score >= 10000:
                break
        if best_root is None or best_index < 0:
            return False
        best_root.nth(best_index).evaluate("(el) => el.click()")
        if search is not None:
            try:
                fill_input(self.page, search, "")
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._select_titled_checkbox: cleanup for role_name={redact_read_error(role_name)}, value={redact_read_error(value)}")
        return True

    def _click_filter_button(self, key: str) -> None:
        """Click a button inside the filter visual, such as a view action."""
        host = self._filter_host(self._filter_role_name(key))
        if host is None:
            return
        buttons = host.get_by_role("button")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(buttons.count(), 6)),
            description=f"AuthoritiesStatusPage._click_filter_button: read for key={redact_read_error(key)}",
            retry_on=(PlaywrightError,),
        )
        role_name = fold_quotes(self._filter_role_name(key))
        for index in range(count):
            button = buttons.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                name = None
            def _read_attempt_E281(_retry_step):
                nonlocal name
                if not button.is_visible():
                    return ("continue", None)
                name = fold_quotes(
                    button.get_attribute("aria-label")
                    or button.inner_text(timeout=500)
                    or ""
                )
            _read_signal_E281 = self.retry_with_backoff(_read_attempt_E281, description=f"AuthoritiesStatusPage._click_filter_button: read for key={redact_read_error(key)}", retry_on=(PlaywrightError,))
            if _read_signal_E281 is not None:
                if _read_signal_E281[0] == 'continue':
                    continue
            if not name or name == role_name or "נקה" in name:
                continue
            button.click(force=True)
            self.wait_for_block_idle()
            return

    def _header_dates(self) -> list[dict]:
        """From and to dates painted in the report header, earliest first.

        The fields are inputs or split text, so a text search for the date
        string does not see them. Footer dates sit lower and are left out.
        """
        frame = self._report_content_frame()
        found: list[dict] = []
        for _ in range(8):
            found = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(
                    HEADER_DATES_JS
                )),
                description='AuthoritiesStatusPage._header_dates: read for frame',
                retry_on=(PlaywrightError,),
            )
            texts = {item.get("text") for item in found or []}
            if len(texts) >= 2:
                break
            self.page.wait_for_timeout(400)
        best: dict[str, dict] = {}
        for item in found or []:
            text = str(item.get("text") or "")
            if not text:
                continue
            current = best.get(text)
            if current is None or float(item.get("area") or 0) < float(current.get("area") or 0):
                best[text] = item
        rows = list(best.values())
        if not rows:
            return []
        top = min(float(item.get("top") or 0) for item in rows)
        header = [item for item in rows if float(item.get("top") or 0) <= top + 40]
        header.sort(key=lambda item: tuple(int(part) for part in str(item["text"]).split("/")[::-1]))
        return header

    def _type_into_date(self, point: dict, value: str) -> None:
        """Replace the date painted at ``point``. The list behind it is not used."""
        origin = self._report_content_frame().frame_element().bounding_box()
        if origin is None:
            raise AssertionError("Date field is outside the report frame")
        fill_input(
            self.page,
            (origin["x"] + float(point["x"]), origin["y"] + float(point["y"])),
            value,
            options=InputOptions(
                entry="keyboard",
                commit=("Enter", "Tab"),
                after=lambda: self._block_settle("after_select"),
            ),
        )

    def _select_date_range(self, start: str, end: str) -> None:
        """Set the from-date and the to-date. The earlier field is the start."""
        wanted = (canon_date(start), canon_date(end))
        shown = self._header_dates()
        for _attempt in range(2):
            if len(shown) < 2:
                break
            if wanted[0] != shown[0]["text"]:
                self._type_into_date(shown[0], wanted[0])
                shown = self._header_dates()
            if len(shown) < 2:
                break
            if wanted[1] != shown[-1]["text"]:
                self._type_into_date(shown[-1], wanted[1])
                shown = self._header_dates()
            texts = [str(item.get("text") or "") for item in shown]
            if wanted[0] in texts and wanted[1] in texts:
                return
        raise AssertionError(
            f"Date range was not applied. rows={[item.get('text') for item in shown]!r}"
        )

    def apply_block_filters(self, block: dict) -> None:
        """Apply ``date``, then each non-null filter, in YAML key order."""
        report_date = block.get("date") if isinstance(block, dict) else None
        if isinstance(report_date, list):
            values = [str(item) for item in report_date if item is not None]
            if len(values) >= 2:
                self._select_date_range(values[0], values[1])
            elif values:
                self._select_date(values[0], settle=self._block_settle)
        elif report_date is not None:
            self._select_date(str(report_date), settle=self._block_settle)
        filters = block.get("filters") if isinstance(block, dict) else None
        if not isinstance(filters, dict):
            return
        for key, value in filters.items():
            if value is None:
                self._clear_block_filter(str(key))
                continue
            if key == "בחירת_משימות_מתוך_יעדים":
                self._ensure_targets_page(block)
            labels = value if isinstance(value, list) else [value]
            used_checkbox = False
            for label in labels:
                if label is None:
                    continue
                if self._select_block_label(str(key), str(label)) == "checkbox":
                    used_checkbox = True
            if used_checkbox:
                self._click_filter_button(str(key))

    def _clear_block_filter(self, key: str) -> None:
        """Clear a leftover slicer when the golden filter is null."""
        role_name = self._filter_role_name(key)
        chips = self._chips(role_name)
        if not chips:
            return
        cleared = False
        for frame in self.page.frames:
            if "sandbox" not in (frame.url or "").lower():
                continue
            try:
                cleared = bool(
                    frame.evaluate(
                        CLEAR_BLOCK_FILTER_JS,
                        role_name,
                    )
                )
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._clear_block_filter: read for key={redact_read_error(key)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            if cleared:
                break
        if cleared:
            self.wait_for_block_idle()

    def _checked_slicer_labels(self, role_name: str) -> list[str]:
        """Full titles of checked rows in a checkbox slicer."""
        host = self._filter_host(role_name)
        root = host if host is not None else self._report_frame()
        labels = self.retry_with_backoff(
            lambda _retry_step: (root.locator("[class*='slicerItem'], [role='option']").evaluate_all(
                CHECKED_SLICER_LABELS_JS
            )),
            description=f"AuthoritiesStatusPage._checked_slicer_labels: read for role_name={redact_read_error(role_name)}",
            retry_on=(PlaywrightError,),
        )
        cleaned: list[str] = []
        for label in labels or []:
            text = plain(label)
            if not text or "בחר הכל" in text or text.casefold() == "select all":
                continue
            if text not in cleaned:
                cleaned.append(text)
        return cleaned

    def _sandbox_chip(self, role_name: str) -> str:
        """Selected token once its placeholder has been replaced by the chip.

        Empty sibling filters still show their ``בחירת …`` placeholder, so the
        one control with a token and no placeholder is this filter. A token
        container that belongs to this filter wins over a title elsewhere
        in the frame. An empty container stays empty.
        """
        found, titles = self._sandbox_tokens(role_name)
        if found:
            return titles[0] if titles else ""
        script = SANDBOX_CHIP_JS
        frames = sorted(
            self.page.frames,
            key=lambda frame: "sandbox" not in (frame.url or "").lower(),
        )
        for frame in frames:
            picked = self.retry_with_backoff(
                lambda _retry_step: (plain(frame.evaluate(script, role_name) or "")),
                description=f"AuthoritiesStatusPage._sandbox_chip: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
            if picked and picked != role_name and not filter_chrome(picked):
                return picked
        return ""

    def _value_for_filter_label(self, role_name: str) -> str:
        """Selected chip beside a filter titled ``role_name``.

        Once a value is chosen, the title often survives only as the input
        placeholder, and the chip is a sibling inside a nested visual frame.
        """
        chip = self._sandbox_chip(role_name)
        if chip:
            return chip
        token_script = VALUE_FOR_FILTER_LABEL_JS
        climb_script = VALUE_FOR_FILTER_LABEL_2_JS
        shadow_script = VALUE_FOR_FILTER_LABEL_3_JS
        for frame in self.page.frames:
            for exact in (True, False):
                fields = frame.get_by_placeholder(role_name, exact=exact)
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(fields.count(), 4)),
                    description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                    retry_on=(PlaywrightError,),
                )
                ordered = []
                for index in range(count):
                    node = fields.nth(index)
                    visible = self.retry_with_backoff(
                        lambda _retry_step: (node.is_visible()),
                        description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                        retry_on=(PlaywrightError,),
                    )
                    ordered.append((0 if visible else 1, node))
                for _rank, node in sorted(ordered, key=lambda item: item[0]):
                    picked = self.retry_with_backoff(
                        lambda _retry_step: (plain(node.evaluate(token_script) or "")),
                        description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                        retry_on=(PlaywrightError,),
                    )
                    if picked and picked != role_name and not filter_chrome(picked):
                        return picked
            controls = frame.get_by_role("combobox", name=role_name, exact=False)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(controls.count(), 4)),
                description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = controls.nth(index)
                def _read_attempt_E290(_retry_step):
                    nonlocal picked
                    if not node.is_visible():
                        return ("continue", None)
                    picked = plain(node.evaluate(climb_script, role_name) or "")
                _read_signal_E290 = self.retry_with_backoff(_read_attempt_E290, description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}", retry_on=(PlaywrightError,))
                if _read_signal_E290 is not None:
                    if _read_signal_E290[0] == 'continue':
                        continue
                if picked and picked != role_name and not filter_chrome(picked):
                    return picked
            labels = frame.get_by_text(role_name, exact=False)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(labels.count(), 8)),
                description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
            best = None
            best_area = None
            for index in range(count):
                node = labels.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    box = None
                def _read_attempt_E292(_retry_step):
                    nonlocal box
                    if not node.is_visible():
                        return ("continue", None)
                    box = node.bounding_box()
                _read_signal_E292 = self.retry_with_backoff(_read_attempt_E292, description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}", retry_on=(PlaywrightError,))
                if _read_signal_E292 is not None:
                    if _read_signal_E292[0] == 'continue':
                        continue
                if not box:
                    continue
                area = float(box["width"]) * float(box["height"])
                if best_area is None or area < best_area:
                    best = node
                    best_area = area
            if best is not None:
                picked = self.retry_with_backoff(
                    lambda _retry_step: (plain(best.evaluate(climb_script, role_name) or "")),
                    description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                    retry_on=(PlaywrightError,),
                )
                if picked and picked != role_name and not filter_chrome(picked):
                    return picked
            picked = self.retry_with_backoff(
                lambda _retry_step: (plain(frame.evaluate(shadow_script, role_name) or "")),
                description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
            if picked and picked != role_name and not filter_chrome(picked):
                return picked
        return ""

    def _read_block_filter(self, key: str, *, many: bool) -> str | list[str]:
        """Selected label or labels for one filter key."""
        role_name = self._filter_role_name(key)
        chips = [
            chip
            for chip in self._chips(role_name)
            if not filter_chrome(str(chip))
        ]
        if chips and (many or chips[0]):
            return chips if many else chips[0]
        checked = [
            label
            for label in self._checked_slicer_labels(role_name)
            if not filter_chrome(str(label))
        ]
        if checked and (many or checked[0]):
            return checked if many else checked[0]
        def _read_attempt_E295(_retry_step):
            control = self._report_frame().get_by_role(
                "combobox", name=role_name, exact=True
            )
            if control.count() > 0:
                text = plain(control.first.inner_text(timeout=self.timeout))
                if many:
                    parts = [
                        plain(part)
                        for part in re.split(r"[\n,]", text)
                        if plain(part)
                        and plain(part) != role_name
                        and not filter_chrome(plain(part))
                    ]
                    if parts:
                        return ("return", (parts))
                if text and not filter_chrome(text):
                    return ("return", (text))
        _read_signal_E295 = self.retry_with_backoff(_read_attempt_E295, description=f"AuthoritiesStatusPage._read_block_filter: read for key={redact_read_error(key)}", retry_on=(PlaywrightError,))
        if _read_signal_E295 is not None:
            return _read_signal_E295[1]
        host = self._filter_host(role_name)
        if host is not None:
            raw = self.retry_with_backoff(
                lambda _retry_step: (host.inner_text(timeout=3000) or ""),
                description=f"AuthoritiesStatusPage._read_block_filter: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
            if "בחירת שורה" in raw or "בחר שורה" in raw:
                raw = ""
            lines = []
            for line in raw.splitlines():
                cleaned = (
                    plain(line).replace("×", "").replace("✕", "").replace("✖", "").strip()
                )
                if not cleaned or cleaned == role_name:
                    continue
                if cleaned.startswith(role_name):
                    rest = cleaned[len(role_name):].strip(" :-")
                    if rest and not filter_chrome(rest):
                        lines.append(rest)
                    continue
                if filter_chrome(cleaned):
                    continue
                lines.append(cleaned)
            if lines:
                return lines if many else lines[0]
        picked = self._value_for_filter_label(role_name)
        if picked:
            return [picked] if many else picked
        return [] if many else ""

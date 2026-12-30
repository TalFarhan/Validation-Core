"""Metric, donut, and summary readers for golden screen blocks."""

from __future__ import annotations

import re
from collections.abc import Sequence
from playwright.sync_api import Locator
from core.components.kpi import KPI
from core.components.virtual_grid import collect_virtualized_rows
from playwright.sync_api import Error as PlaywrightError
from core.errors import (
    LoadTimeoutError,
    ReadError,
    redact_read_error,
    restore_read_state,
    save_read_state,
    handle_cleanup_error,
)
from core.components.visual import (
    EXACT_VISUAL_ANCESTOR,
    VisualContainerOptions,
    find_visual_container,
)
from pages.authorities_status.helpers import (
    CAPTION_COLUMN_MEASURE_JS,
    DONUT_MEASURE_BLOB_2_JS,
    DONUT_MEASURE_BLOB_JS,
    HEBREW,
    VisualNotFoundError,
    fold_quotes,
    measure_text,
    plain,
    quote_spellings,
)


class AuthoritiesMetrics:
    """Metric, donut, and summary readers for golden screen blocks."""

    def _visible_text(self, label: str) -> Locator | None:
        """First visible node whose text contains ``label``, across report frames.

        Words may be split by a newline inside one Power BI title. Hidden
        copies of the same string are skipped.
        """
        roots = list(self.page.frames)
        report = self._report_frame()
        for variant in quote_spellings(label) or (label,):
            words = [re.escape(word) for word in variant.split() if word]
            if not words:
                continue
            pattern = re.compile(r"\s+".join(words))
            probes = (
                (report, variant, False),
                (report, variant, True),
            )
            for root, query, exact in probes:
                nodes = root.get_by_text(query, exact=exact)
                found = self._first_visible_node(nodes)
                if found is not None:
                    return found
            for root in roots:
                nodes = self.retry_with_backoff(
                    lambda _retry_step: (root.get_by_text(pattern)),
                    description=f"AuthoritiesStatusPage._visible_text: read for label={redact_read_error(label)}",
                    retry_on=(PlaywrightError,),
                )
                found = self._first_visible_node(nodes)
                if found is not None:
                    return found
        return None

    def _first_visible_node(self, nodes: Locator) -> Locator | None:
        """First visible match, not the hidden duplicate Playwright returns first."""
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 16)),
            description=f"AuthoritiesStatusPage._first_visible_node: read for nodes={redact_read_error(nodes)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if self.retry_with_backoff(lambda _retry_step: (node.is_visible()), description=f"AuthoritiesStatusPage._first_visible_node: read for nodes={redact_read_error(nodes)}", retry_on=(PlaywrightError,)):
                return node
        return None

    def _visual_blob(self, title: str) -> str:
        """Visible text of the visual titled ``title``."""
        node = self._visible_text(title)
        host = None
        if node is not None:
            climbed = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._visual_blob: read for title={redact_read_error(title)}'), retry_page=self)
            if climbed is not None:
                host = climbed
            if host is None:
                host = node
        if host is None:
            host = self._visual_for_phrase(quote_spellings(title) or (title,))
        if host is None:
            snippet = ""
            try:
                blob = self._report_frame().locator("body").inner_text(timeout=3000) or ""
            except PlaywrightError:
                # Cleanup: Reads report text only to add a nearby snippet to a missing-visual error.
                blob = ""
            folded = fold_quotes(blob)
            anchor = title.split()[0] if title.split() else title
            at = folded.find(anchor)
            if at >= 0:
                snippet = folded[at : at + 90]
            raise VisualNotFoundError(f"{title!r} was not visible (near={snippet!r})")
        self.retry_with_backoff(
            lambda _retry_step: (host.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._visual_blob: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        try:
            return host.inner_text(timeout=self.timeout) or ""
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"{title!r} was not visible") from exc

    def _metric_near(self, blob: str, label: str, kind: str) -> str:
        """Number or text nearest ``label``, before it or after it."""
        if kind == "text":
            return self._text_after(blob, label)
        wanted = fold_quotes(label)
        paired = self._zipped_metrics(blob).get(wanted, "")
        if paired:
            return paired
        adjacent = self._adjacent_number(blob, wanted)
        if adjacent and kind != "percent":
            return adjacent
        found = self._value_after_label(blob, (label,), kind)
        if found and plain(found)[:1].isdigit():
            window = fold_quotes(blob)
            at = window.find(wanted)
            if at >= 0 and window.find(fold_quotes(found.strip()), at, at + len(wanted) + 24) >= 0:
                return found
        return ""

    def _adjacent_number(self, blob: str, wanted: str) -> str:
        """Pure number on the line before a caption, or on the line after it."""
        lines = [plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        for index, line in enumerate(lines):
            folded = fold_quotes(line)
            if folded != wanted and wanted not in folded:
                continue
            if index > 0 and measure_text(lines[index - 1]):
                return lines[index - 1]
            if index + 1 < len(lines) and measure_text(lines[index + 1]):
                return lines[index + 1]
        return ""

    def _zipped_metrics(self, blob: str) -> dict[str, str]:
        """Pair caption lines with the number run sitting directly above them.

        Only as many captions as there are numbers are taken, so the next
        visual's title is left for its own run. A later copy does not replace
        the first pairing.
        """
        lines = [plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        pairs: dict[str, str] = {}
        index = 0
        while index < len(lines):
            if measure_text(lines[index]) or len(lines[index]) > 48:
                index += 1
                continue
            start = index
            begin = start
            while begin > 0 and measure_text(lines[begin - 1]):
                begin -= 1
            numbers = lines[begin:start]
            if not numbers:
                while (
                    index < len(lines)
                    and not measure_text(lines[index])
                    and len(lines[index]) <= 48
                ):
                    index += 1
                continue
            labels: list[str] = []
            while (
                index < len(lines)
                and len(labels) < len(numbers)
                and not measure_text(lines[index])
                and len(lines[index]) <= 48
            ):
                labels.append(lines[index])
                index += 1
            if len(labels) != len(numbers):
                continue
            for number, caption in zip(numbers, labels):
                key = fold_quotes(caption)
                if key not in pairs:
                    pairs[key] = number
        return pairs

    def _kpi(self) -> KPI:
        """Layer 2 card reader. Titles are supplied by the caller."""
        return KPI(self.page, self._report_frame(), timeout_ms=self.timeout)

    def _hebrew_label(self, key: str) -> str | None:
        """Spaced key when it contains Hebrew. English container names are not titles."""
        label = self._filter_role_name(key)
        if HEBREW.search(label):
            return label
        return None

    def _blob_for_schema(self, key: str, expected: dict) -> str:
        """Text of the visual named by a Hebrew key, else by its first Hebrew leaf."""
        title = self._hebrew_label(key)
        if title:
            return self._visual_blob(title)
        for child in expected:
            if child in {"type", "title", "tab_name", "active_tab"}:
                continue
            label = self._hebrew_label(str(child))
            if label:
                return self._visual_blob(label)
        raise AssertionError(f"{key} was not visible")

    def _donut_measure_labels(self, expected: dict) -> list[str]:
        """Hebrew captions inside a donut mapping. The visual title is not one of them."""
        labels: list[str] = []
        if not isinstance(expected, dict):
            return labels
        for child, value in expected.items():
            if child in {"type", "title", "tab_name", "active_tab"}:
                continue
            if isinstance(value, dict):
                labels.extend(self._donut_measure_labels(value))
                continue
            label = self._hebrew_label(str(child))
            if label:
                labels.append(label)
        return labels

    def _donut_measure_blob(self, key: str, expected: dict) -> str:
        """Text of the visual container that holds this donut's measure labels."""
        labels = self._donut_measure_labels(expected)
        attr = "data-authorities-donut"
        script = DONUT_MEASURE_BLOB_JS
        host = None
        host_frame = None
        for frame in self.page.frames:
            found = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(script, {"labels": labels, "attr": attr})),
                description=f"AuthoritiesStatusPage._donut_measure_blob: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
            if not found:
                continue
            host = frame.locator(f"[{attr}='active']").first
            host_frame = frame
            break
        if host is None or host_frame is None:
            raise AssertionError(f"{key} was not visible")
        self.retry_with_backoff(
            lambda _retry_step: (host.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._donut_measure_blob: read for key={redact_read_error(key)}",
            retry_on=(PlaywrightError,),
        )
        try:
            return host.inner_text(timeout=self.timeout) or ""
        finally:
            try:
                host_frame.evaluate(
                    DONUT_MEASURE_BLOB_2_JS,
                    attr,
                )
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._donut_measure_blob: cleanup for key={redact_read_error(key)}")

    def _donut_callout_number(self, blob: str, labels: Sequence[str]) -> str:
        """Number beside a short totals token that is not itself a measure caption.

        A percent is not a count. The integer prefix of ``100.0%``, ``75.5%``,
        ``0%``, or ``0.0%`` does not match.
        """
        known = [
            fold_quotes(label).replace(" ", "").replace('"', "").replace("'", "")
            for label in labels
        ]
        folded = fold_quotes(blob)
        for match in re.finditer(
            r"([\u0590-\u05FF\"']{2,8})\s+(\d++(?:\.\d++)?+)(?!\s*%)",
            folded,
        ):
            token = match.group(1).replace('"', "").replace("'", "")
            if any(token and token in label for label in known):
                continue
            return match.group(2)
        return ""

    def _percent_near_label(self, blob: str, label: str) -> str:
        """Percent painted on or beside this caption, else the visual's percent."""
        wanted = fold_quotes(label)
        window = fold_quotes(blob)
        at = window.find(wanted)
        if at >= 0:
            snippet = window[max(0, at - 32) : at + len(wanted) + 32]
            match = re.search(r"-?\d+(?:\.\d+)?\s*%", snippet)
            if match:
                return match.group(0).strip()
        near = self._metric_near(blob, label, "digit")
        if near:
            return near
        match = re.search(r"-?\d+(?:\.\d+)?\s*%", window)
        return match.group(0).strip() if match else ""

    def _caption_column_measure(
        self,
        blob: str,
        caption: str,
        neighbors: Sequence[str] = (),
    ) -> str:
        """Measure painted above ``caption``, not a status count beside it.

        The host text keeps ``סה"כ`` on one line with the card title, so the
        line above that string is not this column. The number is the box
        directly above the caption, closer to it than to the status captions.
        A grid or table total is not this leaf. ``0`` is a real total. A
        grouped number is returned whole.
        """
        wanted = fold_quotes(caption)
        if wanted not in fold_quotes(blob):
            return ""
        script = CAPTION_COLUMN_MEASURE_JS
        payload = {
            "caption": wanted,
            "neighbors": [str(label) for label in neighbors],
        }
        for frame in self.page.frames:
            found = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(script, payload)),
                description=f"AuthoritiesStatusPage._caption_column_measure: read for blob={redact_read_error(blob)}, caption={redact_read_error(caption)}",
                retry_on=(PlaywrightError,),
            )
            if isinstance(found, dict) and found.get("ok"):
                text = found.get("text")
                return "" if text is None else str(text)
        return ""

    def _truncated_caption_measure(self, blob: str, label: str) -> str:
        """Measure above a caption the visual shortened with an ellipsis.

        ``נפתחו פיזית באופן מלא`` is painted as ``נפתחו מלא …``. The number
        on the line above that shortening is the column. ``0`` stays ``0``.
        """
        wanted = [word for word in fold_quotes(label).split() if word]
        if len(wanted) < 2:
            return ""
        lines = [plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        for index, line in enumerate(lines):
            folded = fold_quotes(line).replace("…", " ").replace("...", " ")
            words = [word for word in folded.split() if word]
            if len(words) < 2 or words[0] != wanted[0]:
                continue
            if any(word not in wanted for word in words):
                continue
            if index > 0 and measure_text(lines[index - 1]):
                return lines[index - 1]
        return ""

    def _read_donut_measures(self, expected: dict, blob: str) -> dict:
        """Leaves inside a donut whose YAML key is not the visual title."""
        labels = self._donut_measure_labels(expected)
        found: dict = {}
        if "status" in expected:
            status = ""
            for token in re.findall(
                r"[\u0590-\u05FF][\u0590-\u05FF\"'״׳]{0,16}",
                fold_quotes(blob),
            ):
                status = token
                break
            found["status"] = status
        if "percentage" in expected:
            match = re.search(r"-?\d+(?:\.\d+)?\s*%", blob)
            found["percentage"] = match.group(0) if match else ""
        if "count" in expected:
            without = re.sub(r"-?\d+(?:\.\d+)?\s*%", " ", blob)
            match = re.search(r"-?\d[\d,.\u00a0\u202f ]*", without)
            found["count"] = match.group(0).strip() if match else ""
        for child, child_expected in expected.items():
            if child in {
                "type",
                "status",
                "count",
                "percentage",
                "title",
                "tab_name",
                "active_tab",
            }:
                continue
            if isinstance(child_expected, dict):
                nested = {}
                for leaf in child_expected:
                    if leaf in {"type", "tab_name", "active_tab", "title"}:
                        continue
                    label = self._filter_role_name(str(leaf))
                    near = self._metric_near(blob, label, "digit")
                    if not near:
                        near = self._truncated_caption_measure(blob, label)
                    nested[leaf] = near
                found[child] = nested
                continue
            label = self._filter_role_name(str(child))
            if "אחוז" in fold_quotes(label):
                found[child] = self._percent_near_label(blob, label)
                continue
            if str(child) == "סך_הכל":
                # Column above the painted totals caption. Line pairing can take a status 0.
                found[child] = self._caption_column_measure(
                    blob,
                    'סה"כ',
                    (
                        "נפתחו פיזית באופן מלא",
                        "נפתחו מלא",
                        "מקוון",
                        "קפסולות",
                        "למידה בקפסולות",
                        "סגורים",
                        "סיום לימודים",
                    ),
                )
                continue
            near = self._metric_near(blob, label, "digit")
            found[child] = near or self._donut_callout_number(blob, labels)
        return found

    def _read_typed_visual(self, key: str, expected: dict) -> dict:
        """Donut, gauge, or card. A Hebrew key is the visual title."""
        title = self._hebrew_label(key)
        kind = expected.get("type")
        if kind == "gauge":
            scale = {"minimum": None, "value": None, "maximum": None}
            if title:
                scale = self.retry_with_backoff(
                    lambda _retry_step: (self._kpi().scale(title)),
                    description=f"AuthoritiesStatusPage._read_typed_visual: read for key={redact_read_error(key)}",
                    retry_on=(PlaywrightError,),
                )
            blob = ""
            blob = self.retry_with_backoff(
                lambda _retry_step: (self._blob_for_schema(key, expected)),
                description=f"AuthoritiesStatusPage._read_typed_visual: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
            found: dict = {}
            line_numbers = self._numbers_after_title(title) if title else []
            mapping = (
                ("min", "minimum", 0),
                ("value", "value", 1),
                ("max", "maximum", 2),
            )
            for yaml_key, scale_key, slot in mapping:
                if yaml_key not in expected:
                    continue
                number = scale.get(scale_key)
                if slot < len(line_numbers):
                    number = line_numbers[slot]
                found[yaml_key] = "" if number is None else number
            return found
        if kind == "card":
            found = {}
            if "value" in expected:
                if title:
                    _read_state_E312 = {}
                    def _read_attempt_E312(_retry_step):
                        nonlocal found
                        if _read_state_E312:
                            if 'found' in _read_state_E312:
                                found = restore_read_state(_read_state_E312['found'])
                        else:
                            _read_state_E312['__saved__'] = True
                            try:
                                _read_state_E312['found'] = save_read_state(found)
                            except NameError:
                                pass  # The variable is initialized by this read.
                        found["value"] = self._kpi().number(title)
                        return ("return", (found))
                    _read_signal_E312 = self.retry_with_backoff(_read_attempt_E312, description=f"AuthoritiesStatusPage._read_typed_visual: read for key={redact_read_error(key)}", retry_on=(PlaywrightError,))
                    if _read_signal_E312 is not None:
                        return _read_signal_E312[1]
                if "value" not in found:
                    numbers = self._numbers_after_title(title or "")
                    found["value"] = numbers[0] if numbers else ""
            return found
        if kind == "donut" and not title:
            blob = self._donut_measure_blob(key, expected)
            return self._read_donut_measures(expected, blob)
        blob = self._blob_for_schema(key, expected)
        window = self._slice_after_title(blob, title or "")
        if title and not re.search(r"\d", window):
            body = self.retry_with_backoff(
                lambda _retry_step: (self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""),
                description=f"AuthoritiesStatusPage._read_typed_visual: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
            window = self._slice_after_title(body, title)
        found = {}
        if "status" in expected:
            status = ""
            for token in re.findall(
                r"[\u0590-\u05FF][\u0590-\u05FF\"'״׳]{0,16}",
                fold_quotes(window),
            ):
                if title and token in fold_quotes(title):
                    continue
                status = token
                break
            found["status"] = status
        if "percentage" in expected:
            match = re.search(r"-?\d+(?:\.\d+)?\s*%", window)
            found["percentage"] = match.group(0) if match else ""
        if "count" in expected:
            without = re.sub(r"-?\d+(?:\.\d+)?\s*%", " ", window)
            match = re.search(r"-?\d[\d,.\u00a0\u202f ]*", without)
            found["count"] = match.group(0).strip() if match else ""
        for child, child_expected in expected.items():
            if child in {"type", "status", "count", "percentage"}:
                continue
            if isinstance(child_expected, dict):
                nested = {}
                for leaf in child_expected:
                    if leaf in {"type", "tab_name", "active_tab", "title"}:
                        continue
                    nested[leaf] = self._metric_near(
                        blob, self._filter_role_name(leaf), "digit"
                    )
                found[child] = nested
        return found

    def _text_lines(self, blob: str) -> list[str]:
        """Non-empty lines of a visual or report blob."""
        return [line for line in (plain(item) for item in str(blob).splitlines()) if line]

    def _title_span(self, lines: list[str], index: int, title: str) -> int:
        """1 or 2 when ``title`` starts at ``index``. Wrapped titles use two lines."""
        wanted = fold_quotes(title)
        if fold_quotes(lines[index]) == wanted:
            return 1
        if index + 1 < len(lines):
            joined = fold_quotes(f"{lines[index]} {lines[index + 1]}")
            if joined == wanted:
                return 2
        return 0

    def _slice_after_title(self, blob: str, title: str) -> str:
        """Lines that follow a title until the next multi-word title."""
        if not title:
            return blob
        lines = self._text_lines(blob)
        for index in range(len(lines)):
            span = self._title_span(lines, index, title)
            if not span:
                continue
            window: list[str] = []
            for line in lines[index + span :]:
                if not re.search(r"\d", line) and len(line.split()) >= 2:
                    break
                window.append(line)
                if len(window) >= 6:
                    break
            return "\n".join(window)
        return ""

    def _numbers_after_title(self, title: str) -> list[str]:
        """Numbers in the report lines that follow ``title``."""
        if not title:
            return []
        blob = self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""),
            description=f"AuthoritiesStatusPage._numbers_after_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        window = self._slice_after_title(blob, title)
        numbers: list[str] = []
        for line in self._text_lines(window):
            cleaned = re.sub(r"-?\d+(?:\.\d+)?\s*%", " ", line)
            numbers.extend(re.findall(r"-?\d+(?:\.\d+)?", cleaned.replace(",", "")))
        return numbers

    def _read_name_list(self, key: str) -> list[str]:
        """Visible non-numeric lines for a string list such as authority names."""
        title = self._filter_role_name(key)
        node = self._visible_text(title)
        host = None
        if node is not None:
            host = self.retry_with_backoff(
                lambda _retry_step: (find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='anchor'))),
                description=f"AuthoritiesStatusPage._read_name_list: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
        if host is None:
            raise AssertionError(f"{key}: list was not visible")
        names: list[str] = []
        grid = host.get_by_role("grid")
        has_grid = self.retry_with_backoff(
            lambda _retry_step: (grid.count() > 0),
            description=f"AuthoritiesStatusPage._read_name_list: read for key={redact_read_error(key)}",
            retry_on=(PlaywrightError,),
        )
        if has_grid:
            rows = collect_virtualized_rows(
                grid.first,
                self._read_screen3_visible,
                lambda row: "\x1f".join(str(value) for value in row.values()),
                timeout_ms=self.timeout,
            )
            for row in rows:
                for value in row.values():
                    text = plain(value)
                    if self._is_list_chrome(text):
                        continue
                    names.append(text)
            if names:
                return names
        try:
            blob = host.inner_text(timeout=self.timeout) or ""
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"{key}: list was not visible") from exc
        folded_title = fold_quotes(title)
        for line in blob.splitlines():
            text = plain(line)
            if (
                not text
                or fold_quotes(text) == folded_title
                or self._is_list_chrome(text)
            ):
                continue
            names.append(text)
        return names

    def _is_list_chrome(self, text: str) -> bool:
        """Row-select and scroll labels are not authority names."""
        folded = fold_quotes(text).casefold()
        if not folded or measure_text(text):
            return True
        return folded in {
            "בחר שורה",
            "בחירת שורה",
            "select row",
            "גלול למעלה",
            "גלול למטה",
            "גלול שמאלה",
            "גלול ימינה",
        }

    def _read_summary(self, key: str, expected: dict) -> dict:
        """Scalar leaves and nested groups. English keys are containers, not titles."""
        title = self._hebrew_label(key)
        if title:
            blob = self._visual_blob(title)
        else:
            try:
                blob = self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""
            except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
                if isinstance(exc, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"{key} was not visible") from exc
        if not plain(blob):
            raise AssertionError(f"{key} was not visible")
        return self._fill_summary(expected, blob)

    def _summary_scope(self, key: str, fallback: str) -> str:
        """Text of the visual named by a Hebrew key, else the parent blob."""
        if not self._hebrew_label(key):
            return fallback
        label = self._filter_role_name(key)
        try:
            local = self.retry_with_backoff(
                lambda _retry_step: (self._visual_blob(label)),
                description=f"AuthoritiesStatusPage._summary_scope: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
        except VisualNotFoundError:
            # A summary field can share its parent's visual, or differ only in quote marks
            # (for example פקער and פקע"ר). Use the already-read parent only if it contains the label.
            def normalized(text: str) -> str:
                return " ".join(fold_quotes(text).replace('"', "").replace("'", "").split())

            if self.page.is_closed() or not normalized(label) or normalized(label) not in normalized(fallback):
                raise
            return fallback
        if not re.search(r"\d", local):
            return fallback
        return local

    def _fill_summary(self, expected: dict, blob: str) -> dict:
        """Walk a summary mapping. ``type`` and locator keys are omitted."""
        found: dict = {}
        slash = re.search(r"(\d+)\s*/\s*(\d+)", str(blob))
        if slash and "ערך" in expected:
            found["ערך"] = slash.group(1)
            for child in expected:
                plain_key = plain(str(child))
                if plain_key.startswith("מתוך") and not plain_key.startswith("מתוכן"):
                    found[child] = slash.group(2)
            holiday_count = self._holiday_authority_count(blob)
            if holiday_count:
                for child in expected:
                    if plain(str(child)).startswith("מתוכן"):
                        found[child] = holiday_count
        for child, child_expected in expected.items():
            if child in found:
                continue
            if child in {"type", "title", "tab_name", "active_tab"} or child_expected is None:
                continue
            label = self._filter_role_name(child)
            if isinstance(child_expected, dict) and child_expected.get("type") in {
                "donut",
                "gauge",
                "card",
            }:
                found[child] = self._read_typed_visual(child, child_expected)
            elif isinstance(child_expected, dict):
                local = self._summary_scope(child, blob)
                if "מונה" in child_expected or "מכנה" in child_expected:
                    found[child] = self._fill_fraction(child, child_expected, local)
                else:
                    found[child] = self._fill_summary(child_expected, local)
            elif isinstance(child_expected, list) and (
                not child_expected or isinstance(child_expected[0], str)
            ):
                found[child] = self._read_name_list(child)
            else:
                kind = "text" if isinstance(child_expected, str) else "digit"
                local = self._summary_scope(child, blob)
                if child in {"מונה", "מכנה"}:
                    slash = re.search(r"(\d+)\s*/\s*(\d+)", local)
                    if slash:
                        found[child] = slash.group(1 if child == "מונה" else 2)
                        continue
                if kind == "text":
                    picked = self._text_after(local, label)
                    if (
                        isinstance(child_expected, str)
                        and child_expected.startswith("[")
                        and not str(picked).startswith("[")
                    ):
                        wider = self._text_after(blob, label)
                        if str(wider).startswith("["):
                            picked = wider
                        else:
                            picked = self._bracket_near_label(label) or picked
                    found[child] = picked
                    continue
                if child == "רשויות_הזינו_את_הסקר":
                    found[child] = self._survey_filled_count(local or blob)
                    continue
                if child == "רשויות_מתוך":
                    found[child] = self._survey_out_of_count(local or blob)
                    continue
                found[child] = self._metric_near(local, label, kind)
        return found

    def _text_after(self, blob: str, label: str) -> str:
        """Short text token that follows ``label`` and is not only a number."""
        folded = fold_quotes(blob).replace('"', "").replace("'", "")
        label_folded = fold_quotes(label).replace('"', "").replace("'", "")
        first_after = ""
        first_start = -1
        for match in re.finditer(re.escape(label_folded), folded):
            after = folded[match.end() : match.end() + 120]
            if not first_after:
                first_after = after
                first_start = match.start()
            bracket = re.search(r"\[[^\]]+\]", after)
            if bracket:
                return plain(bracket.group(0))
        if not first_after:
            return ""
        token = re.search(r"[\u0590-\u05FF]{2,12}", first_after)
        if token and len(token.group(0)) <= 6:
            return plain(token.group(0))
        if first_start > 0:
            before = folded[max(0, first_start - 40) : first_start]
            prior = re.findall(r"[\u0590-\u05FF]{2,6}", before)
            if prior:
                return prior[-1]
        return plain(token.group(0)) if token else ""

"""Authorities Status report — Screen 4."""

from __future__ import annotations

import re
from playwright.sync_api import Error as PlaywrightError
from core.errors import redact_read_error
from core.components.visual import EXACT_VISUAL_ANCESTOR, VisualContainerOptions, find_visual_container

from pages.authorities_status.common import (
    AuthoritiesStatusCommon,
    fold_quotes,
    measure_text,
    plain,
)


class AuthoritiesStatusScreen4(AuthoritiesStatusCommon):
    def open_screen_4(self, title: str) -> None:
        """Open Screen 4 from the golden title."""
        self.open_screen_by_title(title)

    def _fill_fraction(self, key: str, expected: dict, blob: str) -> dict:
        """``מונה`` and ``מכנה`` are the numbers after the group label.

        The label is the group key. A ``258 / 259`` pair is used when the
        numbers are not on their own lines. Other leaves, including a name
        list, use the summary walk.
        """
        rest = {
            child: value
            for child, value in expected.items()
            if child not in {"מונה", "מכנה"}
        }
        found = self._fill_summary(rest, blob) if rest else {}
        label = fold_quotes(self._filter_role_name(key))
        lines = [plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        numbers: list[str] = []
        for index, line in enumerate(lines):
            if fold_quotes(line) != label:
                continue
            cursor = index + 1
            while cursor < len(lines) and measure_text(lines[cursor]):
                numbers.append(lines[cursor])
                cursor += 1
            break
        if len(numbers) < 2:
            slash = re.search(r"(\d+)\s*/\s*(\d+)", blob)
            if slash:
                numbers = [slash.group(1), slash.group(2)]
        if "מונה" in expected:
            found["מונה"] = numbers[0] if numbers else ""
        if "מכנה" in expected:
            found["מכנה"] = numbers[1] if len(numbers) > 1 else ""
        return found

    def _survey_filled_count(self, blob: str) -> str:
        """Painted Screen 4 survey count. Empty when the card has no digit."""
        caption = "רשויות הזינו את הסקר"
        texts = [fold_quotes(blob)]
        visual = self.retry_with_backoff(
            lambda _retry_step: (self._visual_blob(caption)),
            description=f"AuthoritiesStatusPage._survey_filled_count: read for blob={redact_read_error(blob)}",
            retry_on=(PlaywrightError,),
        )
        if visual:
            texts.append(fold_quotes(visual))
        body = self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""),
            description=f"AuthoritiesStatusPage._survey_filled_count: read for blob={redact_read_error(blob)}",
            retry_on=(PlaywrightError,),
        )
        if body:
            texts.append(fold_quotes(body))
        for text in texts:
            match = re.search(r"(\d+)\s+רשויות מתוך", text)
            if match:
                return match.group(1)
            picked = self._metric_near(text, caption, "digit")
            if picked and re.search(r"\d", str(picked)):
                digits = re.search(r"-?\d+", str(picked).replace(",", ""))
                if digits:
                    return digits.group(0)
        node = self._visible_text(caption)
        host = None
        if node is not None:
            climbed = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._survey_filled_count: read for blob={redact_read_error(blob)}'), retry_page=self)
            if climbed is not None:
                host = climbed
        if host is None:
            host = node
        if host is not None:
            value_nodes = host.locator("text.value, text.value tspan, svg text, svg tspan")
            count = self.retry_with_backoff(
                lambda _retry_step: (min(value_nodes.count(), 12)),
                description=f"AuthoritiesStatusPage._survey_filled_count: read for blob={redact_read_error(blob)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                raw = self.retry_with_backoff(
                    lambda _retry_step: (plain(value_nodes.nth(index).text_content(timeout=500) or "")),
                    description=f"AuthoritiesStatusPage._survey_filled_count: read for blob={redact_read_error(blob)}",
                    retry_on=(PlaywrightError,),
                )
                digits = re.search(r"-?\d+", raw.replace(",", ""))
                if digits:
                    return digits.group(0)
            svg = host.locator("svg")
            if self.retry_with_backoff(lambda _retry_step: (svg.count() > 0), description=f"AuthoritiesStatusPage._survey_filled_count: read for blob={redact_read_error(blob)}", retry_on=(PlaywrightError,)):
                painted = self._digit_text(svg)
                if painted:
                    digits = re.search(r"-?\d+", painted.replace(",", ""))
                    if digits:
                        return digits.group(0)
        return ""

    def _survey_out_of_count(self, blob: str) -> str:
        """Total beside רשויות מתוך on the Screen 4 survey card."""
        texts = [fold_quotes(blob)]
        visual = self.retry_with_backoff(
            lambda _retry_step: (self._visual_blob("רשויות הזינו את הסקר")),
            description=f"AuthoritiesStatusPage._survey_out_of_count: read for blob={redact_read_error(blob)}",
            retry_on=(PlaywrightError,),
        )
        if visual:
            texts.append(fold_quotes(visual))
        body = self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""),
            description=f"AuthoritiesStatusPage._survey_out_of_count: read for blob={redact_read_error(blob)}",
            retry_on=(PlaywrightError,),
        )
        if body:
            texts.append(fold_quotes(body))
        for text in texts:
            match = re.search(r"רשויות מתוך\s+(\d+)", text)
            if match:
                return match.group(1)
        return self._metric_near(blob, "רשויות מתוך", "digit")

    def read_screen_4_metrics(self, block: dict) -> dict:
        """Screen 4 metrics for the keys present on ``block``."""
        return self.read_block_metrics(block)

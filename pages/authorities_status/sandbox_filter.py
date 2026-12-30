"""Sandboxed slicer dropdowns and selected-chip readers."""

from __future__ import annotations

import re
import time
from playwright.sync_api import Locator
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from core.errors import LoadTimeoutError, ReadError, redact_read_error
from pages.authorities_status.helpers import (
    SANDBOX_OPTION_COUNT_JS,
    SANDBOX_PICK_NOW_JS,
    SANDBOX_SELECTED_TOKENS_JS,
    SANDBOX_TOKENS_JS,
    TOKENS_NEAR_LABEL_JS,
    filter_chrome,
    plain,
)


class AuthoritiesSandboxFilter:
    """Sandboxed slicer dropdowns and selected-chip readers."""

    def _sandbox_input(self, placeholder: str) -> tuple[Locator | None, object]:
        """Smart-filter input inside the visual sandbox.

        A chosen chip clears the prompt, so the input is also found from the
        combo whose token belongs to this placeholder.
        """
        for frame in self.page.frames:
            url = frame.url or ""
            if "sandbox" not in url.lower():
                continue
            field = frame.locator(f"input[placeholder='{placeholder}']")
            if self.retry_with_backoff(lambda _retry_step: (field.count() > 0), description=f"AuthoritiesStatusPage._sandbox_input: read for placeholder={redact_read_error(placeholder)}", retry_on=(PlaywrightError,)):
                return field.first, frame
            combo = self._sandbox_combo_for_placeholder(frame, placeholder)
            if combo is None:
                continue
            field = combo.locator("input").first
            if self.retry_with_backoff(lambda _retry_step: (field.count() > 0), description=f"AuthoritiesStatusPage._sandbox_input: read for placeholder={redact_read_error(placeholder)}", retry_on=(PlaywrightError,)):
                return field, frame
        return None, None

    def _sandbox_combo_for_placeholder(self, frame: object, placeholder: str) -> Locator | None:
        """Sandbox combo for ``placeholder``, including after the prompt is cleared."""
        combos = frame.locator("div.ssCombo")
        count = self.retry_with_backoff(
            lambda _retry_step: (combos.count()),
            description=f"AuthoritiesStatusPage._sandbox_combo_for_placeholder: read for placeholder={redact_read_error(placeholder)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            combo = combos.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                tokens = None
            def _read_attempt_E036(_retry_step):
                nonlocal tokens
                prompt = ""
                field = combo.locator("input")
                if field.count() > 0:
                    prompt = plain(field.first.get_attribute("placeholder") or "")
                if prompt == placeholder:
                    return ("return", (combo))
                tokens = [
                    plain(text)
                    for text in combo.locator("li.Token").all_inner_texts()
                    if plain(text)
                ]
            _read_signal_E036 = self.retry_with_backoff(_read_attempt_E036, description=f"AuthoritiesStatusPage._sandbox_combo_for_placeholder: read for placeholder={redact_read_error(placeholder)}", retry_on=(PlaywrightError,))
            if _read_signal_E036 is not None:
                return _read_signal_E036[1]
            if self._chip_texts_match_placeholder(placeholder, tokens):
                if placeholder in {"בחירת מחוז", "בחירת נפה"}:
                    return combo
        return None

    def _wait_sandbox_input(
        self, placeholder: str, timeout_ms: int | None = None
    ) -> tuple[Locator | None, object]:
        """Wait until the sandbox input for ``placeholder`` is attached."""
        budget = self.timeout if timeout_ms is None else timeout_ms
        deadline = time.monotonic() + budget / 1000
        while True:
            field, frame = self._sandbox_input(placeholder)
            if field is not None:
                return field, frame
            if time.monotonic() >= deadline:
                return None, None
            self.page.wait_for_timeout(250)

    def _sandbox_has_value(self, placeholder: str, value: str) -> bool:
        """True when a sandbox chip already shows ``value``."""
        shown = self._chips(placeholder)
        return any(value in item or item in value for item in shown)

    def _sandbox_option_count(self, frame: object, placeholder: str) -> int:
        """Hidden SmartFilter option count for ``placeholder``. Zero while unbound."""
        count = self.retry_with_backoff(
            lambda _retry_step: (frame.evaluate(
                SANDBOX_OPTION_COUNT_JS,
                placeholder,
            )),
            description=f"AuthoritiesStatusPage._sandbox_option_count: read for placeholder={redact_read_error(placeholder)}",
            retry_on=(PlaywrightError,),
        )
        try:
            return int(count or 0)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._sandbox_option_count: read for placeholder={redact_read_error(placeholder)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

    def _wait_sandbox_options(
        self, frame: object, placeholder: str, timeout_ms: int | None = None
    ) -> bool:
        """Wait until the hidden select for ``placeholder`` has options."""
        budget = self.timeout if timeout_ms is None else timeout_ms
        deadline = time.monotonic() + budget / 1000
        while True:
            if self._sandbox_option_count(frame, placeholder) > 0:
                return True
            if time.monotonic() >= deadline:
                return False
            self.page.wait_for_timeout(250)

    def _sandbox_dropdown_items(self, field: Locator) -> Locator:
        """Rows in this Tokenize list, not another sandbox dropdown."""
        host = field.locator("xpath=ancestor::div[contains(@class,'ssCombo')][1]")
        return host.locator("ul.Dropdown li")

    def _sandbox_arrow(self, field: Locator) -> Locator | None:
        """Show-all arrow for this token list. Skip the clear icon."""
        host = field.locator(
            "xpath=ancestor::*[.//span[contains(@class,'arrow') "
            "or @title='Show all entries']][1]"
        )
        if self.retry_with_backoff(lambda _retry_step: (host.count() == 0), description=f"AuthoritiesStatusPage._sandbox_arrow: read for field={redact_read_error(field)}", retry_on=(PlaywrightError,)):
            return None
        arrows = host.locator("span.arrow, span[title='Show all entries']")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(arrows.count(), 6)),
            description=f"AuthoritiesStatusPage._sandbox_arrow: read for field={redact_read_error(field)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            icon = arrows.nth(index)
            def _read_attempt_E041(_retry_step):
                label = plain(
                    (icon.get_attribute("title") or "")
                    + " "
                    + (icon.get_attribute("class") or "")
                ).casefold()
                if any(token in label for token in ("clear", "eraser", "נקה")):
                    return ("continue", None)
                return ("return", (icon))
            _read_signal_E041 = self.retry_with_backoff(_read_attempt_E041, description=f"AuthoritiesStatusPage._sandbox_arrow: read for field={redact_read_error(field)}", retry_on=(PlaywrightError,))
            if _read_signal_E041 is not None:
                if _read_signal_E041[0] == 'return':
                    return _read_signal_E041[1]
                elif _read_signal_E041[0] == 'continue':
                    continue
        return None

    def _sandbox_dropdown_visible(self, field: Locator) -> bool:
        """True when this Tokenize list is already showing rows."""
        rows = self._sandbox_dropdown_items(field)
        return self.retry_with_backoff(
            lambda _retry_step: (rows.count() > 0 and rows.first.is_visible()),
            description=f"AuthoritiesStatusPage._sandbox_dropdown_visible: read for field={redact_read_error(field)}",
            retry_on=(PlaywrightError,),
        )

    def _open_sandbox_dropdown(self, field: Locator, frame: object) -> None:
        """Open the Tokenize list from Show all entries, not the clear icon."""
        if self._sandbox_dropdown_visible(field):
            return
        arrow = self._sandbox_arrow(field)
        if arrow is not None:
            try:
                # Native click fills ul.Dropdown. A second click closes it.
                arrow.evaluate("el => el.click()")
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._open_sandbox_dropdown: read for field={redact_read_error(field)}, frame={redact_read_error(frame)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        else:
            field.click(force=True)
        try:
            self._sandbox_dropdown_items(field).first.wait_for(
                state="visible", timeout=min(self.timeout, 5000)
            )
        except PlaywrightTimeoutError as timeout_error:
            # Optional UI: After a date change the SmartFilter dropdown may render no rows.
            # Both callers verify the selected chip, retry the selection, and fail if it is missing.
            if self.page.is_closed():
                raise ReadError(
                    f"AuthoritiesStatusPage._open_sandbox_dropdown: page closed for field={redact_read_error(field)}"
                ) from timeout_error
            self._sandbox_dropdown_items(field).count()
        except PlaywrightError as read_error:
            raise ReadError(
                f"AuthoritiesStatusPage._open_sandbox_dropdown: read for field={redact_read_error(field)}, "
                f"frame={redact_read_error(frame)}: {type(read_error).__name__}: {redact_read_error(read_error)}"
            ) from read_error

    def _pick_sandbox_choice(self, field: Locator, value: str) -> bool:
        """Click the open sandbox row named ``value``. False when it is absent."""
        rows = self._sandbox_dropdown_items(field)
        count = self.retry_with_backoff(
            lambda _retry_step: (rows.count()),
            description=f"AuthoritiesStatusPage._pick_sandbox_choice: read for value={redact_read_error(value)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            row = rows.nth(index)
            data_value, text = self.retry_with_backoff(lambda _retry_step: ((plain(row.get_attribute("data-value") or "")), (plain(row.inner_text(timeout=1000)))), description=f"AuthoritiesStatusPage._pick_sandbox_choice: read for value={redact_read_error(value)}", retry_on=(PlaywrightError,))
            if value not in {data_value, text} and value not in text:
                continue
            self.retry_with_backoff(
                lambda _retry_step: (row.scroll_into_view_if_needed(timeout=2000)),
                description=f"AuthoritiesStatusPage._pick_sandbox_choice: read for value={redact_read_error(value)}",
                retry_on=(PlaywrightError,),
            )
            try:
                row.evaluate("el => el.click()")
                return True
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._pick_sandbox_choice: read for value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        named = rows.get_by_text(value, exact=True)
        try:
            if named.count() > 0:
                named.first.evaluate("el => el.click()")
                return True
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._pick_sandbox_choice: read for value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return False

    def _sandbox_pick_now(self, frame: object, placeholder: str, value: str) -> dict:
        """Open this Tokenize list and click ``value`` in the same turn.

        After a date change the hidden select is filled only briefly. Opening
        the list and clicking the row later misses that window.
        """
        try:
            result = frame.evaluate(
                SANDBOX_PICK_NOW_JS,
                {"placeholder": placeholder, "value": value},
            )
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._sandbox_pick_now: read for placeholder={redact_read_error(placeholder)}, value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return result if isinstance(result, dict) else {"ok": False, "reason": "bad-result"}

    def _select_sandbox(self, placeholder: str, value: str) -> None:
        """Add one chip in the sandbox multi-select. Do not clear existing chips."""
        if self._sandbox_has_value(placeholder, value):
            return
        field, frame = self._wait_sandbox_input(placeholder)
        if field is None or frame is None:
            raise KeyError(
                f"Slicer {placeholder!r} has no dropdown. Tried {placeholder!r}."
            )
        for _attempt in range(4):
            field, frame = self._wait_sandbox_input(placeholder, timeout_ms=5000)
            if field is None or frame is None:
                break
            # After a date change the hidden select is often empty. A short
            # wait is enough; the pick path can still add the requested row.
            self._wait_sandbox_options(frame, placeholder, timeout_ms=3000)
            picked = self._sandbox_pick_now(frame, placeholder, value)
            if not picked.get("ok"):
                self._open_sandbox_dropdown(field, frame)
                self._pick_sandbox_choice(field, value)
            deadline = time.monotonic() + min(self.timeout / 1000, 10)
            while time.monotonic() < deadline:
                if self._sandbox_has_value(placeholder, value):
                    return
                self.page.wait_for_timeout(250)
        if self._sandbox_has_value(placeholder, value):
            return
        shown = self._chips(placeholder)
        raise AssertionError(
            f"Slicer {placeholder!r} shows {shown!r} and does not contain {value!r}"
        )

    def _chips(self, placeholder: str) -> list[str]:
        """Selected labels in one sandbox box. The placeholder is not a chip."""
        field, _frame = self._sandbox_input(placeholder)
        if field is not None:
            shell = field.locator(
                "xpath=ancestor::ul[contains(@class, 'TokensContainer')][1]"
            )
            if self.retry_with_backoff(lambda _retry_step: (shell.count() > 0), description=f"AuthoritiesStatusPage._chips: read for placeholder={redact_read_error(placeholder)}", retry_on=(PlaywrightError,)):
                raw = shell.inner_text(timeout=self.timeout) or ""
                chips: list[str] = []
                for line in raw.splitlines():
                    cleaned = (
                        plain(line)
                        .replace("×", "")
                        .replace("✕", "")
                        .replace("✖", "")
                        .strip()
                    )
                    if (
                        not cleaned
                        or cleaned == placeholder
                        or filter_chrome(cleaned)
                    ):
                        continue
                    chips.append(cleaned)
                if chips and self._chip_texts_match_placeholder(placeholder, chips):
                    return chips
        tokens = self._sandbox_selected_tokens(placeholder)
        if tokens and self._chip_texts_match_placeholder(placeholder, tokens):
            return tokens
        found, titles = self._sandbox_tokens(placeholder)
        if found and titles and self._chip_texts_match_placeholder(placeholder, titles):
            return titles
        return []

    def _sandbox_selected_tokens(self, placeholder: str) -> list[str]:
        """Chip titles for ``placeholder``, including after the prompt is cleared."""
        for frame in self.page.frames:
            if "sandbox" not in (frame.url or "").lower():
                continue
            titles = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(
                    SANDBOX_SELECTED_TOKENS_JS,
                    placeholder,
                )),
                description=f"AuthoritiesStatusPage._sandbox_selected_tokens: read for placeholder={redact_read_error(placeholder)}",
                retry_on=(PlaywrightError,),
            )
            if isinstance(titles, list) and titles:
                return [plain(str(item)) for item in titles if plain(str(item))]
        return []

    def _tokens_near_label(self, role_name: str) -> list[str]:
        """Chip text in the token list closest to the filter label.

        A date chip and this filter can both be selected. The token that
        belongs to this label is the one beside the label, not the only
        selected token on the screen.
        """
        script = TOKENS_NEAR_LABEL_JS
        noise = {"clear", "נקה", "הסר", "מחק", "הסרה"}
        wanted = re.sub(r"\s+", " ", plain(role_name)).strip()

        def _keep(raw: object) -> list[str]:
            kept: list[str] = []
            for item in raw or []:
                text = re.sub(
                    r"\s+",
                    " ",
                    plain(item).replace("×", "").replace("✕", "").replace("✖", ""),
                ).strip()
                if not text or text == wanted or filter_chrome(text):
                    continue
                if text.casefold() in noise:
                    continue
                if text not in kept:
                    kept.append(text)
            return kept

        frames = sorted(
            self.page.frames,
            key=lambda frame: "sandbox" not in (frame.url or "").lower(),
        )
        for frame in frames:
            payload = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(script, role_name) or {}),
                description=f"AuthoritiesStatusPage._tokens_near_label: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
            if not isinstance(payload, dict):
                continue
            titles = _keep(payload.get("titles"))
            if titles:
                return titles
            lines = _keep(payload.get("lines"))
            if lines:
                return lines
        return []

    def _sandbox_tokens(self, role_name: str) -> tuple[bool, list[str]]:
        """Chip titles inside the sandbox token list for ``role_name``.

        The flag is True when a ``TokensContainer`` belongs to this filter.
        The list is empty when that container has no selected chip. Titles
        outside the container are ignored. The selected label is whatever
        the chip title shows.
        """
        script = SANDBOX_TOKENS_JS
        selector = (
            "ul[class*='TokensContainer'], [role='combobox'], "
            "[class*='slicer-restatement']"
        )
        sandbox_items: list[dict] = []
        other_items: list[dict] = []
        for frame in self.page.frames:
            payload = self.retry_with_backoff(
                lambda _retry_step: (frame.locator(selector).evaluate_all(script) or []),
                description=f"AuthoritiesStatusPage._sandbox_tokens: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
            target = (
                sandbox_items
                if "sandbox" in (frame.url or "").lower()
                else other_items
            )
            if isinstance(payload, list):
                target.extend(item for item in payload if isinstance(item, dict))
        described = sandbox_items or other_items
        wanted = re.sub(r"\s+", " ", plain(role_name)).strip()

        def _field(item: dict, key: str) -> str:
            return re.sub(r"\s+", " ", plain(item.get(key) or "")).strip()

        def _accepted(raw_titles: object) -> list[str]:
            noise = {"clear", "נקה", "הסר", "מחק", "הסרה"}
            accepted: list[str] = []
            for raw in raw_titles or []:
                text = re.sub(
                    r"\s+",
                    " ",
                    plain(raw).replace("×", "").replace("✕", "").replace("✖", ""),
                ).strip()
                if not text or text == wanted:
                    continue
                if filter_chrome(text):
                    continue
                if text.casefold() in noise:
                    continue
                if text not in accepted:
                    accepted.append(text)
            return accepted

        def _chip_values(item: dict) -> list[str]:
            titles = _accepted(item.get("titles"))
            if titles:
                return titles
            return _accepted([_field(item, "text")])

        def _is_prompt(item: dict) -> bool:
            for key in ("placeholder", "label", "text"):
                value = _field(item, key)
                if value.startswith("בחיר") or value.startswith("בחר"):
                    return True
            return False

        def _is_tokens(item: dict) -> bool:
            return item.get("kind") == "tokens"

        named_empty = False
        for item in described:
            placeholder_hit = _field(item, "placeholder") == wanted
            label_hit = _field(item, "label") == wanted and _is_tokens(item)
            if placeholder_hit or label_hit:
                values = _chip_values(item)
                if values:
                    return True, values
                named_empty = True
        if wanted.startswith("בחיר"):
            bare: list[list[str]] = []
            sibling_prompt = False
            for item in described:
                if _is_prompt(item):
                    sibling_prompt = True
                    continue
                titles = _chip_values(item)
                if titles:
                    bare.append(titles)
            unique_bare: list[list[str]] = []
            for titles in bare:
                if titles not in unique_bare:
                    unique_bare.append(titles)
            if sibling_prompt and len(unique_bare) == 1:
                return True, unique_bare[0]
        if not wanted.startswith("בחיר"):
            near = self._tokens_near_label(wanted)
            if near:
                return True, near
        if not wanted.startswith("בחיר") and not named_empty:
            bare_other: list[list[str]] = []
            sibling_prompt = False
            for item in described:
                if not _is_tokens(item):
                    continue
                if _is_prompt(item):
                    sibling_prompt = True
                    continue
                titles = _chip_values(item)
                if titles:
                    bare_other.append(titles)
            unique_other: list[list[str]] = []
            for titles in bare_other:
                if titles not in unique_other:
                    unique_other.append(titles)
            if sibling_prompt and len(unique_other) == 1:
                return True, unique_other[0]
        if named_empty:
            identity: list[str] = []
            for item in described:
                for title in _chip_values(item):
                    if title not in identity:
                        identity.append(title)
            matched = [
                title
                for title in identity
                if (
                    (wanted == "בחירת מחוז" and "מחוז" in title)
                    or (
                        wanted == "בחירת נפה"
                        and ("נפת" in title or "נפה" in title)
                    )
                )
            ]
            if matched:
                return True, matched
            return True, []
        return False, []

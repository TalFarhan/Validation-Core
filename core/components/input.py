"""Shared lookup and filling of Power BI input fields."""

from __future__ import annotations

import functools
import inspect
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import FrameLocator, Locator, Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from core.base_page import BasePage
from core.errors import LoadTimeoutError, ReadError, redact_read_error


@dataclass(frozen=True)
class InputRecovery:
    """Recovery and verification for an input replaced while committing."""

    settle: Callable[[], None]
    normalize: Callable[[str], str]
    read_displayed: Callable[[], str]
    read_context: Callable[[], str]
    failure: Callable[[str, Exception | None], Exception]
    verify_timeout_ms: int = 8_000


@dataclass(frozen=True)
class InputOptions:
    """Generic options for entering and submitting an input value."""

    entry: Literal["fill", "keyboard", "sequential"] = "fill"
    typing_delay_ms: int = 0
    click: Literal["none", "normal", "force", "center"] = "none"
    click_timeout_ms: int | None = None
    force_fill: bool = False
    timeout_ms: int | float | None = None
    require_visible: bool = False
    skip_if_hidden: bool = False
    hidden_timeout_ms: int = 1_000
    hidden_context: Callable[[], str] | None = None
    commit: tuple[str, ...] = ()
    commit_timeout_ms: int | None = None
    before: Callable[[], Any] | None = None
    after: Callable[[], Any] | None = None
    skip_if_current: Callable[[Locator, str], bool] | None = None
    convert_to_text: bool = False
    attempts: int = 1
    recovery: InputRecovery | None = None
    missing: Callable[[], Exception] | None = None
    no_bounds: Callable[[], Exception] | None = None
    error_context: Callable[[], str] | None = None


def find_input(
    frame: FrameLocator | Locator,
    labels: Sequence[str],
    *,
    exact: bool = False,
    visible_only: bool = False,
) -> Locator:
    """Locate the first input whose accessible label matches one of the labels."""
    if not labels:
        raise ValueError("At least one input label is required")
    operator = "=" if exact else "^="
    field = frame.locator(f"input[aria-label{operator}'{labels[0]}']")
    for label in labels[1:]:
        field = field.or_(frame.locator(f"input[aria-label{operator}'{label}']"))
    if visible_only:
        field = field.filter(visible=True)
    return field.first


def _commit(page: Page, field: Any, options: InputOptions) -> None:
    for key in options.commit:
        if options.entry == "keyboard":
            if key == "Escape":
                from core.portal.page import ESCAPE_OVERLAY, ReportShell

                ReportShell.dismiss_overlay_for(page, options=ESCAPE_OVERLAY)
            else:
                page.keyboard.press(key)
        elif options.commit_timeout_ms is not None:
            field.press(key, timeout=options.commit_timeout_ms)
        else:
            field.press(key)


def _enter(page: Page, field: Any, value: str, options: InputOptions) -> None:
    if options.entry == "keyboard":
        if isinstance(field, tuple):
            x, y = field
        else:
            box = field.bounding_box()
            if box is None:
                if options.no_bounds is not None:
                    raise options.no_bounds()
                raise ReadError("Input field has no bounding box")
            x = box["x"] + box["width"] / 2
            y = box["y"] + box["height"] / 2
        page.mouse.click(x, y, click_count=3)
        page.keyboard.press("Control+A")
        page.keyboard.type(value)
        return

    if options.click == "force":
        if options.click_timeout_ms is not None:
            field.click(force=True, timeout=options.click_timeout_ms)
        else:
            field.click(force=True)
    elif options.click == "normal":
        if options.click_timeout_ms is not None:
            field.click(timeout=options.click_timeout_ms)
        else:
            field.click()

    if options.entry == "sequential":
        field.fill("")
        field.press_sequentially(value, delay=options.typing_delay_ms)
    elif options.force_fill:
        field.fill(value, force=True)
    else:
        field.fill(value)


def fill_input(
    page: Page,
    target: Locator | Callable[[], Locator | None] | tuple[float, float] | None,
    value: str,
    *,
    options: InputOptions | None = None,
    retry_page: BasePage | None = None,
) -> bool:
    """Single implementation of generic Power BI input filling."""
    options = options or InputOptions()
    provider = (
        target
        if inspect.isfunction(target)
        or inspect.ismethod(target)
        or isinstance(target, functools.partial)
        else None
    )
    if options.convert_to_text:
        value = str(value)

    shown = ""
    cause: Exception | None = None
    for _attempt in range(options.attempts):
        field = provider() if provider is not None else target
        if field is None:
            if options.missing is not None:
                raise options.missing()
            return False

        if options.skip_if_current is not None and options.skip_if_current(field, value):
            return True

        if options.skip_if_hidden:
            def hidden(_retry_step):
                return not field.is_visible(timeout=options.hidden_timeout_ms)

            if retry_page is not None:
                description = options.hidden_context() if options.hidden_context else "Input visibility"
                is_hidden = retry_page.retry_with_backoff(
                    hidden, description=description, retry_on=(PlaywrightError,)
                )
            else:
                is_hidden = hidden(0)
            if is_hidden:
                return False

        if options.before is not None:
            options.before()
        if options.require_visible:
            expect(field).to_be_visible(timeout=options.timeout_ms)

        recovery = options.recovery
        if recovery is not None:
            _enter(page, field, value, options)
            try:
                _commit(page, field, options)
            except (PlaywrightTimeoutError, PlaywrightError) as exc:
                cause = exc
                fresh = provider() if provider is not None else field
                if fresh is None:
                    continue
                current = retry_page.retry_with_backoff(
                    lambda _retry_step: recovery.normalize(fresh.input_value(timeout=1000)),
                    description=recovery.read_context(),
                    retry_on=(PlaywrightError,),
                )
                if value not in current:
                    shown = current
                    continue
                try:
                    _commit(page, fresh, options)
                except (PlaywrightTimeoutError, PlaywrightError) as press_exc:
                    cause = press_exc
                    for key in options.commit:
                        page.keyboard.press(key)
            recovery.settle()
            check = provider() if provider is not None else field
            if check is None:
                continue
            try:
                expect(check).to_have_value(
                    re.compile(re.escape(value)), timeout=recovery.verify_timeout_ms
                )
                return True
            except (ReadError, LoadTimeoutError):
                raise
            except AssertionError as exc:
                cause = exc
                shown = recovery.read_displayed()
                if value in shown:
                    return True
            continue

        try:
            _enter(page, field, value, options)
            _commit(page, field, options)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if options.error_context is None:
                raise
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"{options.error_context()}: {type(read_error).__name__}: "
                f"{redact_read_error(read_error)}"
            ) from read_error

        if options.after is not None:
            options.after()
        return True

    if options.recovery is not None:
        raise options.recovery.failure(shown, cause)
    return False

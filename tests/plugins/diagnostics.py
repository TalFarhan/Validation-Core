"""Failure screenshots, traces, and the test report hook."""

import base64

import pytest

try:
    from pytest_html import extras as html_extras
except ImportError:  # pragma: no cover
    html_extras = None

from tests.plugins.reporting import artifact_dir, push_screenshot_to_reportportal


def _as_playwright_page(candidate):
    """Return a Playwright Page (or None) from a fixture value or page object."""
    if candidate is None:
        return None
    if callable(getattr(candidate, "screenshot", None)):
        return candidate
    inner = getattr(candidate, "page", None)
    if inner is not None and callable(getattr(inner, "screenshot", None)):
        return inner
    return None

def _active_playwright_page(item):
    """Resolve the live Playwright page from the test's fixtures."""
    funcargs = getattr(item, "funcargs", None) or {}
    for key in ("auth_page", "session_page", "page", "dashboard"):
        page = _as_playwright_page(funcargs.get(key))
        if page is not None:
            return page
    return None


def _attach_failure_screenshot(item, report) -> bool:
    """Full-page screenshot on UI failure for pytest-html.

    This framework does not use pytest-playwright's ``--screenshot`` CLI flag.
    Capture here in ``pytest_runtest_makereport`` so extras land on the report
    before HTML generation. Failures in capture must never break teardown.
    """
    if not (report.when == "call" and report.failed):
        return False
    if getattr(item, "_failure_screenshot_taken", False):
        return True

    page = _active_playwright_page(item)
    if page is None:
        return False

    try:
        screenshot_bytes = page.screenshot(full_page=True)
        if not screenshot_bytes:
            return False

        screenshot_path = artifact_dir(item) / "screenshot.png"
        screenshot_path.write_bytes(screenshot_bytes)
        item._rp_screenshot_path = screenshot_path

        base64_image = base64.b64encode(screenshot_bytes).decode("ascii")
        if html_extras is not None:
            extra = getattr(report, "extras", [])
            extra.append(html_extras.image(base64_image))
            report.extras = extra

        # Reuse the already-captured bytes; the _failure_screenshot_taken
        # guard below ensures ReportPortal never receives a duplicate.
        push_screenshot_to_reportportal(
            getattr(item, "config", None), screenshot_bytes
        )
        item._failure_screenshot_taken = True
        return True
    except Exception:
        return False


def stop_tracing(browser_context, *, path: str | None = None) -> None:
    """Stop tracing if running; ignore 'not started' errors between tests."""
    try:
        if path:
            browser_context.tracing.stop(path=path)
        else:
            browser_context.tracing.stop()
    except Exception:
        pass


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)
    _attach_failure_screenshot(item, report)

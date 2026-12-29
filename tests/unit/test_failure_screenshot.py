"""Unit tests for failure-screenshot capture in the diagnostics plugin (no browser)."""

from types import SimpleNamespace

import pytest
from reports.test_run_report import validation_step


class _FakePage:
    def __init__(self, payload: bytes = b"\x89PNG\r\nfake", *, closed: bool = False):
        self.payload = payload
        self.closed = closed
        self.screenshot_kwargs = None

    def screenshot(self, **kwargs):
        self.screenshot_kwargs = kwargs
        if self.closed:
            raise RuntimeError("Target page, context or browser has been closed")
        return self.payload


def _root_conftest(request):
    plugin = request.config.pluginmanager.get_plugin("tests.plugins.diagnostics")
    if plugin is not None:
        return plugin
    raise AssertionError("tests.plugins.diagnostics plugin was not loaded")


def test_call_failure_attaches_html_and_screenshot(request, monkeypatch, tmp_path):
    """Objective: A failed call writes screenshot.png and attaches the same PNG to HTML and ReportPortal.

    Preconditions / Active Filters: None. The diagnostics plugin is loaded and the
    artifact folder is isolated to a temporary directory.

    Test Steps:
    1. Point artifact_dir at the temporary folder and record ReportPortal pushes.
    2. Call _attach_failure_screenshot with a failed call, a fake page, and an empty extras list.

    Expected Result: Capture returns True. The page is screenshotted full_page.
    pytest-html extras contain the image. screenshot.png holds the captured bytes.
    ReportPortal receives those same bytes once, named screenshot.
    """
    with validation_step(
        "A failed call writes screenshot.png and attaches the same PNG to HTML and ReportPortal."
    ):
        conftest = _root_conftest(request)
        monkeypatch.setattr(conftest, "artifact_dir", lambda _item: tmp_path)
        rp_pushes = []

        def _fake_rp_push(config, image_bytes, name="screenshot"):
            # Record the reused bytes; the helper must not take another screenshot.
            rp_pushes.append((image_bytes, name))

        monkeypatch.setattr(conftest, "push_screenshot_to_reportportal", _fake_rp_push)

        page = _FakePage()
        item = SimpleNamespace(name="test_example", funcargs={"auth_page": page})
        report = SimpleNamespace(when="call", failed=True, extras=[])

        assert conftest._attach_failure_screenshot(item, report) is True
        assert page.screenshot_kwargs == {"full_page": True}
        assert report.extras, "pytest-html extras.image must be appended"
        assert report.extras[0]["format_type"] == "image"
        shot = tmp_path / "screenshot.png"
        assert shot.is_file(), "screenshot file should be written"
        assert shot.read_bytes() == page.payload
        assert rp_pushes == [(page.payload, "screenshot")]


def test_closed_page_does_not_raise(request):
    """Objective: A closed page does not raise and does not attach a screenshot.

    Preconditions / Active Filters: None. The diagnostics plugin is loaded.

    Test Steps:
    1. Call _attach_failure_screenshot with a failed call and a page that raises on screenshot.

    Expected Result: Capture returns False and pytest-html extras stay empty.
    """
    with validation_step('Closed page does not raise.'):
        conftest = _root_conftest(request)
        item = SimpleNamespace(
            name="test_closed",
            funcargs={"auth_page": _FakePage(closed=True)},
        )
        report = SimpleNamespace(when="call", failed=True, extras=[])

        assert conftest._attach_failure_screenshot(item, report) is False
        assert report.extras == []


def test_passing_call_does_not_screenshot(request):
    """Objective: A passing call does not take a failure screenshot.

    Preconditions / Active Filters: None. The diagnostics plugin is loaded.

    Test Steps:
    1. Call _attach_failure_screenshot with a passed call and a fake page.

    Expected Result: Capture returns False and the page screenshot method is not called.
    """
    with validation_step('Passing call does not screenshot.'):
        conftest = _root_conftest(request)
        page = _FakePage()
        item = SimpleNamespace(name="test_pass", funcargs={"auth_page": page})
        report = SimpleNamespace(when="call", failed=False, extras=[])

        assert conftest._attach_failure_screenshot(item, report) is False
        assert page.screenshot_kwargs is None


def test_reportportal_error_does_not_fail_screenshot(request, monkeypatch, tmp_path):
    """Objective: A ReportPortal outage must not prevent HTML screenshot capture.

    Preconditions / Active Filters: None. ReportPortal is treated as enabled and
    its logger raises. The artifact folder is isolated to a temporary directory.

    Test Steps:
    1. Point artifact_dir at the temporary folder.
    2. Make ReportPortal logging raise while a failed call is captured.

    Expected Result: Capture still returns True, the screenshot is marked taken,
    pytest-html extras contain the image, and screenshot.png holds the captured bytes.
    """
    with validation_step('A ReportPortal outage must not prevent HTML screenshot capture.'):
        conftest = _root_conftest(request)
        monkeypatch.setattr(conftest, "artifact_dir", lambda _item: tmp_path)
        reporting = request.config.pluginmanager.get_plugin("tests.plugins.reporting")
        monkeypatch.setattr(reporting, "_reportportal_enabled", lambda config: True)

        def _boom(*args, **kwargs):
            raise RuntimeError("ReportPortal unreachable")

        monkeypatch.setattr(reporting.rp_logger, "error", _boom)

        page = _FakePage()
        item = SimpleNamespace(name="test_rp_down", funcargs={"auth_page": page}, config=None)
        report = SimpleNamespace(when="call", failed=True, extras=[])

        assert conftest._attach_failure_screenshot(item, report) is True
        assert item._failure_screenshot_taken is True
        assert report.extras, "pytest-html extras.image must be appended"
        assert report.extras[0]["format_type"] == "image"
        shot = tmp_path / "screenshot.png"
        assert shot.is_file(), "screenshot file should be written"
        assert shot.read_bytes() == page.payload

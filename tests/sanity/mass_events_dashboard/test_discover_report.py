"""Temporary report dump. Deleted after discovery."""

import pytest

from tests.sanity.mass_events_dashboard.conftest import dashboard


@pytest.mark.sanity
def test_discover_report(dashboard):
    dashboard.navigate()
    page = dashboard.page
    dashboard._dismiss_user_notice()
    page.wait_for_timeout(1500)
    print("PAGE_URL", page.url)
    print("FRAME_COUNT", len(page.frames))
    for index, frame in enumerate(page.frames):
        parent = ""
        try:
            parent = (frame.parent_frame.url or "")[:80] if frame.parent_frame else ""
        except Exception:
            parent = ""
        print("FRAME", index, "URL", (frame.url or "")[:160], "PARENT", parent)
        try:
            snap = frame.locator("body").aria_snapshot(timeout=8000)
        except Exception as exc:
            snap = f"ARIA_ERR {exc}"
        print(snap[:5000] if isinstance(snap, str) else snap)
        try:
            html = frame.locator("body").inner_html(timeout=5000)
            print("HTML_LEN", len(html or ""))
            print((html or "")[:1500])
        except Exception as exc:
            print("HTML_ERR", exc)
    raise AssertionError("report discovery dump complete")

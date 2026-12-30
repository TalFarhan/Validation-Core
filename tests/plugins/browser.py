"""Browser session, authentication, and video recording."""

import base64
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

try:
    from pytest_html import extras as html_extras
except ImportError:  # pragma: no cover
    html_extras = None

from browser_session import ensure_single_tab, install_single_tab_policy, save_auth_state
from config.settings import settings
from tests.plugins.diagnostics import stop_tracing
from tests.plugins.reporting import (
    artifact_dir,
    push_screenshot_to_reportportal,
    test_failed,
    videos_dir,
)

AUTH_PATH = Path(settings.AUTH_FILE)


def pytest_addoption(parser):
    parser.addoption(
        "--video",
        action="store_true",
        default=False,
        help="Record a .webm of the full pytest session, including passing tests.",
    )

def _want_video(config) -> bool:
    return settings.ENABLE_VIDEO or bool(config.getoption("--video", default=False))

def _save_session_video(video, dest: Path) -> Path | None:
    """Finalize Playwright video after the page is closed. Keep previous runs intact."""
    try:
        video.save_as(str(dest))
    except Exception as exc:
        print(f"\n[video] WARNING: could not save recording: {exc}\n")
        return None
    try:
        video.delete()
    except Exception:
        pass
    if not dest.exists():
        return None
    for extra in dest.parent.glob("*.webm"):
        if extra.resolve() != dest.resolve():
            try:
                extra.unlink()
            except Exception:
                pass
    return dest


@pytest.fixture(scope="session")
def video_run_dir(pytestconfig):
    """Videos live under the current run folder (result/runs/<stamp>/videos/)."""
    if not _want_video(pytestconfig):
        yield None
        return
    run_videos = videos_dir()
    run_videos.mkdir(parents=True, exist_ok=True)
    yield run_videos

@pytest.fixture(scope="session")
def browser_context(video_run_dir):
    """One Chromium context for the whole pytest session; loads/saves auth_state.json."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=settings.HEADLESS,
            slow_mo=settings.SLOW_MO or None,
            args=["--start-maximized"],
        )

        context_options = {"no_viewport": True}
        if video_run_dir is not None:
            context_options["record_video_dir"] = str(video_run_dir)
            context_options["record_video_size"] = {"width": 1920, "height": 1080}
            print(f"\n[video] Recording full run → {video_run_dir.resolve()}\n")
        if AUTH_PATH.exists():
            context_options["storage_state"] = str(AUTH_PATH)
            print(f"\n[auth] Loading saved session ← {AUTH_PATH.resolve()}\n")
        else:
            print(
                "\n[auth] No auth_state.json yet — login once this run; "
                "later runs should reuse it.\n"
            )

        context = browser.new_context(**context_options)
        context.set_default_timeout(settings.DEFAULT_TIMEOUT)
        context.set_default_navigation_timeout(settings.LOAD_TIMEOUT_MS)

        yield context

        save_auth_state(context)
        context.close()
        if video_run_dir is not None:
            dest = video_run_dir / "full-run.webm"
            if not dest.exists():
                leftovers = sorted(video_run_dir.glob("*.webm"))
                if leftovers:
                    leftovers[0].replace(dest)
                    print(f"\n[video] {dest.resolve()}\n")
        browser.close()

@pytest.fixture(scope="session")
def session_page(browser_context, video_run_dir):
    """
    Exactly one browser tab for the entire run.

    Portal actions (התחברות / catalog / product cards) often open target=_blank.
    We intercept that and keep working on this same Page object.
    """
    page = browser_context.new_page()
    install_single_tab_policy(browser_context, page)
    ensure_single_tab(browser_context, page)
    yield page
    ensure_single_tab(browser_context, page)
    video = page.video if video_run_dir is not None else None
    try:
        page.close()
    except Exception:
        pass
    if video is None or video_run_dir is None:
        return
    dest = _save_session_video(video, video_run_dir / "full-run.webm")
    if dest is None:
        return
    print(f"\n[video] {dest.resolve()}\n")


@pytest.fixture
def auth_page(session_page, browser_context, request):
    """Always the same session tab."""
    ensure_single_tab(browser_context, session_page)
    tracing = settings.ENABLE_TRACING
    if tracing:
        # Shared context: previous test may have left tracing open after a failed setup.
        stop_tracing(browser_context)
        browser_context.tracing.start(
            screenshots=True, snapshots=True, sources=False
        )
    yield session_page

    failed = test_failed(request)
    if failed:
        # Call-phase screenshots are taken in pytest_runtest_makereport.
        # Setup-phase failures (e.g. navigate in a fixture) still need a shot here.
        if not getattr(request.node, "_failure_screenshot_taken", False):
            try:
                screenshot_bytes = session_page.screenshot(full_page=True)
                screenshot_path = (
                    artifact_dir(request.node) / "screenshot.png"
                )
                screenshot_path.write_bytes(screenshot_bytes)
                request.node._rp_screenshot_path = screenshot_path
                base64_image = base64.b64encode(screenshot_bytes).decode("ascii")
                if html_extras is not None:
                    for phase in ("setup", "call"):
                        rep = getattr(request.node, f"rep_{phase}", None)
                        if rep is not None and rep.failed:
                            extra = getattr(rep, "extras", [])
                            extra.append(html_extras.image(base64_image))
                            rep.extras = extra
                            break
                # Setup-phase path: reuse these bytes; skip if the call-phase
                # guard already marked a screenshot as taken (no RP duplicate).
                push_screenshot_to_reportportal(
                    request.config, screenshot_bytes
                )
                request.node._failure_screenshot_taken = True
            except Exception:
                pass

        if tracing:
            trace_file = artifact_dir(request.node) / "trace.zip"
            stop_tracing(browser_context, path=str(trace_file))
            request.node._rp_trace_path = trace_file
        if settings.PAUSE_ON_FAILURE:
            session_page.pause()
    elif tracing:
        stop_tracing(browser_context)

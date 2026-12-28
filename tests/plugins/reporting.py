"""Run directory, CSV reporting, and ReportPortal integration."""

import logging
import os
import re
from pathlib import Path

import pytest

from reports.rp_bundle import (
    finalize_bundle,
    parse_dashboard_path,
    start_bundle,
    test_artifact_dir,
)
from reports.test_run_report import (
    RESULTS_DIR,
    RUN_DIR,
    RunReportBook,
    TestRunReport,
    VIDEOS_DIR,
    init_run_dir,
    register_step_listener,
)

# ReportPortal's pytest agent registers a logging handler when --reportportal is on.
# A module logger keeps normal runs untouched when the agent is absent.
rp_logger = logging.getLogger("conftest")

def _safe_artifact_name(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\[\]{}\']', "_", name)
    cleaned = cleaned.replace(" ", "_")
    return cleaned.strip(" ._")[:120] or "test"

def artifact_dir(item) -> Path:
    # <dashboard>/<screen>/<test>/ under the current run folder.
    nodeid = getattr(item, "nodeid", None) or getattr(item, "name", "")
    name = getattr(item, "name", _safe_artifact_name(str(nodeid)))
    return test_artifact_dir(RUN_DIR, nodeid=str(nodeid), test_name=str(name))

def test_failed(request) -> bool:
    for phase in ("setup", "call"):
        report = getattr(request.node, f"rep_{phase}", None)
        if report is not None and report.failed:
            return True
    return False

def _pytest_item_status(request) -> str:
    # Prefer skipped/failed from setup/call reports; otherwise passed.
    for phase in ("setup", "call"):
        report = getattr(request.node, f"rep_{phase}", None)
        if report is None:
            continue
        if getattr(report, "skipped", False):
            return "skipped"
        if report.failed:
            return "failed"
    return "passed"

def _default_launch_name(config) -> str:
    try:
        name = config.getini("rp_launch")
        if name:
            return str(name)
    except Exception:
        pass
    return "Validation-Core UI Suite"


# Latest pytest config, set in pytest_configure. The step listener reads it so
# reports/test_run_report.py never imports this module.
_active_pytest_config = None


def _emit_validation_step(name: str) -> None:
    # One INFO line on the current ReportPortal item. No file attachment.
    # A logging failure must not change the test result.
    try:
        if _active_pytest_config is None or not _reportportal_enabled(
            _active_pytest_config
        ):
            return
        rp_logger.info(name)
    except Exception:
        pass


register_step_listener(_emit_validation_step)


def _reportportal_enabled(config) -> bool:
    # True only when the agent is switched on via --reportportal.
    # Keeps every existing run path untouched when the flag is absent.
    # pytest-reportportal 5.x stores the CLI flag as option.rp_enabled
    # (dest of --reportportal); also accept option.reportportal from the contract.
    try:
        option = getattr(config, "option", None)
        return bool(
            getattr(option, "rp_enabled", False)
            or getattr(option, "reportportal", False)
        )
    except Exception:
        return False

# --- ReportPortal launch readability (path-driven name + attributes) ---------
# These helpers derive a human-readable launch name and descriptive launch
# attributes from the run's target test paths, so launches are identifiable in
# the ReportPortal UI. They are report-agnostic: tokens come from directory
# names (tests/<suite_type>/<dashboard>/), with no hardcoded
# per-dashboard table and no domain labels. Nothing here is imported from
# pages/, db/, or core/. All logic is gated on --reportportal and wrapped so a
# derivation error can never change a test outcome.

def _run_target_paths(config) -> list[str]:
    # Resolved positional path args for this run; fall back to the configured
    # testpaths (e.g. for `pytest -m sanity` with no explicit path).
    try:
        args = [str(a) for a in (getattr(config, "args", None) or [])]
    except Exception:
        args = []
    if args:
        return args
    try:
        testpaths = config.getini("testpaths")
    except Exception:
        testpaths = None
    return [str(p) for p in (testpaths or ["tests"])]


def _resolve_tokens(paths) -> tuple[set[str], set[str]]:
    # Derive the set of dashboards and suite types from path strings.
    dashboards: set[str] = set()
    suite_types: set[str] = set()
    for raw in paths:
        suite_type, dashboard = parse_dashboard_path(raw)
        if suite_type:
            suite_types.add(suite_type)
        if dashboard:
            dashboards.add(dashboard)
    return dashboards, suite_types


def _pretty_suite_type(suite_type: str) -> str:
    # 'ui' reads better upper-cased; other suite types are simply capitalized.
    if suite_type.lower() == "ui":
        return "UI"
    return suite_type.capitalize()


def _derive_launch_name(dashboards: set[str], suite_types: set[str]) -> str | None:
    # A specific name only when the run targets exactly one dashboard under
    # exactly one suite type; otherwise keep the configured generic name.
    if len(dashboards) != 1 or len(suite_types) != 1:
        return None
    dashboard = next(iter(dashboards))
    suite_type = next(iter(suite_types))
    words = [w for w in dashboard.split("_") if w]
    pretty_dashboard = " ".join(word.capitalize() for word in words)
    return f"{pretty_dashboard} Dashboard - {_pretty_suite_type(suite_type)}"


def _derive_launch_attributes(
    base_attributes, dashboards: set[str], suite_types: set[str]
) -> list[str]:
    # Preserve the configured base attributes (e.g. env:local, suite:ui) and add
    # path-derived ones, de-duplicated with stable first-seen order.
    merged: list[str] = []
    seen: set[str] = set()

    def _add(attr: str) -> None:
        if attr and attr not in seen:
            seen.add(attr)
            merged.append(attr)

    for attr in base_attributes:
        _add(str(attr))
    # One named dashboard, else 'all' for multi/zero-dashboard runs.
    _add(f"dashboard:{next(iter(dashboards))}" if len(dashboards) == 1 else "dashboard:all")
    # Add the suite type only when the run targets exactly one; never assert a
    # single false type for a mixed run.
    if len(suite_types) == 1:
        _add(f"type:{next(iter(suite_types))}")
    return merged


def _explicit_launch_name(config) -> bool:
    # Respect an explicit launch name from the RP_LAUNCH env var or the
    # --rp-launch CLI option (which is None unless passed). If present, the
    # user owns the name and no path-derived name is applied.
    if os.getenv("RP_LAUNCH"):
        return True
    try:
        return config.getoption("rp_launch") is not None
    except Exception:
        return False


def _configured_base_attributes(config) -> list[str]:
    # Base attributes to preserve: the CLI option if provided, else the ini list
    # (pytest-reportportal registers rp_launch_attributes as a whitespace list).
    value = getattr(getattr(config, "option", None), "rp_launch_attributes", None)
    if value is None:
        try:
            value = config.getini("rp_launch_attributes")
        except Exception:
            value = None
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split() if part.strip()]
    return [str(part) for part in value]


def _build_launch_metadata(config) -> tuple[str | None, list[str]]:
    # Compose the (launch_name_or_None, attributes) for this run from its paths.
    dashboards, suite_types = _resolve_tokens(_run_target_paths(config))
    attributes = _derive_launch_attributes(
        _configured_base_attributes(config), dashboards, suite_types
    )
    name = None if _explicit_launch_name(config) else _derive_launch_name(
        dashboards, suite_types
    )
    return name, attributes


def _apply_launch_metadata(config) -> None:
    # Enrich the ReportPortal launch from the run's target paths. Runs only when
    # RP is enabled; any failure is swallowed so reporting never changes an
    # outcome (mirrors the screenshot/log push hooks). This plugin's
    # pytest_configure runs before the pytest-reportportal plugin's, so values
    # set on config.option are read when the agent builds its launch config
    # (AgentConfig.find_option precedence: env -> config.option -> ini). An
    # explicit RP_LAUNCH env still wins by design. Verified: the agent's
    # _reporter_config picks up these option values at launch start.
    try:
        if not _reportportal_enabled(config):
            return
        name, attributes = _build_launch_metadata(config)
        if name:
            config.option.rp_launch = name
        if attributes:
            config.option.rp_launch_attributes = attributes
    except Exception:
        # Never let launch-metadata derivation affect a run.
        pass


def push_screenshot_to_reportportal(
    config, image_bytes: bytes, name: str = "screenshot"
) -> None:
    # Forward the already-captured PNG to the active RP test item.
    # Never re-capture and never raise: reporting must not change outcomes.
    try:
        if not image_bytes or not _reportportal_enabled(config):
            return
        rp_logger.error(
            "Playwright failure screenshot",
            extra={
                "attachment": {
                    "name": name,
                    "data": image_bytes,
                    "mime": "image/png",
                }
            },
        )
    except Exception:
        # Mirror the existing Allure/trace hooks: swallow reporting errors.
        pass

def _push_logs_to_reportportal(
    config, message: str, *, csv_text: str | None = None
) -> None:
    # Route captured test log lines to the current RP item via the agent handler.
    # Optional CSV is attached as a downloadable file so timing/steps are preserved.
    try:
        if not _reportportal_enabled(config):
            return
        if message:
            rp_logger.info(message)
        if csv_text:
            rp_logger.info(
                "validation-steps.csv",
                extra={
                    "attachment": {
                        "name": "validation-steps.csv",
                        "data": csv_text.encode("utf-8-sig"),
                        "mime": "text/csv",
                    }
                },
            )
    except Exception:
        # Swallow like the screenshot/trace hooks so reporting never fails a test.
        pass


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    global _active_pytest_config
    _active_pytest_config = config
    # One folder per pytest run: result/runs/<stamp>/{report.html,junit.xml,
    # run.csv,videos/,<dashboard>/<screen>/<test>/...}. Rebind module-level
    # path aliases so fixtures/hooks that imported them at load time see it.
    global RUN_DIR, VIDEOS_DIR
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run_dir = init_run_dir()
    # Re-read after init — from-import names were bound to the pre-init Paths.
    from reports import test_run_report as _artifacts

    RUN_DIR = _artifacts.RUN_DIR
    VIDEOS_DIR = _artifacts.VIDEOS_DIR
    print(f"\n[artifacts] {run_dir.resolve()}\n")

    # Enrich the ReportPortal launch name/attributes from the run's target
    # paths. No-op unless --reportportal is enabled; errors are swallowed so a
    # derivation issue never affects a run. Must run before the RP plugin's own
    # pytest_configure, which tryfirst=True ensures.
    _apply_launch_metadata(config)

    # Always start an offline RP bundle (manifest + per-test files) so a later
    # rp_push can recreate the launch without a live connection during the run.
    try:
        launch_name, attributes = _build_launch_metadata(config)
        start_bundle(
            launch_name=launch_name or _default_launch_name(config),
            attributes=attributes,
            run_dir=run_dir,
        )
    except Exception:
        pass

    # Fixed names inside the run folder so a re-run never overwrites a previous
    # one (the stamp is in the parent folder). pytest-html only generates a
    # report when htmlpath is set; an explicit --html= on the CLI wins.
    if hasattr(config.option, "htmlpath") and not config.option.htmlpath:
        config.option.htmlpath = str(run_dir / "report.html")

    # Fixed-name JUnit XML as an offline backup for ReportPortal import.
    # This plugin's pytest_configure runs before the built-in junitxml
    # plugin's, so setting xmlpath here is picked up like htmlpath above.
    # An explicit --junitxml=<path> on the CLI is respected and never overwritten.
    if hasattr(config.option, "xmlpath") and not config.option.xmlpath:
        config.option.xmlpath = str(run_dir / "junit.xml")

def pytest_sessionfinish(session, exitstatus):
    # Persist manifest.json after all tests (and CSV finalize) are done.
    try:
        path = finalize_bundle()
        if path is not None:
            print(f"\n[manifest] {path.resolve()}\n")
    except Exception:
        pass

@pytest.fixture(scope="session")
def run_report_book():
    """One CSV report file for the entire pytest run."""
    book = RunReportBook.start()
    yield book
    path = book.finalize()
    book.stop_context()
    print(f"\n[report] {path.resolve()}\n")


@pytest.fixture(autouse=True)
def test_run_report(request, run_report_book):
    """Accumulate steps per test and append them to the run CSV."""
    report = TestRunReport.start(request.node.nodeid)
    yield report

    failed = test_failed(request)
    error = None
    for phase in ("setup", "call"):
        phase_report = getattr(request.node, f"rep_{phase}", None)
        if phase_report is not None and phase_report.failed and phase_report.longrepr:
            error = str(phase_report.longrepr)
            break

    report.finish(passed=not failed, error=error)
    run_report_book.append_test(report)
    csv_text = report.to_csv_text()
    timing = report.timing_summary()
    # Forward timing summary + validation steps. Test bodies never call RP directly.
    _push_logs_to_reportportal(
        request.config, timing, csv_text=csv_text
    )
    # Offline bundle: per-test log + steps.csv + manifest item (for later rp_push).
    try:
        from reports.rp_bundle import get_bundle

        bundle = get_bundle()
        if bundle is not None:
            started, finished, duration = report.timing_cells()
            log_lines = [timing]
            if error:
                log_lines.append(error)
            bundle.record_item(
                nodeid=request.node.nodeid,
                name=request.node.name,
                status=_pytest_item_status(request),
                started_at=started,
                finished_at=finished,
                duration_s=duration,
                error=error,
                log_text="\n".join(log_lines) + "\n",
                steps_csv=csv_text,
                screenshot_path=getattr(
                    request.node, "_rp_screenshot_path", None
                ),
                trace_path=getattr(request.node, "_rp_trace_path", None),
            )
    except Exception:
        pass
    report.stop_context()


def videos_dir() -> Path:
    """Return the video directory of the current run."""
    return VIDEOS_DIR

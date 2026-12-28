"""Offline ReportPortal bundle: manifest.json + per-test attachments.

One pytest run folder (result/runs/<stamp>/) becomes one future RP launch.

Layout (matches RP hierarchy):
  result/runs/<stamp>/
    manifest.json, report.html, junit.xml, run.csv, videos/
    <dashboard>/<screen>/<test>/
      log.txt, steps.csv, screenshot.png, trace.zip

Nothing here talks to ReportPortal — that is a later rp_push step.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from reports.test_run_report import RUN_DIR, RUNS_DIR, init_run_dir

_BUNDLE: "RpBundle | None" = None

_SCREEN_RE = re.compile(r"screen[_\s]?\d+", re.IGNORECASE)


def get_bundle() -> "RpBundle | None":
    return _BUNDLE


def start_bundle(
    *,
    launch_name: str,
    attributes: list[str],
    run_dir: Path | None = None,
) -> "RpBundle":
    """Begin a session bundle. Idempotent for the current run folder."""
    global _BUNDLE
    if _BUNDLE is not None and _BUNDLE.run_dir == (run_dir or RUN_DIR):
        return _BUNDLE
    dest = run_dir or (RUN_DIR if RUN_DIR.parent == RUNS_DIR else init_run_dir())
    _BUNDLE = RpBundle(
        run_dir=dest,
        launch_name=launch_name,
        attributes=list(attributes),
        started_at=datetime.now(),
    )
    return _BUNDLE


def finalize_bundle() -> Path | None:
    """Write manifest.json for the current run. Safe to call more than once."""
    if _BUNDLE is None:
        return None
    return _BUNDLE.write_manifest()


_DASHBOARD_SUITES = frozenset({"ui", "sanity", "e2e"})


def parse_dashboard_path(path: str) -> tuple[str | None, str | None]:
    """Return (suite_type, dashboard) from a test path or pytest node id.

    The dashboard is the directory after ``tests/<ui|sanity|e2e>/``. A file
    directly under a suite directory has no dashboard.
    """
    path_part = str(path).split("::", 1)[0].replace("\\", "/")
    segments = [s for s in path_part.split("/") if s and s not in (".", "..")]
    if "tests" not in segments:
        return None, None
    rest = segments[segments.index("tests") + 1 :]
    if not rest:
        return None, None
    suite_type = rest[0]
    if suite_type not in _DASHBOARD_SUITES or len(rest) < 2:
        return suite_type, None
    candidate = rest[1]
    if len(rest) == 2 and candidate.endswith(".py"):
        return suite_type, None
    return suite_type, candidate


def parse_hierarchy(nodeid: str) -> tuple[str | None, str | None, str | None]:
    """Return (suite_type, dashboard, screen) from a pytest node id."""
    path_part = str(nodeid).split("::", 1)[0].replace("\\", "/")
    suite_type, dashboard = parse_dashboard_path(path_part)
    stem = Path(path_part).stem
    screen: str | None = None
    match = _SCREEN_RE.search(stem)
    if match:
        screen = match.group(0).lower().replace("_", "").replace(" ", "")
    elif stem.startswith("test_"):
        screen = stem[5:]
    elif stem:
        screen = stem
    return suite_type, dashboard, screen


def safe_dir_name(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\[\]{}\']', "_", name)
    cleaned = cleaned.replace(" ", "_")
    return cleaned.strip(" ._")[:120] or "test"


def test_artifact_dir(
    run_dir: Path,
    *,
    nodeid: str,
    test_name: str,
) -> Path:
    """dashboard/screen/test under the run folder (or _other when unknown)."""
    _, dashboard, screen = parse_hierarchy(nodeid)
    dash = safe_dir_name(dashboard) if dashboard else "_other"
    scr = safe_dir_name(screen) if screen else "_suite"
    dest = run_dir / dash / scr / safe_dir_name(test_name)
    dest.mkdir(parents=True, exist_ok=True)
    return dest


def _rel(run_dir: Path, path: Path | None) -> str | None:
    if path is None:
        return None
    try:
        return path.resolve().relative_to(run_dir.resolve()).as_posix()
    except (ValueError, OSError):
        return path.as_posix()


@dataclass
class RpItemRecord:
    nodeid: str
    name: str
    status: str
    started_at: str | None = None
    finished_at: str | None = None
    duration_s: str | None = None
    error: str | None = None
    dashboard: str | None = None
    suite_type: str | None = None
    screen: str | None = None
    log_rel: str | None = None
    steps_csv_rel: str | None = None
    screenshot_rel: str | None = None
    trace_rel: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "nodeid": self.nodeid,
            "name": self.name,
            "dashboard": self.dashboard,
            "suite_type": self.suite_type,
            "screen": self.screen,
            "status": self.status,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_s": self.duration_s,
            "error": self.error,
            "attachments": {
                "log": self.log_rel,
                "steps_csv": self.steps_csv_rel,
                "screenshot": self.screenshot_rel,
                "trace": self.trace_rel,
            },
        }


@dataclass
class RpBundle:
    run_dir: Path
    launch_name: str
    attributes: list[str]
    started_at: datetime
    finished_at: datetime | None = None
    items: list[RpItemRecord] = field(default_factory=list)

    def artifact_dir(self, *, nodeid: str, test_name: str) -> Path:
        return test_artifact_dir(self.run_dir, nodeid=nodeid, test_name=test_name)

    def record_item(
        self,
        *,
        nodeid: str,
        name: str,
        status: str,
        started_at: str | None = None,
        finished_at: str | None = None,
        duration_s: str | None = None,
        error: str | None = None,
        log_text: str = "",
        steps_csv: str = "",
        screenshot_path: Path | None = None,
        trace_path: Path | None = None,
    ) -> RpItemRecord:
        suite_type, dashboard, screen = parse_hierarchy(nodeid)
        dest = self.artifact_dir(nodeid=nodeid, test_name=name)

        log_rel = None
        if log_text:
            log_path = dest / "log.txt"
            log_path.write_text(log_text, encoding="utf-8")
            log_rel = _rel(self.run_dir, log_path)

        steps_rel = None
        if steps_csv:
            steps_path = dest / "steps.csv"
            steps_path.write_text(steps_csv, encoding="utf-8-sig")
            steps_rel = _rel(self.run_dir, steps_path)

        record = RpItemRecord(
            nodeid=nodeid,
            name=name,
            status=status,
            started_at=started_at,
            finished_at=finished_at,
            duration_s=duration_s,
            error=error,
            dashboard=dashboard,
            suite_type=suite_type,
            screen=screen,
            log_rel=log_rel,
            steps_csv_rel=steps_rel,
            screenshot_rel=_rel(self.run_dir, screenshot_path),
            trace_rel=_rel(self.run_dir, trace_path),
        )
        self.items.append(record)
        return record

    def write_manifest(self) -> Path:
        self.finished_at = datetime.now()
        payload = {
            "version": 1,
            "stamp": self.run_dir.name,
            "launch": {
                "name": self.launch_name,
                "attributes": self.attributes,
                "started_at": self.started_at.strftime("%Y-%m-%d %H:%M:%S"),
                "finished_at": self.finished_at.strftime("%Y-%m-%d %H:%M:%S"),
            },
            "artifacts": {
                "report_html": "report.html",
                "junit_xml": "junit.xml",
                "run_csv": "run.csv",
            },
            "items": [item.to_dict() for item in self.items],
        }
        path = self.run_dir / "manifest.json"
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return path

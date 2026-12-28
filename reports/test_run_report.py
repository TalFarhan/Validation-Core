"""Collect validation steps and write one CSV report per pytest run."""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

# Local run artifacts only (HTML, CSV, per-test files, videos).
# ReportPortal is a live server sink and does not write here.
#
# Layout (one folder = one pytest run = one future ReportPortal launch):
#   result/runs/<stamp>/
#     manifest.json, report.html, junit.xml, run.csv, videos/
#     <dashboard>/<screen>/<test>/{log.txt,steps.csv,screenshot.png,trace.zip}
RESULTS_DIR = Path("result")
RUNS_DIR = RESULTS_DIR / "runs"

# Session paths. Populated once by init_run_dir() in pytest_configure so every
# writer lands in the same run folder. Until then they point at placeholders.
RUN_DIR: Path = RESULTS_DIR
VIDEOS_DIR: Path = RESULTS_DIR / "videos"

# Backward-compatible aliases — all resolve to the current RUN_DIR after init.
REPORT_DIR: Path = RESULTS_DIR
HTML_REPORTS_DIR: Path = RESULTS_DIR
JUNIT_REPORTS_DIR: Path = RESULTS_DIR
# Kept for older imports/tests; per-test screenshots/traces now live under
# <dashboard>/<screen>/<test>/ via reports.rp_bundle.test_artifact_dir.
SCREENSHOTS_DIR: Path = RESULTS_DIR
TRACES_DIR: Path = RESULTS_DIR


def init_run_dir(stamp: str | None = None) -> Path:
    """Create result/runs/<stamp>/ and point module paths at it. Idempotent."""
    global RUN_DIR, SCREENSHOTS_DIR, TRACES_DIR, VIDEOS_DIR
    global REPORT_DIR, HTML_REPORTS_DIR, JUNIT_REPORTS_DIR

    if RUN_DIR != RESULTS_DIR and RUN_DIR.parent == RUNS_DIR:
        return RUN_DIR

    stamp = stamp or datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = RUNS_DIR / stamp
    videos = run_dir / "videos"
    for path in (run_dir, videos):
        path.mkdir(parents=True, exist_ok=True)

    RUN_DIR = run_dir
    VIDEOS_DIR = videos
    SCREENSHOTS_DIR = run_dir
    TRACES_DIR = run_dir
    REPORT_DIR = run_dir
    HTML_REPORTS_DIR = run_dir
    JUNIT_REPORTS_DIR = run_dir

    # Pointer for CI / humans: which stamp is the newest run.
    try:
        (RESULTS_DIR / "latest.txt").write_text(f"{stamp}\n", encoding="utf-8")
    except OSError:
        pass
    return run_dir

# One row per validation step. Timing is repeated so each row is self-contained.
TEST_CSV_COLUMNS = [
    "#",
    "בדיקה",
    "סטטוס בדיקה",
    "תאריך התחלה",
    "תאריך סיום",
    "משך (שניות)",
    "מה נבדק / סונן",
    "שאילתת DB",
    "פלט",
    "עבר או נכשל",
]

_current_report: ContextVar[TestRunReport | None] = ContextVar(
    "current_test_run_report", default=None
)
# Callables invoked with the step sentence when a phase starts. The reporting
# plugin registers the ReportPortal logger. This module stays free of that
# client. Listener errors are swallowed by log_step.
_step_listeners: list[Callable[[str], None]] = []
_run_book: ContextVar[RunReportBook | None] = ContextVar(
    "current_run_report_book", default=None
)

def get_current_report() -> TestRunReport | None:
    return _current_report.get()

def register_step_listener(callback: Callable[[str], None]) -> None:
    """Record a callback invoked with each validation step sentence."""
    if callback not in _step_listeners:
        _step_listeners.append(callback)

def get_run_book() -> RunReportBook | None:
    return _run_book.get()

def _compact(value: Any, *, max_len: int = 800) -> str:
    if isinstance(value, str):
        text = " ".join(value.split())
    else:
        text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text) > max_len:
        return text[: max_len - 3] + "..."
    return text

def classify_failure(error: str | None) -> str:
    """Label failure cause for CSV / humans."""
    text = error or ""
    if "[LOAD_TIMEOUT]" in text or "LoadTimeoutError" in text:
        return "כשל טעינה (timeout)"
    lower = text.lower()
    if any(
        token in lower
        for token in (
            "timeout",
            "exceeded",
            "err_internet",
            "err_connection",
            "err_name_not_resolved",
            "net::",
            "executable doesn't exist",
        )
    ):
        return "כשל טעינה / רשת"
    if "mismatch" in lower or "ui=" in lower and "db=" in lower:
        return "כשל נתונים (UI≠DB)"
    return "שגיאת הרצה"

def _short_error(error: str, *, max_len: int = 500) -> str:
    lines = [ln.strip() for ln in error.strip().splitlines() if ln.strip()]
    for line in reversed(lines):
        if line.startswith("E ") or "Error:" in line or "Exception:" in line:
            return _compact(line.lstrip("E ").strip(), max_len=max_len)
    first = lines[0] if lines else error
    return _compact(first, max_len=max_len)

def _format_timestamp(value: datetime | None) -> str:
    if value is None:
        return ""
    return value.strftime("%Y-%m-%d %H:%M:%S")

def _duration_seconds(started: datetime, finished: datetime | None) -> str:
    if finished is None:
        return ""
    return f"{max(0.0, (finished - started).total_seconds()):.2f}"

def _format_sql(sql: str, params: dict[str, Any] | None) -> str:
    sql_text = _compact(sql, max_len=2000)
    if not params:
        return sql_text
    relevant = {
        k: v
        for k, v in params.items()
        if v is not None or k in {"environment", "kpi_type", "group_column"}
    }
    return f"{sql_text} | פרמטרים: {_compact(relevant, max_len=400)}"

@dataclass
class ReportRow:
    action: str
    query: str
    output: str
    status: str  # עבר / נכשל / - (שלב ביניים)

class RunReportBook:
    """One CSV file for the entire pytest session."""

    def __init__(self) -> None:
        self.started_at = datetime.now()
        self.finished_at: datetime | None = None
        # Prefer the session run folder created in pytest_configure; fall back
        # so standalone use outside pytest still writes somewhere coherent.
        run_dir = RUN_DIR if RUN_DIR.parent == RUNS_DIR else init_run_dir()
        run_dir.mkdir(parents=True, exist_ok=True)
        self.path = run_dir / "run.csv"
        self._row_num = 0
        self._tests_passed = 0
        self._tests_failed = 0
        self._token: Token | None = None
        self._write_header()

    @classmethod
    def start(cls) -> RunReportBook:
        book = cls()
        book._token = _run_book.set(book)
        return book

    def stop_context(self) -> None:
        if self._token is not None:
            _run_book.reset(self._token)
            self._token = None

    def _write_header(self) -> None:
        with self.path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["שדה", "ערך"])
            writer.writerow(
                ["התחלת הרצה", self.started_at.strftime("%Y-%m-%d %H:%M:%S")]
            )
            writer.writerow([])
            writer.writerow(TEST_CSV_COLUMNS)

    def append_test(self, report: TestRunReport) -> None:
        if report.status == "עבר":
            self._tests_passed += 1
        elif report.status == "נכשל":
            self._tests_failed += 1

        with self.path.open("a", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            for row in report.rows:
                self._row_num += 1
                writer.writerow(
                    [
                        self._row_num,
                        report.test_name,
                        report.status,
                        *report.timing_cells(),
                        row.action,
                        row.query,
                        row.output,
                        row.status,
                    ]
                )

    def finalize(self) -> Path:
        self.finished_at = datetime.now()
        with self.path.open("a", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([])
            writer.writerow(["שדה", "ערך"])
            writer.writerow(
                ["סיום הרצה", _format_timestamp(self.finished_at)]
            )
            writer.writerow(
                [
                    "משך הרצה (שניות)",
                    _duration_seconds(self.started_at, self.finished_at),
                ]
            )
            writer.writerow(["בדיקות שעברו", self._tests_passed])
            writer.writerow(["בדיקות שנכשלו", self._tests_failed])
            writer.writerow(
                ["סה״כ בדיקות", self._tests_passed + self._tests_failed]
            )
        return self.path

class TestRunReport:
    """Accumulates one row per check for a single test; flushed into the run book."""

    __test__ = False

    def __init__(self, test_name: str):
        self.test_name = test_name
        self.started_at = datetime.now()
        self.finished_at: datetime | None = None
        self.status: str = "RUNNING"
        self.rows: list[ReportRow] = []
        self._token: Token | None = None
        self._last_db_query: str = ""

    @classmethod
    def start(cls, test_name: str) -> TestRunReport:
        report = cls(test_name)
        report._token = _current_report.set(report)
        return report

    def stop_context(self) -> None:
        if self._token is not None:
            _current_report.reset(self._token)
            self._token = None

    def add_row(
        self,
        action: str,
        output: str,
        status: str = "-",
        *,
        query: str = "",
    ) -> None:
        self.rows.append(
            ReportRow(action=action, query=query, output=output, status=status)
        )

    def timing_cells(self) -> list[str]:
        return [
            _format_timestamp(self.started_at),
            _format_timestamp(self.finished_at),
            _duration_seconds(self.started_at, self.finished_at),
        ]

    def timing_summary(self) -> str:
        started, finished, duration = self.timing_cells()
        return (
            f"{self.test_name} | {self.status} | "
            f"started={started} | finished={finished} | duration_s={duration}"
        )

    def finish(self, *, passed: bool, error: str | None = None) -> None:
        self.finished_at = datetime.now()
        self.status = "עבר" if passed else "נכשל"
        if error:
            category = classify_failure(error)
            self.add_row(category, _short_error(error), "נכשל")
        if not any(row.status in {"עבר", "נכשל"} for row in self.rows):
            self.add_row("סיכום בדיקה", self.test_name, self.status)

    def to_csv_text(self) -> str:
        """CSV snippet for this test only — attached to ReportPortal."""
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(TEST_CSV_COLUMNS)
        timing = self.timing_cells()
        for index, row in enumerate(self.rows, start=1):
            writer.writerow(
                [
                    index,
                    self.test_name,
                    self.status,
                    *timing,
                    row.action,
                    row.query,
                    row.output,
                    row.status,
                ]
            )
        return buffer.getvalue()

    def log_step(self, name: str) -> ReportRow:
        """Append one phase row and notify listeners. Listener errors are ignored."""
        row = ReportRow(action=name, query="", output="", status="-")
        self.rows.append(row)
        for listener in list(_step_listeners):
            try:
                listener(name)
            except Exception:
                pass
        return row

    def log_ui(self, message: str) -> None:
        self.add_row("UI", _compact(message), "-")

    def log_filter(self, slicer: str, value: str) -> None:
        self.add_row(f"סינון UI — {slicer}", value, "-")

    def log_kpi_read(self, kpi_type: str, value: int) -> None:
        self.add_row(f"תצוגת KPI — {kpi_type}", str(value), "-")

    def log_assertion(
        self,
        *,
        label: str,
        ui_value: Any,
        db_value: Any,
        passed: bool,
        filters: dict[str, Any] | None = None,
    ) -> None:
        filters_text = ""
        if filters:
            cleaned = {k: v for k, v in filters.items() if v is not None}
            if cleaned:
                filters_text = f" | פילטרים: {_compact(cleaned, max_len=200)}"
        self.add_row(
            f"השוואה {label}{filters_text}",
            f"UI={ui_value} | DB={db_value}",
            "עבר" if passed else "נכשל",
            query=self._last_db_query,
        )

    def log_db_query(
        self,
        *,
        method: str,
        sql: str,
        params: dict[str, Any] | None,
        result: Any,
    ) -> None:
        query_text = _format_sql(sql, params)
        self._last_db_query = query_text
        self.add_row(
            f"DB — {method}",
            _compact(result, max_len=400),
            "-",
            query=query_text,
        )


@contextmanager
def validation_step(name: str) -> Iterator[None]:
    """Record one phase on the current test report and re-raise any error.

    A missing report yields without recording. Skip stays an in-progress row.
    Assertion failures and pytest.fail mark that same row failed.
    """
    report = get_current_report()
    if report is None:
        yield
        return
    row = report.log_step(name)
    try:
        yield
    except KeyboardInterrupt:
        raise
    except SystemExit:
        raise
    except BaseException as exc:
        # pytest.skip.Exception is a BaseException, not a product failure.
        # pytest.fail.Exception is also a BaseException and must mark the row.
        skipped = False
        try:
            import pytest

            skipped = isinstance(exc, pytest.skip.Exception)
        except Exception:
            skipped = type(exc).__name__ == "Skipped"
        if not skipped:
            row.status = "נכשל"
        raise

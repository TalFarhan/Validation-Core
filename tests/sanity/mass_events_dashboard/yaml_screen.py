"""Golden walk for the Mass Events dashboard block."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re

import yaml

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "mass_events"
    / "dashboard_mass_events.yaml"
)
_BIDI_MARKS = ("\u200e", "\u200f", "\u202a", "\u202b", "\u202c")
_ANCHOR = "העוגן לא נמצא ולכן הבלוק לא נבדק"
_SKIP_SCREEN = {"title"}
FINDINGS: list[dict] = []


def _plain(raw) -> str:
    """Trim display text and drop Power BI bidi marks."""
    text = "" if raw is None else str(raw)
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    return text.strip()


def _fold_quotes(text) -> str:
    """Treat ASCII quotes and Hebrew gershayim as the same character."""
    return _plain(text).replace("\u05f4", '"').replace("״", '"')


def _anchor(path: str) -> AssertionError:
    return AssertionError(f"{path}: {_ANCHOR}")


def _mismatch(path: str, actual, expected) -> AssertionError:
    return AssertionError(f"{path}: ui={actual!r} golden={expected!r}")


def _numeric_text(raw) -> str:
    return (
        _plain(raw)
        .replace(",", "")
        .replace(" ", "")
        .replace("%", "")
        .replace("\u00a0", "")
        .replace("\u202f", "")
    )


def load_dashboard() -> dict:
    """The `dashboard` mapping from the Mass Events golden file."""
    with _GOLDEN_RECORD.open(encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}
    block = loaded.get("dashboard")
    if not isinstance(block, dict):
        raise AssertionError("dashboard is not a mapping")
    return block


def record_finding(kind: str, path: str, detail: str) -> None:
    FINDINGS.append({"kind": kind, "path": path, "detail": detail})


def _assert_value(path: str, actual, expected) -> None:
    if expected is None:
        return
    if isinstance(expected, bool):
        if actual is not expected:
            raise _mismatch(path, actual, expected)
        return
    if isinstance(expected, int) and not isinstance(expected, bool):
        match = re.search(r"-?\d+", _numeric_text(actual))
        parsed = int(match.group(0)) if match else actual
        if parsed != expected:
            raise _mismatch(path, actual, expected)
        return
    if isinstance(expected, float):
        match = re.search(r"-?\d+(?:\.\d+)?", _numeric_text(actual))
        parsed = float(match.group(0)) if match else actual
        if parsed != expected:
            raise _mismatch(path, actual, expected)
        return
    golden = _fold_quotes(expected)
    painted = _fold_quotes(actual)
    if golden.endswith("..."):
        prefix = golden[:-3]
        if not painted.startswith(prefix):
            raise _mismatch(path, actual, expected)
        record_finding(
            "Display/UX Limitation",
            path,
            "golden value is truncated; prefix matched",
        )
        return
    if painted != golden:
        raise _mismatch(path, actual, expected)


def _row_identity(row: dict, keys: tuple[str, ...]) -> tuple:
    parts = []
    for key in keys:
        value = row.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            parts.append((key, value))
            continue
        digits = _numeric_text(value)
        if re.fullmatch(r"-?\d+", digits or ""):
            parts.append((key, int(digits)))
            continue
        text = _fold_quotes(value)
        if text.endswith("..."):
            parts.append((key, text[:-3]))
        else:
            parts.append((key, text))
    return tuple(parts)


def _ident_match(actual_row: dict, golden_row: dict, keys: tuple[str, ...]) -> bool:
    for key in keys:
        gold = golden_row.get(key)
        got = actual_row.get(key)
        if isinstance(gold, int) and not isinstance(gold, bool):
            match = re.search(r"-?\d+", _numeric_text(got))
            if not match or int(match.group(0)) != gold:
                return False
            continue
        g = _fold_quotes(gold)
        a = _fold_quotes(got)
        if g.endswith("..."):
            if not a.startswith(g[:-3]) and not g[:-3].startswith(a[: max(len(a) - 3, 0)]):
                if not (a.startswith(g[:-3]) or g.startswith(a.rstrip("."))):
                    return False
        elif a != g and not a.startswith(g) and not g.startswith(a):
            return False
    return True


def _assert_rows(path: str, actual_rows, golden_rows, identity: tuple[str, ...]) -> None:
    if not isinstance(actual_rows, list):
        raise _anchor(path)
    if golden_rows and not actual_rows:
        raise AssertionError(f"{path}: ui=[] golden={golden_rows!r}")
    for index, gold in enumerate(golden_rows):
        if not isinstance(gold, dict):
            continue
        row_path = f"{path}[{index}]"
        actual = next(
            (
                row
                for row in actual_rows
                if isinstance(row, dict) and _ident_match(row, gold, identity)
            ),
            None,
        )
        if actual is None:
            raise _anchor(row_path)
        for field, value in gold.items():
            if value is None:
                continue
            if field not in actual:
                raise _anchor(f"{row_path}.{field}")
            _assert_value(f"{row_path}.{field}", actual.get(field), value)


def assert_screen_matches(actual, golden: dict, path: str) -> None:
    """Compare one UI screen reading to the golden screen block."""
    if not isinstance(golden, dict):
        raise AssertionError(f"{path} is not a mapping")
    if not isinstance(actual, dict):
        raise _anchor(path)
    if "date" in golden and golden.get("date") is not None:
        if "date" not in actual:
            raise _anchor(f"{path}.date")
        _assert_value(f"{path}.date", actual.get("date"), golden.get("date"))
    if isinstance(golden.get("filters"), dict):
        actual_filters = actual.get("filters")
        if not isinstance(actual_filters, dict):
            raise _anchor(f"{path}.filters")
        for key, expected in golden["filters"].items():
            if expected is None:
                continue
            if key not in actual_filters:
                raise _anchor(f"{path}.filters.{key}")
            got = actual_filters.get(key)
            if isinstance(expected, list):
                if not isinstance(got, list):
                    got = [got]
                for item in expected:
                    if not any(
                        _fold_quotes(item) in _fold_quotes(shown)
                        or _fold_quotes(shown) == _fold_quotes(item)
                        for shown in got
                    ):
                        raise _mismatch(f"{path}.filters.{key}", got, expected)
            else:
                _assert_value(f"{path}.filters.{key}", got, expected)
    if isinstance(golden.get("summary"), dict):
        actual_summary = actual.get("summary")
        if not isinstance(actual_summary, dict):
            raise _anchor(f"{path}.summary")
        for key, expected in golden["summary"].items():
            if expected is None:
                continue
            if key not in actual_summary:
                raise _anchor(f"{path}.summary.{key}")
            _assert_value(f"{path}.summary.{key}", actual_summary.get(key), expected)
    if isinstance(golden.get("activities_status"), dict):
        _assert_activity_status(
            f"{path}.activities_status",
            actual.get("activities_status"),
            golden["activities_status"],
        )
    if isinstance(golden.get("events_status"), dict):
        _assert_event_status(
            f"{path}.events_status",
            actual.get("events_status"),
            golden["events_status"],
        )


def _assert_activity_status(path: str, actual, golden: dict) -> None:
    if not isinstance(actual, dict):
        raise _anchor(path)
    identity = ("institution", "activity", "activity_date", "participants")
    for key, group in golden.items():
        if not isinstance(group, dict):
            continue
        group_path = f"{path}.{key}"
        got = actual.get(key)
        if not isinstance(got, dict):
            raise _anchor(group_path)
        for field in ("label", "description", "count", "visible_rows_count"):
            if field not in group or group.get(field) is None:
                continue
            if field not in got:
                raise _anchor(f"{group_path}.{field}")
            _assert_value(f"{group_path}.{field}", got.get(field), group.get(field))
        rows = group.get("activities")
        if rows is None:
            continue
        painted = got.get("activities") or []
        if group.get("count") == 0 and painted:
            raise _mismatch(f"{group_path}.activities", painted, [])
        _assert_rows(f"{group_path}.activities", painted, rows, identity)


def _assert_event_status(path: str, actual, golden: dict) -> None:
    if not isinstance(actual, dict):
        raise _anchor(path)
    identity = ("name",)
    for key, group in golden.items():
        if not isinstance(group, dict):
            continue
        group_path = f"{path}.{key}"
        got = actual.get(key)
        if not isinstance(got, dict):
            raise _anchor(group_path)
        for field in (
            "label",
            "description",
            "planned_events",
            "upcoming_events",
            "cancelled_events",
        ):
            if field not in group or group.get(field) is None:
                continue
            if field not in got:
                raise _anchor(f"{group_path}.{field}")
            _assert_value(f"{group_path}.{field}", got.get(field), group.get(field))
        rows = group.get("events")
        if rows is None:
            continue
        painted = got.get("events") or []
        if group.get("planned_events") == 0 and painted:
            raise _mismatch(f"{group_path}.events", painted, [])
        _assert_rows(f"{group_path}.events", painted, rows, identity)


def _as_int(raw) -> int | None:
    match = re.search(r"-?\d+", _numeric_text(raw))
    return int(match.group(0)) if match else None


def _listed_rows(actual: dict, status_key: str, rows_key: str) -> list[dict]:
    status = actual.get(status_key) or {}
    rows: list[dict] = []
    if not isinstance(status, dict):
        return rows
    for group in status.values():
        if isinstance(group, dict):
            for row in group.get(rows_key) or []:
                if isinstance(row, dict):
                    rows.append(row)
    return rows


def assert_screen1_derived_rules(actual: dict, golden: dict, path: str) -> None:
    summary = (actual.get("summary") or {}).get("total_planned_activities")
    total = _as_int(summary)
    status = actual.get("activities_status") or {}
    counts = []
    if isinstance(status, dict):
        for group in status.values():
            if isinstance(group, dict):
                counts.append(_as_int(group.get("count")) or 0)
    if total is not None and counts and sum(counts) != total:
        raise _mismatch(f"{path}.activities_status.count_sum", sum(counts), total)
    filters = golden.get("filters") or {}
    areas = filters.get("guidance_area") or []
    if isinstance(areas, str):
        areas = [areas]
    low = filters.get("participants_min")
    high = filters.get("participants_max")
    labels = {
        key: (group or {}).get("label")
        for key, group in (golden.get("activities_status") or {}).items()
        if isinstance(group, dict)
    }
    for row in _listed_rows(actual, "activities_status", "activities"):
        area = _fold_quotes(row.get("guidance_area"))
        if areas and area and not any(_fold_quotes(item) == area for item in areas):
            raise _mismatch(f"{path}.activities.guidance_area", area, areas)
        participants = _as_int(row.get("participants"))
        if participants is not None and isinstance(low, int) and participants < low:
            raise _mismatch(f"{path}.activities.participants", participants, low)
        if participants is not None and isinstance(high, int) and participants > high:
            raise _mismatch(f"{path}.activities.participants", participants, high)
        policy = _fold_quotes(row.get("defense_policy"))
        if policy and labels:
            allowed = {_fold_quotes(label) for label in labels.values() if label}
            if policy not in allowed and not any(policy in label or label in policy for label in allowed):
                raise _mismatch(f"{path}.activities.defense_policy", policy, sorted(allowed))


def _parse_stamp(raw) -> datetime | None:
    text = _plain(raw).replace(",", " ")
    for fmt in ("%d/%m/%y %H:%M", "%d/%m/%Y %H:%M", "%d/%m/%y, %H:%M"):
        try:
            return datetime.strptime(_plain(raw), fmt)
        except ValueError:
            continue
    match = re.search(
        r"(\d{1,2}/\d{1,2}/\d{2,4}).*?(\d{1,2}:\d{2})",
        text,
    )
    if not match:
        return None
    date_part, time_part = match.group(1), match.group(2)
    for fmt in ("%d/%m/%y %H:%M", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(f"{date_part} {time_part}", fmt)
        except ValueError:
            continue
    return None


def assert_screen2_derived_rules(actual: dict, golden: dict, path: str) -> None:
    summary = actual.get("summary") or {}
    status = actual.get("events_status") or {}
    for field in ("planned_events", "upcoming_events", "cancelled_events"):
        total = _as_int(summary.get(field))
        parts = []
        if isinstance(status, dict):
            for group in status.values():
                if isinstance(group, dict):
                    parts.append(_as_int(group.get(field)) or 0)
        if total is not None and parts and sum(parts) != total:
            raise _mismatch(f"{path}.events_status.{field}_sum", sum(parts), total)
    filters = golden.get("filters") or {}
    areas = filters.get("guidance_area") or []
    if isinstance(areas, str):
        areas = [areas]
    low = filters.get("participants_min")
    high = filters.get("participants_max")
    for row in _listed_rows(actual, "events_status", "events"):
        area = _fold_quotes(row.get("guidance_area"))
        if areas and area and not any(_fold_quotes(item) == area for item in areas):
            raise _mismatch(f"{path}.events.guidance_area", area, areas)
        participants = _as_int(row.get("participants"))
        if participants is not None and isinstance(low, int) and participants < low:
            raise _mismatch(f"{path}.events.participants", participants, low)
        if participants is not None and isinstance(high, int) and participants > high:
            raise _mismatch(f"{path}.events.participants", participants, high)
        start = _parse_stamp(row.get("start_time"))
        end = _parse_stamp(row.get("end_time"))
        if start and end and start > end:
            record_finding(
                "Source Data Anomaly",
                f"{path}.events.start_time",
                f"start {row.get('start_time')!r} is after end {row.get('end_time')!r}",
            )


def assert_notice_matches(actual, golden) -> None:
    if golden is None:
        return
    if not _plain(actual):
        raise _anchor("dashboard.notice")
    if _fold_quotes(golden) not in _fold_quotes(actual) and _fold_quotes(actual) != _fold_quotes(golden):
        raise _mismatch("dashboard.notice", actual, golden)


def assert_title_matches(actual, golden) -> None:
    if golden is None:
        return
    if not _plain(actual):
        raise _anchor("dashboard.title")
    painted = _fold_quotes(actual)
    expected = _fold_quotes(golden)
    if expected not in painted and painted != expected:
        raise _mismatch("dashboard.title", actual, golden)


def assert_map_legend_matches(actual, golden: dict) -> None:
    if not isinstance(golden, dict):
        return
    if not isinstance(actual, dict):
        raise _anchor("dashboard.map_legend")
    painted = _fold_quotes(actual.get("text") or actual)
    for item in golden.get("mass_events") or []:
        if not isinstance(item, dict):
            continue
        label = item.get("label")
        if label and _fold_quotes(label) not in painted:
            raise _mismatch("dashboard.map_legend.mass_events.label", actual, label)
        marker = item.get("marker")
        if marker:
            if actual.get("mass_events_marker"):
                _assert_value(
                    "dashboard.map_legend.mass_events.marker",
                    actual.get("mass_events_marker"),
                    marker,
                )
            else:
                record_finding(
                    "Display/UX Limitation",
                    "dashboard.map_legend.mass_events.marker",
                    "Blocked: marker glyph is not queryable",
                )
    nature = (golden.get("nature_center_reports") or {}).get("marker")
    if nature:
        if actual.get("nature_center_marker"):
            _assert_value(
                "dashboard.map_legend.nature_center_reports.marker",
                actual.get("nature_center_marker"),
                nature,
            )
        elif _fold_quotes(nature) not in painted:
            record_finding(
                "Display/UX Limitation",
                "dashboard.map_legend.nature_center_reports.marker",
                "Blocked: marker glyph is not queryable",
            )
    for policy in golden.get("current_defense_policy") or []:
        if _fold_quotes(policy) not in painted:
            raise _mismatch(
                "dashboard.map_legend.current_defense_policy",
                actual,
                policy,
            )

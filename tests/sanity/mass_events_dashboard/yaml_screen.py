"""Golden walk for the Mass Events dashboard block."""

from __future__ import annotations

from datetime import datetime, timedelta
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
_DYNAMIC_DATES = {"", "today", "current", "default"}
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
    all_errors: list[str] = []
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
            all_errors.append(str(_anchor(row_path)))
            continue
        for field, value in gold.items():
            if value is None:
                continue
            if field not in actual:
                all_errors.append(str(_anchor(f"{row_path}.{field}")))
                continue
            try:
                _assert_value(f"{row_path}.{field}", actual.get(field), value)
            except AssertionError as exc:
                all_errors.append(str(exc))
    if all_errors:
        raise AssertionError("\n".join(all_errors))


def assert_screen_matches(actual, golden: dict, path: str) -> None:
    """Compare one UI screen reading to the golden screen block."""
    if not isinstance(golden, dict):
        raise AssertionError(f"{path} is not a mapping")
    if not isinstance(actual, dict):
        raise _anchor(path)
    errors: list[str] = []

    def _keep(check) -> None:
        try:
            check()
        except AssertionError as exc:
            errors.append(str(exc))

    if "date" in golden:
        if "date" not in actual:
            errors.append(str(_anchor(f"{path}.date")))
        elif _is_dynamic_date(golden.get("date")):
            if not _plain(actual.get("date")):
                errors.append(str(_anchor(f"{path}.date")))
        elif golden.get("date") is not None:
            _keep(lambda: _assert_value(f"{path}.date", actual.get("date"), golden.get("date")))
    if isinstance(golden.get("filters"), dict):
        actual_filters = actual.get("filters")
        if not isinstance(actual_filters, dict):
            errors.append(str(_anchor(f"{path}.filters")))
        else:
            for key, expected in golden["filters"].items():
                if expected is None:
                    continue
                if key not in actual_filters:
                    errors.append(str(_anchor(f"{path}.filters.{key}")))
                    continue
                got = actual_filters.get(key)
                if (
                    isinstance(expected, str)
                    and _plain(expected).startswith("כלל ")
                    and "אין נתונים" in _plain(got)
                ):
                    continue
                if isinstance(expected, list):
                    if not isinstance(got, list):
                        got = [got]
                    for item in expected:
                        if not any(
                            _fold_quotes(item) in _fold_quotes(shown)
                            or _fold_quotes(shown) == _fold_quotes(item)
                            for shown in got
                        ):
                            errors.append(str(_mismatch(f"{path}.filters.{key}", got, expected)))
                else:
                    _keep(
                        lambda key=key, got=got, expected=expected: _assert_value(
                            f"{path}.filters.{key}", got, expected
                        )
                    )
    if isinstance(golden.get("summary"), dict):
        actual_summary = actual.get("summary")
        if not isinstance(actual_summary, dict):
            errors.append(str(_anchor(f"{path}.summary")))
        else:
            for key, expected in golden["summary"].items():
                if expected is None:
                    continue
                if key not in actual_summary:
                    errors.append(str(_anchor(f"{path}.summary.{key}")))
                    continue
                _keep(
                    lambda key=key, expected=expected: _assert_value(
                        f"{path}.summary.{key}", actual_summary.get(key), expected
                    )
                )
    # Listed rows belong to rows_date. The default read stays on today, so
    # existence is checked separately after that start date is selected.
    include_rows = not golden.get("rows_date")
    if isinstance(golden.get("activities_status"), dict):
        _keep(
            lambda: _assert_activity_status(
                f"{path}.activities_status",
                actual.get("activities_status"),
                golden["activities_status"],
                include_rows=include_rows,
            )
        )
    if isinstance(golden.get("events_status"), dict):
        _keep(
            lambda: _assert_event_status(
                f"{path}.events_status",
                actual.get("events_status"),
                golden["events_status"],
                include_rows=include_rows,
            )
        )
    if errors:
        raise AssertionError("\n".join(errors))


def _assert_activity_status(path: str, actual, golden: dict, include_rows: bool = True) -> None:
    if not isinstance(actual, dict):
        raise _anchor(path)
    identity = ("institution", "activity", "activity_date", "participants")
    group_errors: list[str] = []
    for key, group in golden.items():
        if not isinstance(group, dict):
            continue
        group_path = f"{path}.{key}"
        got = actual.get(key)
        if not isinstance(got, dict):
            group_errors.append(str(_anchor(group_path)))
            continue
        field_errors: list[str] = []
        for field in ("label", "description", "count", "visible_rows_count"):
            if field not in group or group.get(field) is None:
                continue
            if field not in got:
                field_errors.append(str(_anchor(f"{group_path}.{field}")))
                continue
            try:
                _assert_value(f"{group_path}.{field}", got.get(field), group.get(field))
            except AssertionError as exc:
                field_errors.append(str(exc))
        rows = group.get("activities")
        if rows is None:
            group_errors.extend(field_errors)
            continue
        painted = got.get("activities") or []
        if group.get("count") == 0 and painted:
            field_errors.append(str(_mismatch(f"{group_path}.activities", painted, [])))
        if rows and include_rows:
            try:
                _assert_rows(f"{group_path}.activities", painted, rows, identity)
            except AssertionError as exc:
                field_errors.append(str(exc))
        group_errors.extend(field_errors)
    if group_errors:
        raise AssertionError("\n".join(group_errors))


def _assert_event_status(path: str, actual, golden: dict, include_rows: bool = True) -> None:
    if not isinstance(actual, dict):
        raise _anchor(path)
    identity = ("name",)
    group_errors: list[str] = []
    for key, group in golden.items():
        if not isinstance(group, dict):
            continue
        group_path = f"{path}.{key}"
        got = actual.get(key)
        if not isinstance(got, dict):
            group_errors.append(str(_anchor(group_path)))
            continue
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
                group_errors.append(str(_anchor(f"{group_path}.{field}")))
                continue
            try:
                _assert_value(f"{group_path}.{field}", got.get(field), group.get(field))
            except AssertionError as exc:
                group_errors.append(str(exc))
        rows = group.get("events")
        if rows is None:
            continue
        painted = got.get("events") or []
        if group.get("planned_events") == 0 and painted:
            group_errors.append(str(_mismatch(f"{group_path}.events", painted, [])))
        if rows and include_rows:
            try:
                _assert_rows(f"{group_path}.events", painted, rows, identity)
            except AssertionError as exc:
                group_errors.append(str(exc))
    if group_errors:
        raise AssertionError("\n".join(group_errors))


def _is_dynamic_date(raw) -> bool:
    return _plain(raw).lower() in _DYNAMIC_DATES or raw is None


def parse_display_date(raw) -> datetime | None:
    text = _plain(raw)
    match = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", text)
    if match:
        try:
            return datetime(int(match.group(3)), int(match.group(2)), int(match.group(1)))
        except ValueError:
            return None
    for fmt in ("%d/%m/%y", "%d/%m/%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(text.split(",")[0].strip(), fmt)
        except ValueError:
            continue
    return None


def earlier_start_date(painted_date) -> datetime | None:
    parsed = parse_display_date(painted_date)
    if parsed is None:
        return None
    return parsed - timedelta(days=1)


def _as_int(raw) -> int | None:
    match = re.search(r"-?\d+", _numeric_text(raw))
    return int(match.group(0)) if match else None


def _require_count(path: str, raw) -> int:
    if raw is None or _plain(raw).lower() in {"", "nan", "undefined", "none"}:
        raise AssertionError(f"{path}: ui={raw!r} golden='non-negative integer'")
    value = _as_int(raw)
    if value is None or value < 0:
        raise AssertionError(f"{path}: ui={raw!r} golden='non-negative integer'")
    return value


def screen_total(actual: dict, screen: str) -> int:
    summary = actual.get("summary") or {}
    if screen == "screen1":
        return _require_count("summary.total_planned_activities", summary.get("total_planned_activities"))
    return _require_count("summary.planned_events", summary.get("planned_events"))


def visible_rows(actual: dict, status_key: str, rows_key: str) -> list[dict]:
    return _listed_rows(actual, status_key, rows_key)


def _row_outside_area(rows: list[dict], area: str) -> bool:
    wanted = _fold_quotes(area)
    for row in rows:
        painted = _fold_quotes(row.get("guidance_area"))
        if painted and painted != wanted:
            return True
    return False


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


def assert_guidance_area_applied(actual: dict, golden: dict, path: str) -> None:
    areas = ((golden.get("filters") or {}).get("guidance_area")) or []
    if isinstance(areas, str):
        areas = [areas]
    painted = ((actual.get("filters") or {}).get("guidance_area")) or []
    if not isinstance(painted, list):
        painted = [painted]
    shown = " ".join(_fold_quotes(item) for item in painted)
    for item in areas:
        if _fold_quotes(item) not in shown:
            raise _mismatch(f"{path}.filters.guidance_area", painted, areas)


def assert_filter_effect(
    unfiltered: dict,
    filtered: dict,
    golden: dict,
    path: str,
    screen: str,
) -> None:
    status_key = "activities_status" if screen == "screen1" else "events_status"
    rows_key = "activities" if screen == "screen1" else "events"
    areas = ((golden.get("filters") or {}).get("guidance_area")) or ["אילת"]
    area = areas[0] if isinstance(areas, list) else areas
    before = screen_total(unfiltered, screen)
    after = screen_total(filtered, screen)
    if after < 0 or before < 0:
        raise AssertionError(f"{path}.filter_effect: ui={after!r} golden='>= 0'")
    if after > before:
        raise AssertionError(
            f"{path}.filter_effect: filtered={after!r} unfiltered={before!r}"
        )
    if before == 0 and after != 0:
        raise AssertionError(
            f"{path}.filter_effect: filtered={after!r} unfiltered={before!r}"
        )
    unfiltered_rows = visible_rows(unfiltered, status_key, rows_key)
    if before > 0 and _row_outside_area(unfiltered_rows, str(area)):
        if after <= 0 or after >= before:
            raise AssertionError(
                f"{path}.filter_effect: filtered={after!r} unfiltered={before!r}"
            )


def assert_screen1_live_rules(actual: dict, golden: dict, path: str) -> None:
    total = screen_total(actual, "screen1")
    status = actual.get("activities_status") or {}
    counts = []
    if isinstance(status, dict):
        for key, group in status.items():
            if isinstance(group, dict):
                counts.append(_require_count(f"{path}.activities_status.{key}.count", group.get("count")))
    if counts and sum(counts) != total:
        raise AssertionError(
            f"{path}.activities_status.count_sum: ui={sum(counts)!r} golden={total!r}"
        )
    full = (status.get("full_activity") or {}) if isinstance(status, dict) else {}
    visible = full.get("visible_rows_count")
    if total > 0:
        visible_count = _require_count(f"{path}.full_activity.visible_rows_count", visible)
        if visible_count <= 0 or visible_count > total:
            raise AssertionError(
                f"{path}.full_activity.visible_rows_count: ui={visible_count!r} golden='1..{total}'"
            )
    start = parse_display_date(actual.get("date"))
    areas = ((golden.get("filters") or {}).get("guidance_area")) or []
    if isinstance(areas, str):
        areas = [areas]
    low = (golden.get("filters") or {}).get("participants_min")
    high = (golden.get("filters") or {}).get("participants_max")
    for row in visible_rows(actual, "activities_status", "activities"):
        area = _fold_quotes(row.get("guidance_area"))
        if areas and area and not any(_fold_quotes(item) == area for item in areas):
            raise _mismatch(f"{path}.activities.guidance_area", area, areas)
        activity_date = parse_display_date(row.get("activity_date"))
        if start and activity_date and activity_date.date() < start.date():
            raise AssertionError(
                f"{path}.activities.activity_date: ui={row.get('activity_date')!r} golden={actual.get('date')!r}"
            )
        participants = _as_int(row.get("participants"))
        if participants is not None and isinstance(low, int) and participants < low:
            raise _mismatch(f"{path}.activities.participants", participants, low)
        if participants is not None and isinstance(high, int) and participants > high:
            raise _mismatch(f"{path}.activities.participants", participants, high)


def assert_screen2_live_rules(actual: dict, golden: dict, path: str) -> None:
    summary = actual.get("summary") or {}
    status = actual.get("events_status") or {}
    for field in ("planned_events", "upcoming_events", "cancelled_events"):
        total = _require_count(f"{path}.summary.{field}", summary.get(field))
        parts = []
        if isinstance(status, dict):
            for key, group in status.items():
                if isinstance(group, dict):
                    parts.append(
                        _require_count(f"{path}.events_status.{key}.{field}", group.get(field))
                    )
        if parts and sum(parts) != total:
            raise AssertionError(
                f"{path}.events_status.{field}_sum: ui={sum(parts)!r} golden={total!r}"
            )
    areas = ((golden.get("filters") or {}).get("guidance_area")) or []
    if isinstance(areas, str):
        areas = [areas]
    low = (golden.get("filters") or {}).get("participants_min")
    high = (golden.get("filters") or {}).get("participants_max")
    for row in visible_rows(actual, "events_status", "events"):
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


def _golden_listed_rows(golden: dict, status_key: str, rows_key: str) -> list[dict]:
    status = golden.get(status_key) or {}
    rows: list[dict] = []
    if not isinstance(status, dict):
        return rows
    for group in status.values():
        if not isinstance(group, dict):
            continue
        for row in group.get(rows_key) or []:
            if isinstance(row, dict):
                rows.append(row)
    return rows


def assert_listed_rows_exist(actual: dict, golden: dict, path: str, screen: str) -> None:
    """Require the YAML sample rows, and allow any additional later rows."""
    rows_date = golden.get("rows_date")
    if not rows_date:
        return
    painted = parse_display_date(actual.get("date"))
    wanted = parse_display_date(rows_date)
    if painted is None or wanted is None or painted.date() != wanted.date():
        raise AssertionError(
            f"{path}.rows_date: ui={actual.get('date')!r} golden={rows_date!r}"
        )
    if screen == "screen1":
        status_key, rows_key = "activities_status", "activities"
        identity = ("institution", "activity", "activity_date", "participants")
    else:
        status_key, rows_key = "events_status", "events"
        identity = ("name",)
    listed = _golden_listed_rows(golden, status_key, rows_key)
    if not listed:
        return
    painted_rows = visible_rows(actual, status_key, rows_key)
    try:
        _assert_rows(f"{path}.{rows_key}", painted_rows, listed, identity)
    except AssertionError as exc:
        dates = sorted(
            {
                _plain(row.get("activity_date") or row.get("start_time"))
                for row in painted_rows
            }
        )
        raise AssertionError(
            f"{exc}\n{path}.{rows_key}: read={len(painted_rows)} dates={dates}"
        ) from exc
    if screen == "screen1":
        total = screen_total(actual, screen)
        if total <= len(listed):
            raise AssertionError(
                f"{path}.{rows_key}: ui_total={total!r} listed={len(listed)!r} "
                "golden='additional rows beyond the listed sample'"
            )


def assert_wider_range(earlier_count: int, later_count: int, path: str) -> None:
    if earlier_count < later_count:
        raise AssertionError(
            f"{path}.date_range: earlier={earlier_count!r} later={later_count!r}"
        )

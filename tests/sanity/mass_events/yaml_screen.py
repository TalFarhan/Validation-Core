"""Golden walk for the Mass Events dashboard block."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
import re
from tests.helpers.sanity_yaml.loader import load_yaml
from tests.helpers.sanity_yaml.compare import (
    PERCENT_NUMERIC,
    ComparisonRules,
    RowRules,
    assert_matches,
)
from core.text import (
    TRIM_DOUBLE_QUOTED_TEXT,
    TRIM_TEXT,
    normalize_text,
    numeric_text,
)

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "mass_events"
    / "dashboard_mass_events.yaml"
)
_ANCHOR = "העוגן לא נמצא ולכן הבלוק לא נבדק"
_SKIP_SCREEN = {"title"}
_DYNAMIC_DATES = {"", "today", "current", "default"}
FINDINGS: list[dict] = []


def _anchor(path: str) -> AssertionError:
    return AssertionError(f"{path}: {_ANCHOR}")


def _mismatch(path: str, actual, expected) -> AssertionError:
    return AssertionError(f"{path}: ui={actual!r} golden={expected!r}")


def load_dashboard() -> dict:
    """The `dashboard` mapping from the Mass Events golden file."""
    loaded = load_yaml(_GOLDEN_RECORD) or {}
    block = loaded.get("dashboard")
    if not isinstance(block, dict):
        raise AssertionError("dashboard is not a mapping")
    return block


def record_finding(kind: str, path: str, detail: str) -> None:
    FINDINGS.append({"kind": kind, "path": path, "detail": detail})


COMPARISON_RULES = ComparisonRules(
    text=TRIM_DOUBLE_QUOTED_TEXT,
    null_mode="ignore",
    value_mode="exact_numbers",
    numeric=PERCENT_NUMERIC,
    root="scalar",
    truncation_suffix="...",
    on_truncated=lambda path: record_finding(
        "Display/UX Limitation", path, "golden value is truncated; prefix matched"
    ),
)
ROW_RULES = RowRules(
    identity="loose",
    key_text=TRIM_DOUBLE_QUOTED_TEXT,
    text=TRIM_DOUBLE_QUOTED_TEXT,
    nested=False,
    skip_non_mapping_rows=True,
    require_fields=True,
    collect_errors=True,
)


def row_comparison_rules(fields: tuple[str, ...], path: str) -> ComparisonRules:
    """Rules for matching sample rows by prefix-tolerant identity fields."""
    return replace(
        COMPARISON_RULES,
        path=path,
        root="rows",
        strict_types=True,
        missing_reason=_ANCHOR,
        rows=replace(ROW_RULES, fields=fields),
    )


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
            if not normalize_text(actual.get("date"), rules=TRIM_TEXT):
                errors.append(str(_anchor(f"{path}.date")))
        elif golden.get("date") is not None:
            _keep(lambda: assert_matches(actual.get("date"), golden.get("date"), {}, rules=replace(COMPARISON_RULES, path=f"{path}.date")))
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
                    and normalize_text(expected, rules=TRIM_TEXT).startswith("כלל ")
                    and "אין נתונים" in normalize_text(got, rules=TRIM_TEXT)
                ):
                    continue
                if isinstance(expected, list):
                    if not isinstance(got, list):
                        got = [got]
                    for item in expected:
                        if not any(
                            normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) in normalize_text(shown, rules=TRIM_DOUBLE_QUOTED_TEXT)
                            or normalize_text(shown, rules=TRIM_DOUBLE_QUOTED_TEXT) == normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT)
                            for shown in got
                        ):
                            errors.append(str(_mismatch(f"{path}.filters.{key}", got, expected)))
                else:
                    _keep(
                        lambda key=key, got=got, expected=expected: assert_matches(got, expected, {}, rules=replace(COMPARISON_RULES, path=f"{path}.filters.{key}"))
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
                    lambda key=key, expected=expected: assert_matches(actual_summary.get(key), expected, {}, rules=replace(COMPARISON_RULES, path=f"{path}.summary.{key}"))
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
                assert_matches(got.get(field), group.get(field), {}, rules=replace(COMPARISON_RULES, path=f"{group_path}.{field}"))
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
                assert_matches(painted, rows, {}, rules=row_comparison_rules(identity, f"{group_path}.activities"))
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
                assert_matches(got.get(field), group.get(field), {}, rules=replace(COMPARISON_RULES, path=f"{group_path}.{field}"))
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
                assert_matches(painted, rows, {}, rules=row_comparison_rules(identity, f"{group_path}.events"))
            except AssertionError as exc:
                group_errors.append(str(exc))
    if group_errors:
        raise AssertionError("\n".join(group_errors))


def _is_dynamic_date(raw) -> bool:
    return normalize_text(raw, rules=TRIM_TEXT).lower() in _DYNAMIC_DATES or raw is None


def parse_display_date(raw) -> datetime | None:
    text = normalize_text(raw, rules=TRIM_TEXT)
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
    match = re.search(r"-?\d+", numeric_text(raw, rules=TRIM_TEXT))
    return int(match.group(0)) if match else None


def _require_count(path: str, raw) -> int:
    if raw is None or normalize_text(raw, rules=TRIM_TEXT).lower() in {"", "nan", "undefined", "none"}:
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
    wanted = normalize_text(area, rules=TRIM_DOUBLE_QUOTED_TEXT)
    for row in rows:
        painted = normalize_text(row.get("guidance_area"), rules=TRIM_DOUBLE_QUOTED_TEXT)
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
        area = normalize_text(row.get("guidance_area"), rules=TRIM_DOUBLE_QUOTED_TEXT)
        if areas and area and not any(normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) == area for item in areas):
            raise _mismatch(f"{path}.activities.guidance_area", area, areas)
        participants = _as_int(row.get("participants"))
        if participants is not None and isinstance(low, int) and participants < low:
            raise _mismatch(f"{path}.activities.participants", participants, low)
        if participants is not None and isinstance(high, int) and participants > high:
            raise _mismatch(f"{path}.activities.participants", participants, high)
        policy = normalize_text(row.get("defense_policy"), rules=TRIM_DOUBLE_QUOTED_TEXT)
        if policy and labels:
            allowed = {normalize_text(label, rules=TRIM_DOUBLE_QUOTED_TEXT) for label in labels.values() if label}
            if policy not in allowed and not any(policy in label or label in policy for label in allowed):
                raise _mismatch(f"{path}.activities.defense_policy", policy, sorted(allowed))


def _parse_stamp(raw) -> datetime | None:
    text = normalize_text(raw, rules=TRIM_TEXT).replace(",", " ")
    for fmt in ("%d/%m/%y %H:%M", "%d/%m/%Y %H:%M", "%d/%m/%y, %H:%M"):
        try:
            return datetime.strptime(normalize_text(raw, rules=TRIM_TEXT), fmt)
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
        area = normalize_text(row.get("guidance_area"), rules=TRIM_DOUBLE_QUOTED_TEXT)
        if areas and area and not any(normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) == area for item in areas):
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
    if not normalize_text(actual, rules=TRIM_TEXT):
        raise _anchor("dashboard.notice")
    if normalize_text(golden, rules=TRIM_DOUBLE_QUOTED_TEXT) not in normalize_text(actual, rules=TRIM_DOUBLE_QUOTED_TEXT) and normalize_text(actual, rules=TRIM_DOUBLE_QUOTED_TEXT) != normalize_text(golden, rules=TRIM_DOUBLE_QUOTED_TEXT):
        raise _mismatch("dashboard.notice", actual, golden)


def assert_title_matches(actual, golden) -> None:
    if golden is None:
        return
    if not normalize_text(actual, rules=TRIM_TEXT):
        raise _anchor("dashboard.title")
    painted = normalize_text(actual, rules=TRIM_DOUBLE_QUOTED_TEXT)
    expected = normalize_text(golden, rules=TRIM_DOUBLE_QUOTED_TEXT)
    if expected not in painted and painted != expected:
        raise _mismatch("dashboard.title", actual, golden)


def assert_map_legend_matches(actual, golden: dict) -> None:
    if not isinstance(golden, dict):
        return
    if not isinstance(actual, dict):
        raise _anchor("dashboard.map_legend")
    painted = normalize_text(actual.get("text") or actual, rules=TRIM_DOUBLE_QUOTED_TEXT)
    for item in golden.get("mass_events") or []:
        if not isinstance(item, dict):
            continue
        label = item.get("label")
        if label and normalize_text(label, rules=TRIM_DOUBLE_QUOTED_TEXT) not in painted:
            raise _mismatch("dashboard.map_legend.mass_events.label", actual, label)
        marker = item.get("marker")
        if marker:
            if actual.get("mass_events_marker"):
                assert_matches(actual.get("mass_events_marker"), marker, {}, rules=replace(COMPARISON_RULES, path="dashboard.map_legend.mass_events.marker"))
            elif normalize_text(marker, rules=TRIM_DOUBLE_QUOTED_TEXT) not in painted:
                raise _mismatch(
                    "dashboard.map_legend.mass_events.marker",
                    actual,
                    marker,
                )
    nature = (golden.get("nature_center_reports") or {}).get("marker")
    if nature:
        if actual.get("nature_center_marker"):
            assert_matches(actual.get("nature_center_marker"), nature, {}, rules=replace(COMPARISON_RULES, path="dashboard.map_legend.nature_center_reports.marker"))
        elif normalize_text(nature, rules=TRIM_DOUBLE_QUOTED_TEXT) not in painted:
            raise _mismatch(
                "dashboard.map_legend.nature_center_reports.marker",
                actual,
                nature,
            )
    for policy in golden.get("current_defense_policy") or []:
        if normalize_text(policy, rules=TRIM_DOUBLE_QUOTED_TEXT) not in painted:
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
    shown = " ".join(normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) for item in painted)
    for item in areas:
        if normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) not in shown:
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
        area = normalize_text(row.get("guidance_area"), rules=TRIM_DOUBLE_QUOTED_TEXT)
        if areas and area and not any(normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) == area for item in areas):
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
        area = normalize_text(row.get("guidance_area"), rules=TRIM_DOUBLE_QUOTED_TEXT)
        if areas and area and not any(normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) == area for item in areas):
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
        assert_matches(painted_rows, listed, {}, rules=row_comparison_rules(identity, f"{path}.{rows_key}"))
    except AssertionError as exc:
        dates = sorted(
            {
                normalize_text(row.get("activity_date") or row.get("start_time"), rules=TRIM_TEXT)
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

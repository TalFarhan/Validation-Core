"""Shape and placeholder rules for a sanity dashboard mapping."""

from __future__ import annotations

_PLACEHOLDERS = {"TODO", "TBD", "FIXME", "?", "??", "XXX"}
_VIEW_KINDS = {"composed_path", "summary"}


def validate_dashboard(document: dict) -> list[dict]:
    """Return ``{path, kind}`` records for ``null`` (skip) and ``"X"`` (presence).

    ``document`` is the ``dashboard`` mapping. Structural problems raise
    ``AssertionError`` starting with ``schema:``.
    """
    if not isinstance(document, dict):
        raise AssertionError("schema: dashboard: not a mapping")
    found: list[dict] = []
    for screen_key, screen in document.items():
        path = str(screen_key)
        if not isinstance(screen, dict):
            raise AssertionError(f"schema: {path}: screen is not a mapping")
        title = screen.get("title")
        if not isinstance(title, str) or not title.strip():
            raise AssertionError(f"schema: {path}.title: title is empty")
        if "view_code" in screen and not isinstance(screen.get("view_code"), str):
            raise AssertionError(f"schema: {path}.view_code: not a string")
        _tags(screen.get("tags"), f"{path}.tags")
        _filters(screen.get("filters"), f"{path}.filters", found)
        _tabs(screen.get("tabs"), f"{path}.tabs", found)
        if "summary_cards" in screen:
            _walk(screen.get("summary_cards"), f"{path}.summary_cards", found)
        if "event_breakdown" in screen:
            _walk(screen.get("event_breakdown"), f"{path}.event_breakdown", found)
    return found


def _filters(filters, path: str, found: list[dict]) -> None:
    if filters is None:
        return
    if not isinstance(filters, dict):
        raise AssertionError(f"schema: {path}: filters is not a mapping")
    for key, item in filters.items():
        leaf = f"{path}.{key}"
        if not isinstance(item, dict):
            raise AssertionError(f"schema: {leaf}: filter is not a mapping")
        if "value" not in item:
            raise AssertionError(f"schema: {leaf}.value: value is missing")
        value = item.get("value")
        label = item.get("label")
        if value is not None and (not isinstance(label, str) or not label.strip()):
            raise AssertionError(f"schema: {leaf}.label: label is missing")
        _leaf(value, f"{leaf}.value", found, allow_x=False)


def _tabs(tabs, path: str, found: list[dict]) -> None:
    if tabs is None:
        return
    if not isinstance(tabs, dict):
        raise AssertionError(f"schema: {path}: tabs is not a mapping")
    for key, tab in tabs.items():
        leaf = f"{path}.{key}"
        if not isinstance(tab, dict):
            raise AssertionError(f"schema: {leaf}: tab is not a mapping")
        label = tab.get("label")
        if not isinstance(label, str) or not label.strip():
            raise AssertionError(f"schema: {leaf}.label: label is missing")
        if not isinstance(tab.get("has_table"), bool):
            raise AssertionError(f"schema: {leaf}.has_table: has_table is not a boolean")
        _tags(tab.get("tags"), f"{leaf}.tags")
        if tab.get("has_table") is False and "table" in tab:
            raise AssertionError(f"schema: {leaf}.table: table is not allowed")
        if tab.get("has_table") is True:
            _table(tab.get("table"), f"{leaf}.table", found)
        for child_key, child in tab.items():
            if child_key in {"label", "has_table", "tags", "table"}:
                continue
            _walk(child, f"{leaf}.{child_key}", found)


def _table(table, path: str, found: list[dict]) -> None:
    if not isinstance(table, dict):
        raise AssertionError(f"schema: {path}: table is not a mapping")
    rows = table.get("rows")
    if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
        raise AssertionError(f"schema: {path}.rows: rows must be a list of mappings")
    for index, row in enumerate(rows):
        _walk(row, f"{path}.rows[{index}]", found)
    views = table.get("views")
    if views is None:
        return
    if not isinstance(views, dict):
        raise AssertionError(f"schema: {path}.views: views is not a mapping")
    source = rows[0]
    for name, view in views.items():
        _view(view, source, f"{path}.views.{name}", found)


def _view(view, source: dict, path: str, found: list[dict]) -> None:
    if not isinstance(view, dict):
        raise AssertionError(f"schema: {path}: view is not a mapping")
    kind = view.get("kind")
    if kind not in _VIEW_KINDS:
        raise AssertionError(f"schema: {path}.kind: kind is not supported")
    if kind == "composed_path":
        parts = view.get("parts")
        if not isinstance(parts, list) or not parts or not all(isinstance(part, str) and part for part in parts):
            raise AssertionError(f"schema: {path}.parts: parts is empty")
        if not isinstance(view.get("join"), str):
            raise AssertionError(f"schema: {path}.join: join is not a string")
        if not isinstance(view.get("path_field"), str) or not view.get("path_field"):
            raise AssertionError(f"schema: {path}.path_field: path_field is missing")
        for part in parts:
            if part not in source:
                raise AssertionError(f"schema: {path}.parts: {part} is not on the source row")
    else:
        if not isinstance(view.get("label"), str) or not str(view.get("label")).strip():
            raise AssertionError(f"schema: {path}.label: label is missing")
        if view.get("aggregate") != "copy_when_single":
            raise AssertionError(f"schema: {path}.aggregate: aggregate is not supported")
    overrides = view.get("overrides")
    if overrides is not None and not isinstance(overrides, dict):
        raise AssertionError(f"schema: {path}.overrides: overrides is not a mapping")
    _walk(overrides, f"{path}.overrides", found)


def _tags(tags, path: str) -> None:
    if tags is None:
        return
    if not isinstance(tags, list) or not all(isinstance(item, str) for item in tags):
        raise AssertionError(f"schema: {path}: tags is not a list of strings")


def _walk(node, path: str, found: list[dict]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            _walk(value, f"{path}.{key}", found)
        return
    if isinstance(node, list):
        for index, value in enumerate(node):
            _walk(value, f"{path}[{index}]", found)
        return
    _leaf(node, path, found, allow_x=True)


def _leaf(value, path: str, found: list[dict], *, allow_x: bool) -> None:
    if value is None:
        found.append({"path": path, "kind": "skip"})
        return
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        return
    if isinstance(value, str):
        if value == "X":
            if not allow_x:
                raise AssertionError(f"schema: {path}: X is not a filter value")
            found.append({"path": path, "kind": "presence"})
            return
        if value in _PLACEHOLDERS:
            raise AssertionError(f"schema: {path}: placeholder is not allowed")
        return
    raise AssertionError(f"schema: {path}: value is not a leaf")

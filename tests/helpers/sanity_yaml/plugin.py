"""Optional ``--sanity-tag`` filter. An empty value runs every block."""

from __future__ import annotations


def pytest_addoption(parser) -> None:
    parser.addoption(
        "--sanity-tag",
        action="store",
        default="",
        help="Run sanity parameters whose tags include this value.",
    )


def pytest_collection_modifyitems(config, items) -> None:
    tag = str(config.getoption("--sanity-tag") or "").strip()
    if not tag:
        return
    selected = []
    for item in items:
        callspec = getattr(item, "callspec", None)
        if callspec is None:
            selected.append(item)
            continue
        tags = callspec.params.get("tags") or []
        if tag in tags:
            selected.append(item)
    items[:] = selected

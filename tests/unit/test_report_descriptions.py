"""Offline check that every test docstring has the four ReportPortal sections."""

import ast
from pathlib import Path

from reports.test_run_report import validation_step

_LABELS = (
    "Objective:",
    "Preconditions / Active Filters:",
    "Test Steps:",
    "Expected Result:",
)
_ROOT = Path(__file__).resolve().parents[1]


def _test_functions(tree: ast.AST) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    found: list[ast.FunctionDef | ast.AsyncFunctionDef] = []
    for node in getattr(tree, "body", []):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith(
            "test_"
        ):
            found.append(node)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith(
                    "test_"
                ):
                    found.append(item)
    return found


def test_every_test_docstring_has_four_sections():
    """Objective: Every test function docstring carries the four section labels in order.

    Preconditions / Active Filters: None. The tests tree is on disk.

    Test Steps:
    1. Parse each tests/**/test_*.py file and read each test_* docstring.

    Expected Result: Objective, Preconditions / Active Filters, Test Steps, and Expected Result appear in that order, or the missing names are listed.
    """
    with validation_step(
        "Objective, Preconditions / Active Filters, Test Steps, and Expected Result appear in that order."
    ):
        missing: list[str] = []
        for path in sorted(_ROOT.rglob("test_*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for fn in _test_functions(tree):
                doc = ast.get_docstring(fn) or ""
                cursor = -1
                for label in _LABELS:
                    found_at = doc.find(label)
                    if found_at < 0 or found_at < cursor:
                        missing.append(f"{path.relative_to(_ROOT.parent)}::{fn.name}")
                        break
                    cursor = found_at
        assert not missing, "docstrings missing a section:\n" + "\n".join(missing)

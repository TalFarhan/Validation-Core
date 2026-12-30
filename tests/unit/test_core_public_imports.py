"""Pages must use public interfaces when accessing shared core functions."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _private(name):
    return isinstance(name, str) and name.startswith("_") and not name.startswith("__")


def _module_name(path):
    parts = list(path.relative_to(ROOT).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _load_modules():
    modules = {}
    for folder in ("core", "pages", "tests"):
        for path in (ROOT / folder).rglob("*.py"):
            modules[_module_name(path)] = ast.parse(path.read_text(encoding="utf-8-sig"))
    for path in ROOT.glob("*.py"):
        modules[path.stem] = ast.parse(path.read_text(encoding="utf-8-sig"))
    return modules


def _is_core(name):
    return name == "core" or name.startswith("core.")


class _Scanner:
    def __init__(self, modules):
        self.modules = modules
        self.core_functions = set()
        for module, tree in modules.items():
            if _is_core(module):
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _private(node.name):
                        self.core_functions.add((module, node.name))

    def absolute(self, module, node):
        if not node.level:
            return node.module or ""
        package = module if self._is_package(module) else module.rpartition(".")[0]
        parts = package.split(".") if package else []
        if node.level > 1:
            parts = parts[: len(parts) - (node.level - 1)]
        if node.module:
            parts.append(node.module)
        return ".".join(parts)

    def _is_package(self, module):
        return any(name.startswith(module + ".") for name in self.modules)

    def resolve(self, module, name, seen=None):
        """Return the core module that originally defines a private function."""
        seen = set() if seen is None else seen
        if (module, name) in seen:
            return None
        seen.add((module, name))
        if (module, name) in self.core_functions:
            return (module, name)
        tree = self.modules.get(module)
        if tree is None:
            return None
        for node in tree.body:
            if isinstance(node, ast.ImportFrom):
                source = self.absolute(module, node)
                for alias in node.names:
                    if (alias.asname or alias.name) == name:
                        found = self.resolve(source, alias.name, seen)
                        if found:
                            return found
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == name:
                        value = node.value
                        if isinstance(value, ast.Name):
                            found = self.resolve(module, value.id, seen)
                            if found:
                                return found
                        elif isinstance(value, ast.Attribute):
                            bindings = self.bindings(module, tree)
                            source = self.expression(value.value, bindings)
                            if source:
                                found = self.resolve(source, value.attr, seen)
                                if found:
                                    return found
        return None

    def dynamic_module(self, node):
        if not isinstance(node, ast.Call) or not node.args:
            return None
        func = node.func
        name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
        if name in ("import_module", "__import__"):
            arg = node.args[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                return arg.value
        return None

    def bindings(self, module, tree):
        result = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.asname:
                        result[alias.asname] = alias.name
                    else:
                        top = alias.name.split(".")[0]
                        result[top] = top
            elif isinstance(node, ast.ImportFrom):
                source = self.absolute(module, node)
                for alias in node.names:
                    candidate = f"{source}.{alias.name}"
                    if candidate in self.modules or any(
                        m.startswith(candidate + ".") for m in self.modules
                    ):
                        result[alias.asname or alias.name] = candidate
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                value = node.value
                source = self.dynamic_module(value) if value is not None else None
                if source:
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    for target in targets:
                        if isinstance(target, ast.Name):
                            result[target.id] = source
        return result

    def expression(self, node, bindings):
        dynamic = self.dynamic_module(node)
        if dynamic:
            return dynamic
        if isinstance(node, ast.Name):
            return bindings.get(node.id)
        if isinstance(node, ast.Attribute):
            parent = self.expression(node.value, bindings)
            if parent:
                candidate = f"{parent}.{node.attr}"
                if candidate in self.modules or any(
                    m.startswith(candidate + ".") for m in self.modules
                ):
                    return candidate
        return None

    def scan(self, module, tree):
        bindings = self.bindings(module, tree)
        found = []

        def record(node, source, name):
            origin = self.resolve(source, name)
            if origin:
                found.append((node.lineno, f"{origin[0]}.{origin[1]}"))

        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                source = self.absolute(module, node)
                for alias in node.names:
                    record(node, source, alias.name)
            elif isinstance(node, ast.Attribute):
                source = self.expression(node.value, bindings)
                if source:
                    record(node, source, node.attr)
            elif isinstance(node, ast.Call) and len(node.args) >= 2:
                func = node.func
                if isinstance(func, ast.Name) and func.id == "getattr":
                    source = self.expression(node.args[0], bindings)
                    attr = node.args[1]
                    if source and isinstance(attr, ast.Constant) and isinstance(attr.value, str):
                        record(node, source, attr.value)
        return sorted(set(found))


def test_pages_do_not_import_private_core_functions():
    """Objective: Ensure pages access shared core functions through public interfaces.

    Preconditions / Active Filters: The project source tree.

    Test Steps:
    1. Parse every module under pages/.
    2. Trace direct and indirect access to private core functions.

    Expected Result: No page obtains a private function from core.
    """
    modules = _load_modules()
    scanner = _Scanner(modules)
    violations = []
    for module, tree in sorted(modules.items()):
        if module == "pages" or module.startswith("pages."):
            for line, name in scanner.scan(module, tree):
                violations.append(f"{module}:{line}: {name}")
    assert not violations, "\n".join(violations)


@pytest.mark.parametrize(
    "source",
    [
        "from core.grid import _hidden",
        "from core.grid import _hidden as visible",
        "from pages.bridge import forwarded",
        "import core.grid\ncore.grid._hidden()",
        "import core.grid as grid\ngrid._hidden()",
        "from core import grid\ngrid._hidden()",
        "from core import grid\ngetattr(grid, '_hidden')",
        "import importlib\nimportlib.import_module('core.grid')._hidden()",
        "m = __import__('core.grid')\nm._hidden()",
        "from . import bridge\nbridge.forwarded()",
    ],
)
def test_private_access_forms_are_detected(source):
    """Objective: Detect every supported form of private core access.

    Preconditions / Active Filters: Synthetic core and page modules.

    Test Steps:
    1. Parse a page containing the selected access form.
    2. Scan the page for private core functions.

    Expected Result: The private function access is reported.
    """
    modules = {
        "core.grid": ast.parse("def _hidden(): pass\ndef visible(): pass"),
        "pages.bridge": ast.parse("from core.grid import _hidden as forwarded"),
    }
    found = _Scanner(modules).scan("pages.example", ast.parse(source))
    assert found and found[0][1] == "core.grid._hidden"


def test_public_and_inherited_access_is_allowed():
    """Objective: Allow public functions and inherited extension hooks.

    Preconditions / Active Filters: A synthetic core module.

    Test Steps:
    1. Scan a page that imports a public function and calls an inherited hook.

    Expected Result: No violation is reported.
    """
    modules = {"core.grid": ast.parse("def _hidden(): pass\ndef visible(): pass")}
    source = "from core.grid import visible\nclass Page:\n def run(self):\n  self._hidden()\n  visible()"
    assert _Scanner(modules).scan("pages.example", ast.parse(source)) == []

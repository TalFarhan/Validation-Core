"""Load a sanity YAML document and return its dashboard mapping."""

from pathlib import Path

import yaml


def load_yaml(path: Path):
    """Return the complete contents of a UTF-8 YAML file."""
    with Path(path).open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_dashboard(path: Path) -> dict:
    """Return the ``dashboard`` mapping from a UTF-8 YAML file.

    Raises ``AssertionError`` with a ``schema:`` prefix when the file is
    missing, the root is not a mapping, or ``dashboard`` is not a mapping.
    """
    location = Path(path)
    if not location.is_file():
        raise AssertionError(f"schema: {location}: file is missing")
    loaded = load_yaml(location)
    if not isinstance(loaded, dict):
        raise AssertionError(f"schema: {location}: root is not a mapping")
    block = loaded.get("dashboard")
    if not isinstance(block, dict):
        raise AssertionError(f"schema: {location}: dashboard is not a mapping")
    return block

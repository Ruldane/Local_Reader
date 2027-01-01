"""The dependency rule, checked: details depend on reading rules, never the reverse."""

import ast
from pathlib import Path

import pytest

import reader

ROOT = Path(reader.__file__).parent
STANDARD_ONLY = {"fastapi", "psycopg", "sqlalchemy", "pydantic", "pypdfium2", "defusedxml"}
LONGEST_FILE = 400


def imports(file: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


@pytest.mark.parametrize(
    ("layer", "may_use"),
    [
        ("domain", ("reader.domain",)),
        ("use_cases", ("reader.domain", "reader.use_cases")),
        ("adapters", ("reader.domain", "reader.adapters")),
    ],
)
def test_layers_only_look_inward(layer, may_use):
    for file in (ROOT / layer).rglob("*.py"):
        used = imports(file)
        outward = {m for m in used if m.startswith("reader.") and not m.startswith(may_use)}
        assert not outward, f"{file.name} reaches outward: {outward}"
        if layer != "adapters":
            libraries = {m.split(".")[0] for m in used} & STANDARD_ONLY
            assert not libraries, f"{file.name} depends on {libraries}"


def test_files_stay_small():
    for file in ROOT.rglob("*.py"):
        lines = len(file.read_text(encoding="utf-8").splitlines())
        assert lines <= LONGEST_FILE, f"{file.name} has {lines} lines"

"""The Windows exe installs only the declared dependencies, so nothing else may be imported at load time."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECLARED = {"cryptography", "pypdf", "pypdfium2", "PIL", "taxora"}


def _load_time_imports(node):
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if isinstance(child, ast.Import):
            yield from (a.name for a in child.names)
        elif isinstance(child, ast.ImportFrom) and child.level == 0:
            yield child.module
        else:
            yield from _load_time_imports(child)


def test_load_time_imports_are_declared_dependencies():
    bad = []
    for path in sorted((ROOT / "taxora").rglob("*.py")):
        for name in _load_time_imports(ast.parse(path.read_text(encoding="utf-8"))):
            top = name.split(".")[0]
            if top not in DECLARED and top not in sys.stdlib_module_names:
                bad.append(f"{path.relative_to(ROOT)}: {name}")
    assert bad == []

"""The shape of the code: layers, sizes, and nothing replaced behind another module's back."""

from __future__ import annotations

import ast
import re
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
PACKAGE = ROOT / "onlyrunes"
LAYERS = {"core": 0, "systems": 1, "content": 2, "web": 3, "cli": 4, "__main__": 5}
FILES = sorted(PACKAGE.rglob("*.py"))
TREES = {path: ast.parse(path.read_text()) for path in FILES}
MAX_FUNCTION, MAX_MODULE = 60, 500


def dotted(path: Path) -> str:
    return ".".join(path.relative_to(ROOT).with_suffix("").parts).removesuffix(".__init__")


def imports(tree: ast.AST) -> set[str]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("onlyrunes"):
            names = {f"{node.module}.{alias.name}" for alias in node.names}
            modules = {dotted(path) for path in FILES}
            found |= (names & modules) or {node.module}
        elif isinstance(node, ast.Import):
            found |= {a.name for a in node.names if a.name.startswith("onlyrunes")}
    return found


GRAPH = {dotted(path): imports(tree) for path, tree in TREES.items()}


def test_lower_layers_never_import_higher_ones() -> None:
    wrong = [
        f"{module} imports {used}"
        for module, uses in GRAPH.items()
        for used in uses
        if len(module.split(".")) > 1
        and len(used.split(".")) > 1
        and LAYERS[module.split(".")[1]] < LAYERS[used.split(".")[1]]
    ]
    assert not wrong, wrong


def test_no_import_cycles() -> None:
    state: dict[str, int] = defaultdict(int)

    def visit(module: str, path: list[str]) -> None:
        assert state[module] != 1, " -> ".join([*path, module])
        if state[module]:
            return
        state[module] = 1
        for used in GRAPH.get(module, ()):
            visit(used, [*path, module])
        state[module] = 2

    for module in GRAPH:
        visit(module, [])


def test_every_module_is_loaded_and_named_plainly() -> None:
    loaded = {name for uses in GRAPH.values() for name in uses}
    for path in FILES:
        assert not re.match(r"\d", path.name), f"{path.name} is numbered"
        if path.name not in ("__init__.py", "__main__.py", "cli.py", "api.py"):
            assert dotted(path) in loaded, f"nothing imports {dotted(path)}"


def test_modules_and_functions_are_short() -> None:
    long = []
    for path, tree in TREES.items():
        functions = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        lines = path.read_text().count("\n")
        if lines > MAX_MODULE and functions:  # one without functions is data or art
            long.append(f"{dotted(path)}: {lines} lines")
        long += [
            f"{dotted(path)}.{f.name}: {f.end_lineno - f.lineno + 1} lines"
            for f in functions
            if f.end_lineno and f.end_lineno - f.lineno + 1 > MAX_FUNCTION
        ]
    assert not long, "\n".join(long)


def test_every_module_says_what_it_is() -> None:
    silent = [dotted(p) for p, t in TREES.items() if len(ast.get_docstring(t) or "") < 15]
    assert not silent, silent


def test_nothing_is_redefined_or_patched() -> None:
    wrong = []
    for path, tree in TREES.items():
        names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef | ast.ClassDef)]
        wrong += [f"{dotted(path)}: {n} is defined twice" for n in set(names) if names.count(n) > 1]
        modules = {
            a.asname or a.name
            for n in tree.body
            if isinstance(n, ast.ImportFrom | ast.Import)
            for a in n.names
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.Global):
                wrong.append(f"{dotted(path)}:{node.lineno} global {node.names}")
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id in modules:
                        wrong.append(
                            f"{dotted(path)}:{node.lineno} replaces the imported {target.id}"
                        )
                    if (
                        isinstance(target, ast.Attribute)
                        and isinstance(target.value, ast.Name)
                        and target.value.id in modules - {"session"}
                    ):
                        wrong.append(f"{dotted(path)}:{node.lineno} patches {target.value.id}")
    assert not wrong, wrong


@pytest.mark.parametrize("word", ["getattr", "setattr", "hasattr"])
def test_player_state_needs_no_fallbacks(word: str) -> None:
    used = [
        f"{dotted(p)}:{n.lineno}"
        for p, t in TREES.items()
        for n in ast.walk(t)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == word
    ]
    assert not used, used

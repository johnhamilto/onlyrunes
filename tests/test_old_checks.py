"""Every check from before the tests moved to pytest is still made somewhere.

`golden/old_checks.tsv` lists each one, the test that makes it now, and the words that
name it there. Deleting or renaming such a test fails here: update the list with it."""

from __future__ import annotations

import ast
import re
from functools import cache
from pathlib import Path

TESTS = Path(__file__).parent
ROWS = [
    line.split("\t")
    for line in (TESTS / "golden" / "old_checks.tsv").read_text().split("\n")[1:]
    if line
]
CHECKS_BEFORE = 1536 + 50  # calls of check() in 58 scripts, and what audit.py reported


def _words(text: str) -> str:
    return re.sub(r"\W+", " ", text).strip().lower()


def _text(node: ast.AST) -> str:
    """A string as written, with {} for each value put into it."""
    if isinstance(node, ast.JoinedStr):
        return "".join(str(v.value) if isinstance(v, ast.Constant) else "{}" for v in node.values)
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else ""


@cache
def _functions(file: str) -> dict[str, tuple[int, str]]:
    """For each function: how many assertions it makes, and every string it uses,
    those in the file's own tables included."""
    body = ast.parse((TESTS / file).read_text()).body
    tables = {
        target.id: node.value
        for node in body
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    found = {}
    for function in body:
        if isinstance(function, ast.FunctionDef):
            nodes = list(ast.walk(function))
            names = {n.id for n in nodes if isinstance(n, ast.Name)}
            nodes += [n for name in names & set(tables) for n in ast.walk(tables[name])]
            asserts = sum(isinstance(n, ast.Assert) for n in nodes)
            found[function.name] = asserts, " | ".join(_words(_text(n)) for n in nodes)
    return found


def test_the_list_is_complete():
    assert len(ROWS) == CHECKS_BEFORE
    assert len({(old, line, label) for old, line, label, *_ in ROWS}) == CHECKS_BEFORE


def test_every_old_check_is_still_made():
    lost = []
    for old, line, label, file, test, words in ROWS:
        asserts, text = _functions(file).get(test, (0, ""))
        if not asserts or words not in text:
            lost.append(f"{old}:{line} {label!r} was in {file}::{test}")
    assert not lost, "\n".join(lost)

"""How the page's own files are organised."""

from __future__ import annotations

import re
from pathlib import Path

from onlyrunes.core.term import _CODES

ROOT = Path(__file__).parents[2]
PAGE = ROOT / "page"
SCRIPTS = {path.name: path.read_text() for path in sorted((PAGE / "js").glob("*.js"))}
HTML = (ROOT / "index.html").read_text()


def imports(name: str) -> list[str]:
    return re.findall(r'^import (?:[^"]*? from )?"\./([\w-]+\.js)";', SCRIPTS[name], re.M)


def test_the_html_holds_no_script_or_style() -> None:
    assert "<style" not in HTML
    bodies = re.findall(r"<script(?! type=\"importmap\")[^>]*>(.*?)</script>", HTML, re.S)
    assert len(bodies) == 2 and not any(body.strip() for body in bodies)


def test_every_file_is_used_and_exists() -> None:
    for wanted in re.findall(r'(?:src|href)="(page/[^"?]+)', HTML):
        assert (ROOT / wanted).exists(), wanted
    used = {name for script in SCRIPTS for name in imports(script)}
    assert used | {"main.js"} == set(SCRIPTS)
    assert {f"page/css/{path.name}" for path in (PAGE / "css").glob("*.css")} == set(
        re.findall(r'href="(page/css/[^"?]+)', HTML)
    )


def test_scripts_do_not_import_in_circles() -> None:
    done: set[str] = set()

    def visit(name: str, path: tuple[str, ...]) -> None:
        assert name not in path, " -> ".join([*path, name])
        if name not in done:
            for used in imports(name):
                visit(used, (*path, name))
            done.add(name)

    for script in SCRIPTS:
        visit(script, ())


def test_scripts_are_short_and_say_what_they_are() -> None:
    for name, text in SCRIPTS.items():
        assert text.startswith("// "), name
        assert text.count("\n") <= 200, name


def test_own_buttons_may_answer_every_sign_of_a_raid() -> None:
    """A word that is missing from the list in steps.js would make a button flee first."""
    allowed = SCRIPTS["steps.js"].split("const FIGHTING = /^((")[1].split(")")[0]
    folders = ("content/toa", "content/theatre", "systems/raids")
    code = "".join(f.read_text() for d in folders for f in (ROOT / "onlyrunes" / d).glob("*.py"))
    answers = set(re.findall(r'\("[A-Z][a-zA-Z ]+", f?"([a-z]+)[^"]*"\)', code)) - set(_CODES)
    assert len(answers) > 15 and answers <= set(allowed.split("|")), answers - set(
        allowed.split("|")
    )

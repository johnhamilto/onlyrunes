"""README and the automatic checks keep up with the repository."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
README = (ROOT / "README.md").read_text()


def test_readme_names_every_part_and_how_to_add_content() -> None:
    folders = ["archive", "onlyrunes", "page", "scripts", "tests"]
    folders += [
        f"onlyrunes/{p.name}"
        for p in (ROOT / "onlyrunes").iterdir()
        if p.is_dir() and p.name != "__pycache__"
    ]
    for folder in folders:
        assert f"`{folder}/`" in README, f"README does not mention {folder}/"
    assert "## Adding content" in README
    assert "tests/examples/lighthouse.py" in README


def test_paths_in_the_readme_exist() -> None:
    for path in re.findall(r"`([\w./-]+/[\w./-]*)`", README):
        assert (ROOT / path).exists(), path


def test_github_runs_the_checks() -> None:
    workflow = (ROOT / ".github" / "workflows" / "check.yml").read_text()
    assert "scripts/check" in workflow
    assert "push" in workflow

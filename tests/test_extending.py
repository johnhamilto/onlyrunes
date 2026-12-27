"""New content takes one new module: tests/examples/lighthouse.py adds a place, an item, a
skill, a boss and a quest, and nothing else in the game changes for it."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_one_module_adds_a_place_an_item_a_skill_a_boss_and_a_quest() -> None:
    played = subprocess.run(
        [sys.executable, ROOT / "tests" / "examples" / "play_lighthouse.py"],
        env={**os.environ, "PYTHONPATH": f"{ROOT}{os.pathsep}{ROOT / 'tests'}"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert played.returncode == 0, played.stderr
    assert "all from one module" in played.stdout

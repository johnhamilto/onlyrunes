"""The code the browser runs is the code in the repo, whole and loaded in a set order."""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).parents[1]
PACKED = zipfile.ZipFile(ROOT / "page" / "onlyrunes.zip")
SOURCES = {p.relative_to(ROOT).as_posix(): p for p in (ROOT / "onlyrunes").rglob("*.py")}
CONTENT = re.findall(
    r"^import (onlyrunes\.content\.\S+)", SOURCES["onlyrunes/content/__init__.py"].read_text(), re.M
)


def test_the_package_has_modules():
    assert len(SOURCES) >= 10


def test_every_packed_file_parses():
    for name in PACKED.namelist():
        assert ast.parse(PACKED.read(name), name).body, f"{name} is empty"


def test_the_packed_code_matches_the_source():
    assert set(PACKED.namelist()) == set(SOURCES), "run scripts/build"
    for name, path in SOURCES.items():
        assert PACKED.read(name) == path.read_bytes(), f"{name} is stale: run scripts/build"


def test_the_archive_shows_that_it_is_generated():
    dates = {entry.date_time for entry in PACKED.infolist()}
    assert dates == {(2026, 1, 1, 0, 0, 0)}, "packed by hand: only scripts/build sets this date"


def test_scripts_can_be_run_directly():
    for name in ("build", "check"):
        script = ROOT / "scripts" / name
        assert script.read_text().startswith("#!/usr/bin/env python3\n"), name
        assert os.access(script, os.X_OK), name


def test_no_content_is_loaded_twice():
    assert len(set(CONTENT)) == len(CONTENT)


def test_content_loads_in_the_order_listed():
    show = "import sys, onlyrunes.content; print(*sys.modules, sep='\\n')"
    run = subprocess.run(
        [sys.executable, "-c", show], cwd=ROOT, capture_output=True, text=True, check=True
    )
    loaded = run.stdout.split()
    places = [loaded.index(name) for name in CONTENT]
    assert places == sorted(places)

"""The game still says, shows and saves exactly what it did when these were recorded.

Each step of a playthrough is stored as short hashes of the text, the page and the save.
To see what changed, run `play.record(api, scenario, full=True)` on both versions."""

from __future__ import annotations

import pytest
from golden import play

from onlyrunes.web import api


@pytest.mark.parametrize("scenario", play.SCENARIOS, ids=lambda s: s.name)
def test_playthrough(scenario: play.Scenario) -> None:
    expected = (play.EXPECTED / f"{scenario.name}.tsv").read_text().splitlines()
    for step, (old, new) in enumerate(zip(expected, play.record(api, scenario), strict=True)):
        old_parts, new_parts = old.split("\t"), new.split("\t")
        changed = [
            part
            for part, a, b in zip(
                ("command", "text", "page", "save"), old_parts, new_parts, strict=True
            )
            if a != b
        ]
        assert not changed, f"step {step}, {new_parts[0]!r}: a different {', '.join(changed)}"


def test_lookup() -> None:
    api.enable_web()
    assert play.digest(api.web_lookup()) == (play.EXPECTED / "lookup.txt").read_text().strip()

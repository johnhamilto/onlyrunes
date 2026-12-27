"""Refusals teach: what you meant, what you can do here, and where to go."""

from __future__ import annotations

import pytest
from helpers import do, output

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.systems.skills.gathering import cmd_chop


def test_a_typo_suggests_the_verb():
    p = Player("Fumble")
    out = do(p, "chp")
    assert "chop" in out.lower() or "mean" in out.lower(), f"typo suggests the verb: {out}"


def test_a_tree_too_hard_lists_the_ones_you_can_chop():
    p = Player("Chopper")
    p.location = next(r for r, d in ROOMS.items() if "oak" in d.get("trees", []))
    p.skills["woodcutting"] = 0
    out = output(cmd_chop, p, "oak")
    assert "you can chop" in out.lower() or "need woodcutting" in out, (
        f"chop refusal lists usable trees: {out}"
    )


@pytest.mark.parametrize(
    ("command", "place", "label"),
    [
        ("bank", "bank", "bank refusal"),
        ("smith dagger", "anvil", "anvil refusal"),
        ("smelt bronze bar", "furnace", "furnace refusal"),
        ("ge buy swordfish", "ge", "GE refusal"),
        ("shop", "shop", "shop refusal"),
    ],
)
def test_the_wrong_place_names_the_right_one(command, place, label):
    p = Player("Lost")
    p.location = "cow_field"
    out = do(p, command)
    assert f"goto {place}" in out, f"{label} teaches goto: {out}"

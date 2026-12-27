"""The inventory list: its worth, and only what you ask for."""

from __future__ import annotations

import pytest
from helpers import do, output, player

from onlyrunes.core.player import Player
from onlyrunes.systems.character.sheets import cmd_inventory


def test_it_shows_what_things_are_worth():
    v = Player("Rich")
    v.add("rune platebody")
    out = output(cmd_inventory, v, "")
    assert "gp)" in out, f"inventory shows worth: {out}"


@pytest.mark.parametrize(
    ("cmd", "yes", "no"),
    [
        ("inventory bar", ["bronze bar", "iron bar"], ["dagger", "hammer"]),
        ("inv bronze bar", ["bronze bar"], ["iron bar", "dagger"]),
        ("i BRONZE", ["bronze bar", "bronze dagger"], ["iron bar"]),
        ("inventory", ["bronze bar", "iron bar", "hammer"], []),
        ("inventory rune", ["Nothing you carry"], []),
    ],
)
def test_a_word_after_it_filters(cmd, yes, no):
    p = player(bronze_bar=50, iron_bar=7, bronze_dagger=2, hammer=1)
    out = do(p, cmd)
    assert all(x in out for x in yes) and not any(x in out for x in no), f"{cmd}: {out}"

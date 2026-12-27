"""Smithing runite, the hardest metal."""

from __future__ import annotations

import pytest
from helpers import play_out, player, send

from onlyrunes.core.tables import ROOMS

pytestmark = pytest.mark.usefixtures("in_browser")


def test_a_rune_bar():
    p = player("al_kharid_square", 85, runite_ore=1, coal=8)
    send(p, "smelt rune bar")
    assert p.inventory == {"rune bar": 1}, f"rune bar: {p.inventory}"


def test_a_rune_platebody():
    anvil = next(r for r in ROOMS if ROOMS[r].get("anvil"))
    assert send(player(anvil, 98, rune_bar=5, hammer=1), "smith rune platebody")[1]["failed"], (
        "platebody needs 99"
    )
    p = player(anvil, 99, rune_bar=5, hammer=1)
    send(p, "smith rune platebody")
    assert p.has("rune platebody") and not p.has("rune bar"), "rune platebody"


def _room(key, without):
    return next(k for k, r in ROOMS.items() if r.get(key) and not r.get(without))


@pytest.mark.parametrize("cmd", ["smith bronze dagger all", "smith all bronze dagger"])
def test_smithing_all(cmd):
    p = player(_room("anvil", "furnace"), hammer=1, bronze_bar=6)
    play_out(p, cmd)
    assert p.count("bronze dagger") == 6 and p.count("bronze bar") == 0, f"{cmd}: {p.inventory}"


def test_smithing_a_number():
    p = player(_room("anvil", "furnace"), hammer=1, bronze_bar=6)
    play_out(p, "smith bronze scimitar 2")
    assert p.count("bronze scimitar") == 2 and p.count("bronze bar") == 2, "count"
    play_out(p, "smith bronze dagger")
    assert p.count("bronze dagger") == 1, "single"


def test_smithing_needs_the_level():
    p = player(_room("anvil", "furnace"), 1, hammer=1, iron_bar=6)
    play_out(p, "smith iron dagger all")
    assert p.count("iron dagger") == 0 and p.count("iron bar") == 6, "level still required"


@pytest.mark.parametrize("cmd", ["smelt all bronze bar", "smelt bronze all"])
def test_smelting_all(cmd):
    p = player(_room("furnace", "members"), copper_ore=5, tin_ore=4)
    play_out(p, cmd)
    assert p.count("bronze bar") == 4, f"{cmd}: {p.inventory}"

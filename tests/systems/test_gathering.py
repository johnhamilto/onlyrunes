"""Chopping and mining: without a name, the best you can do here."""

from __future__ import annotations

import random

import pytest
from helpers import do, kitted, output, player, quietly, rolls, send

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROCKS, ROOMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.skills.gathering import cmd_chop, cmd_mine
from onlyrunes.systems.skills.jewellery import GEM_CUT


def _room_with(kind, *names):
    return next(r for r, d in ROOMS.items() if all(n in d.get(kind, []) for n in names))


def test_bare_chop_takes_the_best_tree():
    p6 = Player("Lumber")
    p6.skills["woodcutting"] = XP_TABLE[30]
    p6.location = _room_with("trees", "oak", "tree")
    out = do(p6, "chop")
    assert "oak" in out, f"bare 'chop' picks the best tree (oak): {out[:250]}"


def test_bare_mine_takes_the_best_rock():
    p7 = Player("Digger")
    p7.skills["mining"] = XP_TABLE[30]
    p7.location = iron_room = _room_with("rocks", "iron", "copper")
    rocks_here = ROOMS[iron_room]["rocks"]
    expect = max((x for x in rocks_here if ROCKS[x][1] <= 30), key=lambda x: ROCKS[x][1])
    out = do(p7, "mine")
    assert expect in out, f"bare 'mine' picks the best rock ({expect}): {out[:250]}"


def test_runite_follows_the_same_odds_as_other_rocks(in_browser):
    assert send(player("mining_guild", 84, rune_pickaxe=1), "mine runite")[1]["failed"], (
        "mining level"
    )
    random.seed(2)
    p = player("mining_guild", 99, rune_pickaxe=1)
    for _ in range(400):
        quietly(cmd_mine, p, "runite")
    # 45% and 3 more for each of the 14 levels above 85
    assert 320 < p.count("runite ore") < 375, f"usual odds: {p.count('runite ore')} of 400"


def test_essence_grows_with_your_level_but_its_xp_does_not(in_browser):
    with rolls(0.0):
        for lvl, want in ((9, 1), (10, 2), (99, 10)):
            p = player("essence_mine", lvl)
            xp = p.skills["mining"]
            send(p, "mine")
            assert p.count("rune essence") == want and p.skills["mining"] - xp == 25, (
                f"essence at {lvl}: {p.inventory}"
            )
        p = player("mining_guild", 99, rune_pickaxe=1)
        send(p, "mine coal")
        assert p.count("coal") == 1, f"ore stays at one: {p.inventory}"


def test_mining_finds_gems():
    p = kitted("al_kharid_mine", 80)
    random.seed(1)
    found = False
    for _ in range(300):
        output(cmd_mine, p, "iron")
        if any(p.has(g) for g in GEM_CUT):
            found = True
            break
    assert found, "mining strikes gems"


@pytest.mark.parametrize(
    ("place", "tree", "label"),
    [
        ("lumbridge_church", "yew", "yew chopped at the church"),
        ("catherby", "magic", "magic tree chopped at catherby"),
        ("edgeville", "yew", "edgeville yews"),
    ],
)
def test_the_best_trees(place, tree, label):
    p = kitted(place, 80, bronze_axe=1)
    for _ in range(60):
        output(cmd_chop, p, tree)
    assert p.has(f"{tree} logs"), label

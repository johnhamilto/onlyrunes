"""Hostile places attack the weak on arrival; and each region has its own mood."""

from __future__ import annotations

import random

from helpers import kitted, output

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.systems.world.happenings import REGION_AMBIENT
from onlyrunes.systems.world.walking import cmd_go


def _attackers(p, start, way, tries=40):
    """Who attacks when this player walks that way, many times."""
    found = []
    for _ in range(tries):
        p.location, p.combat = start, None
        output(cmd_go, p, way)
        if p.combat is not None:
            found.append(p.combat["name"])
    return found


def test_the_weak_are_ambushed_in_dungeons():
    names = _attackers(Player("Prey"), "edgeville", "down")
    assert names, "low levels get ambushed in dungeons"
    assert set(names) <= set(ROOMS["edgeville_dungeon"]["monsters"]), "ambush is a real fight"


def test_the_strong_are_left_alone():
    assert not _attackers(kitted(), "edgeville", "down"), "maxed players are beneath notice"


def test_fields_are_safe():
    assert not _attackers(Player("Towny"), "lumbridge_castle", "west"), "towns and fields stay safe"
    boss_row = [m for m in ROOMS["gwd_entrance"].get("monsters", [])]
    assert boss_row == [], "gwd entrance hostile but empty of lurkers"


def test_the_wilderness_has_its_own_lines():
    amb = kitted()
    random.seed(9)
    seen = False
    for _ in range(60):
        amb.location = "wilderness_edge"
        out = output(cmd_go, amb, "north")  # deep wilderness (Wilderness region)
        if any(line in out for line in REGION_AMBIENT["Wilderness"]):
            seen = True
            break
    assert seen, "ambient lines appear in the wastes"

"""Animal Magnetism, and Ava's devices that save ammunition."""

from __future__ import annotations

import itertools

import pytest
from helpers import attempt, kitted, quietly, set_levels

from onlyrunes.content.quests.animal_magnetism import _AM_ANSWER, _AM_QUESTS, _am_stage
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.character.outfits import _gear_score
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")


def test_the_quest():
    p = Player("Tester")
    p.members, p.location = True, "draynor_manor"
    assert "Come back with" in attempt(p, "talk ava")[0] and _am_stage(p) == "not_started", (
        "refuses a beginner"
    )
    set_levels(p, 49)
    p.quests.update({q: "complete" for q in _AM_QUESTS})
    attempt(p, "talk ava")
    assert _am_stage(p) == "chickens", "starts"
    assert attempt(p, "chop undead tree")[1] and attempt(p, "translate BFG")[1], "no skipping ahead"
    p.location = "port_phasmatys"
    p.inventory.update({"bones": 8, "iron bar": 5, "hammer": 1, "mithril axe": 1, "leather": 1})
    attempt(p, "talk malcolm")
    attempt(p, "talk malcolm")
    assert p.count("undead chicken") == 2 and p.count("bones") == 4, "Malcolm charges once"
    p.location = "draynor_manor"
    attempt(p, "talk ava")
    attempt(p, "talk witch")
    attempt(p, "talk ava")
    assert _am_stage(p) == "axe" and p.count("iron bar") == 0, "magnet handed over"
    p.location = "taverley"
    attempt(p, "talk")
    assert p.has("mithril axe") and p.slayer_task, (
        "no holy symbol: axe kept, and Turael still gives tasks"
    )
    p.equipment["amulet"] = "holy symbol"
    attempt(p, "talk")
    assert p.has("blessed axe") and p.equipment["amulet"] == "holy symbol", (
        "a worn holy symbol works"
    )
    p.location = "draynor_manor"
    p = player_from_json(player_to_json(p))
    attempt(p, "chop undead tree")
    attempt(p, "chop undead tree")
    assert p.count("undead twigs") == 1, "one set of twigs"
    attempt(p, "talk ava")
    assert attempt(p, "translate AEI")[1] and p.has("research notes"), "wrong answers cost nothing"
    row = dict(zip("ABCDEFGHI", "111222333", strict=True))
    col = dict(zip("ABCDEFGHI", "123" * 3, strict=True))
    fit = [
        g
        for g in itertools.combinations("ABCDEFGHI", 3)
        if len({row[c] for c in g}) == len({col[c] for c in g}) == 3
        and [c for c in g if c in "ACGI"] in (["G"], ["I"])
        and "D" not in g
    ]
    assert fit == [tuple(sorted(_AM_ANSWER))], f"the clues allow exactly one answer: {fit}"
    attempt(p, "translate " + "".join(_AM_ANSWER))
    attempt(p, "talk ava")
    assert (
        _am_stage(p) == "complete" and p.has("ava's attractor") and not p.has("ava's accumulator")
    ), "done, with the level 30 device below ranged 50"


def test_better_devices():
    p = kitted("draynor_manor", 49)
    p.equipment["cape"], p.bank = None, {}
    p.add("ava's attractor")
    p.quests.update(dict.fromkeys([*_AM_QUESTS, "animal_magnetism"], "complete"))
    p.inventory.update({"steel arrow": 75, "mithril arrow": 75, "coins": 0, "vorkath's head": 1})
    assert attempt(p, "ava accumulator")[1] and p.has("steel arrow", 75), (
        "accumulator needs ranged 50"
    )
    p.skills["ranged"] = XP_TABLE[70]
    attempt(p, "equip ava's attractor")
    attempt(p, "ava accumulator")
    assert (
        p.equipment["cape"] == "ava's accumulator"
        and not p.has("ava's attractor")
        and p.count("steel arrow") == 0
    ), "a worn device is upgraded in place"
    assert attempt(p, "ava assembler")[1] and p.has("vorkath's head"), (
        "assembler needs Dragon Slayer II"
    )
    p.quests["dragon_slayer_2"] = "complete"
    attempt(p, "ava assembler")
    assert p.equipment["cape"] == "ava's assembler" and not p.has("vorkath's head"), (
        "assembler uses the head"
    )
    p.location = "grand_exchange"
    p.inventory["coins"] = 10**8
    assert all(attempt(p, f"ge buy {i}")[1] for i in ("ava's assembler", "vorkath's head")), (
        "neither the devices nor the head can be bought"
    )


def _shots_kept(cape, shots=4000):
    p = Player("T")
    p.style = "ranged"
    p.skills["ranged"] = XP_TABLE[80]
    p.equipment.update({"weapon": "magic shortbow", "ammo": "rune arrow", "cape": cape})
    p.inventory["rune arrow"] = shots
    m = new_monster(Player(), "cow")
    for _ in range(shots):
        quietly(player_attack, p, m)
    return p.count("rune arrow") / shots


@pytest.mark.parametrize(
    ("cape", "save"), [("fire cape", 0), ("ava's attractor", 0.6), ("ava's assembler", 0.8)]
)
def test_how_much_ammunition_a_cape_saves(cape, save):
    kept = _shots_kept(cape)
    assert abs(kept - save) < 0.03, f"{cape} saves {save:.0%}: {kept}"


def test_the_assembler_is_the_best_ranged_cape():
    best = max(
        (i for i in ITEMS if (ITEMS[i].get("equip") or {}).get("slot") == "cape"),
        key=lambda i: _gear_score(ITEMS[i]["equip"], "ranged"),
    )
    assert best == "ava's assembler", f"the assembler is the best ranged cape: {best}"

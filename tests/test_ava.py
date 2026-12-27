"""Tests: Animal Magnetism, and the ammo-saving devices."""

import contextlib
import io
import itertools
import json

import pytest

from onlyrunes.content.quests.animal_magnetism import _AM_ANSWER, _AM_QUESTS, _am_stage
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import _gear_score
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.web.api import player_from_json, player_to_json, web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def cmd(p, line):
    r = json.loads(web_command(p, line))
    p.combat = None
    return " ".join(strip_ansi(r["text"]).split()), r.get("failed")


def used(cape, shots=4000):
    p = Player("T")
    p.style = "ranged"
    p.skills["ranged"] = XP_TABLE[80]
    p.equipment.update({"weapon": "magic shortbow", "ammo": "rune arrow", "cape": cape})
    p.inventory["rune arrow"] = shots
    m = new_monster(Player(), "cow")
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(shots):
            player_attack(p, m)
    return 1 - p.count("rune arrow") / shots


def test_ava():
    p = Player("T")
    p.members, p.location = True, "draynor_manor"
    assert "Come back with" in cmd(p, "talk ava")[0] and _am_stage(p) == "not_started", (
        "refuses a beginner"
    )
    for s in SKILLS:
        p.skills[s] = XP_TABLE[49]
    p.hp = p.max_hp
    p.quests.update({q: "complete" for q in _AM_QUESTS})
    cmd(p, "talk ava")
    assert _am_stage(p) == "chickens", "starts"
    assert cmd(p, "chop undead tree")[1] and cmd(p, "translate BFG")[1], "no skipping ahead"
    p.location = "port_phasmatys"
    p.inventory.update({"bones": 8, "iron bar": 5, "hammer": 1, "mithril axe": 1, "leather": 1})
    cmd(p, "talk malcolm")
    cmd(p, "talk malcolm")
    cmd(p, "talk malcolm")
    cmd(p, "talk malcolm")
    assert p.count("undead chicken") == 2 and p.count("bones") == 4, "Malcolm charges once"
    p.location = "draynor_manor"
    cmd(p, "talk ava")
    cmd(p, "talk witch")
    cmd(p, "talk ava")
    cmd(p, "talk ava")
    cmd(p, "talk witch")
    cmd(p, "talk ava")
    cmd(p, "talk ava")
    cmd(p, "talk witch")
    cmd(p, "talk ava")
    assert _am_stage(p) == "axe" and p.count("iron bar") == 0, "magnet handed over"
    p.location = "taverley"
    cmd(p, "talk")
    assert p.has("mithril axe") and p.slayer_task, (
        "no holy symbol: axe kept, and Turael still gives tasks"
    )
    p.equipment["amulet"] = "holy symbol"
    cmd(p, "talk")
    assert p.has("blessed axe") and p.equipment["amulet"] == "holy symbol", (
        "a worn holy symbol works"
    )
    p.location = "draynor_manor"
    p = player_from_json(player_to_json(p))
    cmd(p, "chop undead tree")
    cmd(p, "chop undead tree")
    cmd(p, "chop undead tree")
    cmd(p, "chop undead tree")
    assert p.count("undead twigs") == 1, "one set of twigs"
    cmd(p, "talk ava")
    assert cmd(p, "translate AEI")[1] and p.has("research notes"), "wrong answers cost nothing"
    row, col = (lambda c: "ABCDEFGHI".index(c) // 3), (lambda c: "ABCDEFGHI".index(c) % 3)
    fit = [
        g
        for g in itertools.combinations("ABCDEFGHI", 3)
        if len({row(c) for c in g}) == len({col(c) for c in g}) == 3
        and [c for c in g if c in "ACGI"] in (["G"], ["I"])
        and "D" not in g
    ]
    assert fit == [tuple(sorted(_AM_ANSWER))], ("the clues allow exactly one answer", str(fit))
    cmd(p, "translate " + "".join(_AM_ANSWER))
    cmd(p, "talk ava")
    assert (
        _am_stage(p) == "complete" and p.has("ava's attractor") and not p.has("ava's accumulator")
    ), "done, with the level 30 device below ranged 50"
    # upgrades
    p.inventory.update({"steel arrow": 75, "mithril arrow": 75, "coins": 0, "vorkath's head": 1})
    assert cmd(p, "ava accumulator")[1] and p.has("steel arrow", 75), "accumulator needs ranged 50"
    p.skills["ranged"] = XP_TABLE[70]
    cmd(p, "equip ava's attractor")
    cmd(p, "ava accumulator")
    assert (
        p.equipment["cape"] == "ava's accumulator"
        and not p.has("ava's attractor")
        and p.count("steel arrow") == 0
    ), "a worn device is upgraded in place"
    assert cmd(p, "ava assembler")[1] and p.has("vorkath's head"), (
        "assembler needs Dragon Slayer II"
    )
    p.quests["dragon_slayer_2"] = "complete"
    cmd(p, "ava assembler")
    assert p.equipment["cape"] == "ava's assembler" and not p.has("vorkath's head"), (
        "assembler uses the head"
    )
    p.location = "grand_exchange"
    p.inventory["coins"] = 10**8
    assert all(cmd(p, f"ge buy {i}")[1] for i in ("ava's assembler", "vorkath's head")), (
        "neither the devices nor the head can be bought"
    )
    for cape, save in (("fire cape", 0), ("ava's attractor", 0.6), ("ava's assembler", 0.8)):
        u = used(cape)
        assert abs(1 - u - save) < 0.03, (f"{cape} saves {save:.0%}", str(u))
    best = max(
        (i for i in ITEMS if (ITEMS[i].get("equip") or {}).get("slot") == "cape"),
        key=lambda i: _gear_score(ITEMS[i]["equip"], "ranged"),
    )
    assert best == "ava's assembler", ("the assembler is the best ranged cape", best)

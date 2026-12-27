"""In the city of the elves: the Gauntlet, Zalcano, and gear sung from crystal."""

from __future__ import annotations

from helpers import damage_dealt, do, kill, swordsman, training_target

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.records.achievements import check_achievements


def _guest():
    p = swordsman()
    p.quests["song_of_the_elves"], p.location = "complete", "prifddinas"
    return p


def test_the_gauntlet():
    p = _guest()
    do(p, "go gauntlet")
    assert p.location == "the_gauntlet", "gauntlet reachable"
    saw_swap, saw_nado = False, False
    do(p, "fight crystalline hunllef")
    n = 0
    while p.combat is not None and n < 500:
        p.hp = p.max_hp
        out = do(p, "attack")
        if "incoming" in out:
            saw_swap = True
        if "tornadoes" in out:
            saw_nado = True
        n += 1
    assert "crystalline hunllef" in p.bosses, "Hunllef slain"
    assert saw_swap, "style-swap mechanic fired"
    assert saw_nado, "tornado mechanic fired"
    check_achievements(p)
    assert "gauntleted" in p.achievements, "Gauntleted achievement"


def test_zalcano_is_mined_not_cut():
    p, bare = _guest(), swordsman()
    do(p, "go mine")
    assert p.location == "zalcano_chamber", "zalcano's mine reachable"
    for it in list(bare.inventory):
        if ITEMS.get(it, {}).get("tool") == "pickaxe":
            bare.take(it, bare.count(it))
    tot_bare = damage_dealt(bare, training_target("zalcano"))
    tot_pick = damage_dealt(p, training_target("zalcano"))
    assert tot_pick > tot_bare * 1.5, (
        f"pickaxe cracks Zalcano harder: pick {tot_pick} vs bare {tot_bare}"
    )

    # the kill pays mining xp
    mx0 = p.skills["mining"]
    won = kill(p, "zalcano")
    assert won and "zalcano" in p.bosses, "Zalcano slain"
    assert p.skills["mining"] - mx0 >= 1500, "kill pays mining xp"
    check_achievements(p)
    assert "stonebreaker" in p.achievements, "Stonebreaker achievement"


def test_singing_crystal_gear():
    c = Player("Singer")
    c.members = True
    c.skills["crafting"] = XP_TABLE[85]
    c.skills["attack"] = XP_TABLE[80]
    c.skills["defence"] = XP_TABLE[75]
    c.add("enhanced crystal weapon seed")
    c.add("crystal armour seed", 2)
    c.add("needle")
    c.add("thread", 3)  # thread is consumed per craft
    out = do(c, "craft blade of saeldor")
    assert c.has("blade of saeldor"), f"blade of saeldor crafted: {out[:150]}"
    do(c, "craft crystal body")
    do(c, "craft crystal legs")
    assert c.has("crystal body") and c.has("crystal legs"), "crystal armour crafted"
    out = do(c, "equip blade of saeldor")
    assert c.equipment.get("weapon") == "blade of saeldor", (
        f"blade equips at 80 attack: {out[:120]}"
    )

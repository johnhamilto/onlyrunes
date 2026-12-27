"""Vorkath and his spawn, the lance that bites dragons, and the dragonfire ward."""

from __future__ import annotations

from helpers import damage_dealt, do, quietly, swordsman, training_target

from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS
from onlyrunes.systems.combat.formulas import dragonfire_adjust
from onlyrunes.systems.records.achievements import check_achievements


def test_the_fight():
    p = swordsman("dragon hunter lance", "stab")
    p.quests["dragon_slayer_2"], p.location = "complete", "vorkath_crater"
    do(p, "fight vorkath")
    assert p.combat is not None and MONSTERS["vorkath"].get("boss"), "Vorkath is a boss fight"
    saw_spawn = False
    n = 0
    while p.combat is not None and n < 400:
        p.hp = p.max_hp
        out = do(p, "attack")
        if "ZOMBIFIED SPAWN" in out:
            saw_spawn = True
        n += 1
    assert "vorkath" in p.bosses, "Vorkath slain"
    assert saw_spawn, "the zombified spawn mechanic fired"
    check_achievements(p)
    assert "vorkath" in p.achievements, "Vorkath achievement"


def test_the_lance_hits_dragons_harder():
    db = swordsman("dragon hunter lance", "stab")
    dragon = training_target("rune dragon")
    with_bane = damage_dealt(db, dragon, 400)
    without = damage_dealt(db, dragon | {"dragon": False}, 400)
    assert with_bane > without, f"dragon-bane boosts damage vs dragons: {with_bane} vs {without}"


def test_the_ward_soaks_flames():
    w = Player("Warded")
    w.equipment["shield"] = "dragonfire ward"
    soaked = quietly(dragonfire_adjust, w, 30)
    w.equipment["shield"] = None
    raw = quietly(dragonfire_adjust, w, 30)
    assert soaked == 10 and raw == 45, (
        f"dragonfire ward soaks flames like the anti-dragon shield: soaked {soaked}, raw {raw}"
    )


def test_the_lance_needs_the_level():
    low = Player("Weak")
    low.members = True
    low.add("dragon hunter lance")
    out = do(low, "equip dragon hunter lance")
    assert low.equipment.get("weapon") != "dragon hunter lance" and "attack level 78" in out, (
        f"lance needs attack 78: {out[:120]}"
    )

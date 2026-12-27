"""The Nightmare: sleepwalkers feed her, spores send you to sleep; and her staff."""

from __future__ import annotations

from helpers import champion, do, fight, output, rolls

from onlyrunes.content.morytania.nightmare import _nightmare_spores
from onlyrunes.core.tables import MONSTERS
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.turns import monster_turn
from onlyrunes.systems.records.achievements import earned_achievements


def _nightmare(hitpoints):
    return MONSTERS["the nightmare"] | {"name": "the nightmare", "cur": hitpoints}


def test_the_staff_raises_spell_damage():
    ps = champion("magic")
    ps.add("blood rune", 500)
    ps.add("air rune", 500)
    ps.add("fire rune", 500)
    dummy = dict(MONSTERS["goblin"])
    dummy["name"] = "goblin"
    base = player_attack(ps, dummy)
    ps.add("nightmare staff")
    output(ps.equip_item, "nightmare staff", True)
    boosted = player_attack(ps, dummy)
    assert base[3] >= 21 and boosted[3] == base[3] + 2, (
        f"mdmg raises the spell cap (+2 from the nightmare staff): base={base[3]} staff={boosted[3]}"
    )


def test_she_feeds_twice():
    mon, pn = _nightmare(190), champion()
    out = output(monster_turn, pn, mon)
    assert mon["cur"] == 230 and mon.get("night_p2") and "drinks" in out.lower(), (
        f"sleepwalkers feed her at 200: {out}"
    )
    mon["cur"] = 90
    out = output(monster_turn, pn, mon)
    assert mon["cur"] == 130 and mon.get("night_p3"), "and again at 100"
    mon["cur"] = 80
    out = output(monster_turn, pn, mon)
    assert mon["cur"] <= 80 or "drinks" not in out.lower(), "no third feast"


def test_spores_bring_sleep():
    mon, pn = _nightmare(90), champion()
    with rolls(0.1):
        pn.frozen = False
        output(_nightmare_spores, pn, mon, 5)

    assert pn.frozen is True, "spores bring sleep"


def test_she_falls_to_crushing_weapons():
    pk = champion()
    do(pk, "style crush")
    pk.quests["fenkenstrain"] = "complete"
    pk.location = "nightmare_arena"
    won, turns = fight(pk, "nightmare", pray="magic")
    assert won, f"the nightmare falls to crush: turns={turns}"
    assert "the nightmare" in pk.bosses and "dreamless" in earned_achievements(pk), (
        "boss logged + achievement"
    )

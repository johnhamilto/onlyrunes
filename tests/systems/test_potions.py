"""Potions: brews, restores, antifire, overloads, and what auto-fights drink."""

from __future__ import annotations

import pytest
from helpers import captured, player, quietly, send

from onlyrunes.core.player import Player
from onlyrunes.systems.character.consumables import (
    POTION_KILLS,
    foods_carried,
    potion_on,
    potions_wear_off,
)
from onlyrunes.systems.combat.auto_care import auto_boost, auto_sip
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import dragonfire_adjust
from onlyrunes.systems.combat.status import tick_poison
from onlyrunes.systems.house.comforts import meals_ready
from onlyrunes.systems.records.guide import _item_guide
from onlyrunes.systems.skills.potions import HIGH_POTIONS, brew_needs
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")


def test_brews_heal_beyond_the_maximum():
    p = player(saradomin_brew=9)
    p.hp = 20
    send(p, "eat")
    assert 52 <= p.hp <= 53 and p.count("saradomin brew") == 8, f"a brew heals 32 as food: {p.hp}"
    send(p, "drink saradomin brew")
    send(p, "drink saradomin brew")
    assert p.hp == 99 + 16, f"over the maximum, then stops: {p.hp}"
    n = p.count("saradomin brew")
    assert (
        send(p, "drink saradomin brew")[1]["failed"]
        and send(p, "eat")[1]["failed"]
        and p.count("saradomin brew") == n
    ), "full: kept"
    assert p.lvl("defence") == 99 + 21 and all(
        p.lvl(s) == 99 for s in ("attack", "strength", "ranged", "magic")
    ), "defence up, nothing down"
    assert foods_carried(player(shark=1, saradomin_brew=1))[0] == "saradomin brew", "best food"
    p = player(saradomin_brew=1)
    assert not meals_ready(p), "a feast is not made of brews"


def test_restores():
    p = player(restore_potion=2, super_restore=3, prayer_potion=1)
    assert send(p, "drink restore")[1]["failed"] and p.count("restore potion") == 2, (
        "nothing drained: kept"
    )
    p.stat_drain = {"attack": 60, "magic": 5}
    send(p, "drink restore")
    assert p.stat_drain == {"attack": 60 - 39}, f"restore is partial: {p.stat_drain}"
    p.prayer_points = 0
    send(p, "drink super restore")
    sup = p.prayer_points
    assert p.stat_drain == {} and sup == 49 + 10, f"super restore clears all: {sup}"
    p.prayer_points = 0
    send(p, "drink prayer")
    assert sup > p.prayer_points * 1.5, f"and beats a prayer potion: {p.prayer_points}"


def test_antifire_and_antipoison():
    p = player(antifire=1, super_antifire=1, superantipoison=1)

    def fire():
        return quietly(dragonfire_adjust, p, 30)

    assert fire() == 45, "bare"
    send(p, "drink antifire")
    assert fire() == 10, "antifire"
    p.equipment["shield"] = "anti-dragon shield"
    assert fire() == 0, "with a shield"
    p.equipment["shield"] = None
    send(p, "drink super antifire")
    assert fire() == 0, "super alone"
    p.poison = 6
    send(p, "drink superantipoison")
    p.poison = 6
    captured(tick_poison, p)
    assert p.poison == 0 and p.hp == p.max_hp, "poison kept off"
    q = player_from_json(player_to_json(p))
    assert q.potion_kills == p.potion_kills and len(q.potion_kills) == 3, "saved"
    for _ in range(POTION_KILLS):
        assert potion_on(p, "superfire"), "lasts"
        potions_wear_off(p)
    assert fire() == 45 and not p.potion_kills, "wears off"


def test_an_overload_is_three_potions_in_one():
    p = player(torstol=1, super_combat=1, ranging_potion=1, magic_potion=1)
    send(p, "brew overload")
    assert p.inventory == {"overload": 4}, f"one torstol, four overloads: {p.inventory}"
    send(p, "drink overload")
    one = player(super_combat=1, ranging_potion=1, magic_potion=1)
    for i in list(one.inventory):
        send(one, "drink " + i)
    assert p.stat_boost == one.stat_boost and len(p.stat_boost) == 5, (
        f"same as the three it is made of: {(p.stat_boost, one.stat_boost)}"
    )
    assert send(
        player(level=95, torstol=1, super_combat=1, ranging_potion=1, magic_potion=1),
        "brew overload",
    )[1]["failed"], "95 is not enough"


def test_no_potion_is_for_sale():
    assert not [
        i
        for i in [*HIGH_POTIONS, *(m for n in HIGH_POTIONS for m in brew_needs(n))]
        if not [
            g for g in _item_guide(i)["get"] + _item_guide(i)["make"] if not g.startswith("Grand")
        ]
    ], "no potion or ingredient is for sale"


def test_a_refused_drink_costs_no_turn():
    p = player(room="cow_field", restore_potion=1)
    send(p, "fight cow")
    hp, cur = p.hp, p.combat["cur"]
    send(p, "drink restore")
    assert p.hp == hp and p.combat["cur"] == cur, "no turn lost"


def test_what_auto_fights_drink():
    p = player(overload=5, super_combat=5, antifire=5, super_restore=5)
    p.unlocks = ["auto potions"]
    kbd = new_monster(Player(), "king black dragon")
    captured(auto_boost, p, kbd)
    assert (p.count("overload"), p.count("super combat"), p.count("antifire")) == (4, 5, 4), (
        f"auto: overload and antifire once: {p.inventory}"
    )
    captured(auto_boost, p, kbd)
    assert p.count("overload") == 4 and p.count("antifire") == 4, "auto: not twice"
    p.stat_drain = {"attack": 9}
    assert not captured(auto_sip, p, kbd)[0], "auto: small drains wait"
    p.stat_drain = {"attack": 10}
    assert captured(auto_sip, p, kbd)[0] and p.stat_drain == {}, "auto: restores"
    p.style = "ranged"
    p.stat_boost = {}
    p.inventory = {"super combat": 2, "ranging potion": 2}
    captured(auto_boost, p, kbd)
    assert p.inventory == {"super combat": 2, "ranging potion": 1}, (
        f"auto: fits the style: {p.inventory}"
    )

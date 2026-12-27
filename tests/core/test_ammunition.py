"""Which ammunition fits which bow or crossbow."""

from __future__ import annotations

import pytest
from helpers import captured, play_out, player

from onlyrunes.core.gear import AMMO, ammo_fits, launcher
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack

pytestmark = pytest.mark.usefixtures("in_browser")


def _strength(ammo):
    return ITEMS[ammo]["equip"]["rstr"]


def test_what_fits():
    assert ammo_fits("shortbow", "bronze arrow") and not ammo_fits("rune crossbow", "rune arrow"), (
        "arrows in bows only"
    )
    assert ammo_fits("rune crossbow", "runite bolts") and not ammo_fits(
        "magic shortbow", "runite bolts"
    ), "bolts in crossbows only"
    assert not ammo_fits("rune crossbow", "dragon bolts") and ammo_fits(
        "zaryte crossbow", "dragon bolts"
    ), "dragon bolts need a better crossbow"
    assert not ammo_fits("shortbow", "rune arrow") and ammo_fits("yew shortbow", "rune arrow"), (
        "weak bows take weak arrows"
    )


def test_better_bolts_hit_harder():
    assert _strength("dragon bolts") > _strength("runite bolts") > _strength("adamant bolts"), (
        "dragon beats runite beats adamant"
    )


def test_every_launcher_has_ammunition():
    bows = [w for w in ITEMS if launcher(w)]
    assert all(launcher(w) == "self" or any(ammo_fits(w, x) for x in AMMO) for w in bows), (
        "every launcher has ammo"
    )


def _shoot(weapon, ammo, **items):
    p = player("cow_field", 99, **items)
    p.style = "ranged"
    p.equipment["weapon"], p.equipment["ammo"] = weapon, ammo
    result, text = captured(player_attack, p, new_monster(Player(), "cow"))
    return p, result, text


def test_a_bow_loads_what_it_can_fire():
    p, r, t = _shoot("magic shortbow", "runite bolts")
    assert r is None and "nothing your magic shortbow can fire" in t, f"a bow refuses bolts: {t}"
    p, r, t = _shoot("magic shortbow", "runite bolts", steel_arrow=5, rune_arrow=9)
    assert r and p.equipment["ammo"] == "rune arrow" and p.count("runite bolts") == 1, (
        f"and loads the best arrows instead: {t}"
    )


def test_the_zaryte_crossbow():
    p, r, t = _shoot("zaryte crossbow", "dragon bolts", dragon_bolts=3)
    assert r and p.count("dragon bolts") == 2, "the zaryte crossbow uses bolts"
    assert p.equip_bonus("rstr") == 122, "strength counts only when it fits"
    p.equipment["weapon"] = "toxic blowpipe"
    assert p.equip_bonus("rstr") == 40, "bolts give the blowpipe nothing"


def test_the_last_arrow():
    p, r, t = _shoot("shortbow", "bronze arrow")
    assert r and p.equipment["ammo"] is None, "the last arrow is fired"


def test_gear_picks_a_matching_pair():
    p = player(
        "cow_field",
        99,
        zaryte_crossbow=1,
        dragon_bolts=50,
        runite_bolts=50,
        magic_shortbow=1,
        rune_arrow=50,
    )
    play_out(p, "gear ranged")
    assert (p.equipment["weapon"], p.equipment["ammo"]) == ("zaryte crossbow", "dragon bolts"), (
        "gear picks a matching pair"
    )
    p = player("cow_field", 99, zaryte_crossbow=1, magic_shortbow=1, rune_arrow=50)
    play_out(p, "gear ranged")
    assert (p.equipment["weapon"], p.equipment["ammo"]) == ("magic shortbow", "rune arrow"), (
        "no bolts: the bow wins"
    )

"""Redwood, amethyst, the strongest arrows, and dark beasts with their bow."""

from __future__ import annotations

import random

import pytest
from helpers import attempt, kitted, player, quietly, rolls, send, training_target, wear

from onlyrunes.core.gear import ammo_fits, ranged_value
from onlyrunes.core.player import best_ammo
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.specials import do_special

pytestmark = pytest.mark.usefixtures("in_browser")


def test_redwood_from_tree_to_fire():
    p = player("mushroom_forest", 90, rune_axe=1, tinderbox=1)
    with rolls(0):
        send(p, "chop redwood")
    p.inventory["redwood logs"] = 6
    assert not attempt(p, "light redwood logs")[1]
    send(p, "bonfire redwood logs")
    assert p.bonfire["left"] == 75 and not p.has("redwood logs")
    assert attempt(player("mushroom_forest", 89, rune_axe=1), "chop redwood")[1]


def test_amethyst_to_arrows():
    p = player("mining_guild", 92, rune_pickaxe=1)
    with rolls(0):
        send(p, "mine amethyst")
    assert p.has("amethyst")
    p = player("your_house", 99, amethyst=1, dragon_arrowtips=15, feather=30, logs=2)
    p.house = ["workbench"]
    p.house.append("fletching bench")
    send(p, "fletch amethyst arrow")
    send(p, "fletch dragon arrow")
    assert p.inventory == {"amethyst arrow": 15, "dragon arrow": 15}, p.inventory


def test_which_bows_take_them():
    assert ammo_fits("magic shortbow", "amethyst arrow")
    assert not ammo_fits("magic shortbow", "dragon arrow") and ammo_fits("dark bow", "dragon arrow")
    p = player(level=99, rune_arrow=5, dragon_arrow=5)
    assert best_ammo(p, "dark bow") == "dragon arrow"
    assert (
        ranged_value("magic shortbow", "amethyst arrow")
        < ranged_value("dark bow", "dragon arrow")
        < ranged_value("rune crossbow", "runite bolts") * 1.05
    )


def test_the_dark_bow_shoots_twice_for_its_special():
    random.seed(1)
    p = kitted()
    wear(p, "dark bow")
    p.style = "ranged"
    p.add("dragon arrow", 50)
    foe = training_target("cow")
    quietly(resolve_player_hit, p, foe)
    before, p.spec_energy = p.count("dragon arrow"), 100
    quietly(do_special, p, foe)
    assert before - p.count("dragon arrow") == 2 and p.spec_energy == 45


def test_dark_beasts_are_for_slayers():
    p = kitted("mourner_tunnels", 89)
    assert attempt(p, "fight dark beast")[1] and not p.combat
    p = kitted("mourner_tunnels", 90)
    send(p, "fight dark beast")
    assert p.combat

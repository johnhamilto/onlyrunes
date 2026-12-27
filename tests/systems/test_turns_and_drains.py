"""What every monster's turn costs you: prayer points each turn, and stats down to 1."""

from __future__ import annotations

import random

import pytest
from helpers import champion, do, output, player

from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, ROOMS
from onlyrunes.core.term import an, bar_meter, strip_ansi
from onlyrunes.systems.combat.fight import new_monster
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.skills.farming import SEEDS


@pytest.mark.parametrize("name", MONSTERS)
def test_prayers_cost_points_on_every_turn(name):
    random.seed(1)
    p, m = champion(), new_monster(Player(), name)
    for turn in range(60):
        m["cur"] = max(1, m["hp"] * (4 - turn % 4) // 4)
        p.active_prayers, p.prayer_points, p.hp = ["protect from melee"], 90, p.max_hp
        text = output(resolve_monster_hit, p, m)
        assert p.prayer_points < 90, f"free prayer: {text}"


def test_a_dazed_monster_still_costs_a_turn_of_prayer():
    p, m = champion(), new_monster(Player(), "cow")
    p.active_prayers, p.prayer_points, m["stunned"] = ["protect from melee"], 90, True
    assert "misses its turn" in output(resolve_monster_hit, p, m)
    assert p.prayer_points < 90


def test_drained_stats_stop_at_level_1():
    p = champion()
    for _ in range(200):
        p.drain_stats(2, "attack")
    assert p.lvl("attack") == 1 and p.stat_drain["attack"] == p.base_lvl("attack") - 1
    p.stat_boost["attack"] = 5
    assert p.lvl("attack") == 6, "a potion still helps"


def test_the_health_bar_stops_at_its_end():
    full = strip_ansi(bar_meter(99, 99, 20))
    assert len(strip_ansi(bar_meter(120, 99, 20)).split()[0]) == len(full.split()[0]) == 20


def test_a_or_an():
    names = {"ruby": "a ruby", "iron dagger": "an iron dagger", "unicorn horn": "a unicorn horn"}
    assert {name: an(name) for name in names} == names


@pytest.mark.parametrize(
    ("named", "seed"),
    [("acorn", "acorn"), ("ranarr", "ranarr seed"), ("ranarr seed", "ranarr seed")],
)
def test_plant_takes_the_crop_or_the_seed(named, seed):
    room = next(r for r, d in ROOMS.items() if SEEDS[seed][0] in d.get("patches", []))
    p = player(room)
    p.add(seed, 2)
    text = do(p, f"plant {named}")
    assert [crop["seed"] for crop in p.farm.values()] == [seed], text

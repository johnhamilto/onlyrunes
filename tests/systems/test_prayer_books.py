"""High prayers, their rivals, and the ancient curses."""

from __future__ import annotations

import random

import pytest
from helpers import attempt, captured, player

from onlyrunes.core.player import Player
from onlyrunes.systems.combat.auto_care import auto_pray
from onlyrunes.systems.combat.curses import _foe_cut
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.player_turn import resolve_player_hit

pytestmark = pytest.mark.usefixtures("in_browser")


def test_boosts_do_not_add_up_and_rivals_switch_off():
    p = player("lumbridge_castle")
    for n in ("steel skin", "ultimate strength", "protect from magic"):
        attempt(p, "pray " + n)
    assert len(p.active_prayers) == 3, "different boosts run together"
    t, _f = attempt(p, "pray piety")
    assert sorted(p.active_prayers) == ["piety", "protect from magic"] and "steel skin" in t, (
        f"piety replaces both: {p.active_prayers}"
    )
    attempt(p, "pray protect from melee")
    assert p.active_prayers == ["piety", "protect from melee"], "one protection at a time"
    p.active_prayers = ["burst of strength", "ultimate strength"]  # from an old save
    assert abs(p.prayer_mult("strength") - 1.15) < 1e-9, "an old stack counts once"
    low = player(level=69)
    assert attempt(low, "pray piety")[1] and not low.active_prayers, "level 69 has no piety"


def test_rigour():
    p = player()
    p.style, p.equipment["weapon"], p.equipment["ammo"] = "ranged", "magic shortbow", "rune arrow"
    p.inventory["rune arrow"] = 99
    p.active_prayers = []
    m = new_monster(Player(), "cow")
    base = player_attack(p, m)
    p.active_prayers = ["rigour"]
    boost = player_attack(p, m)
    assert 1.15 < boost[2] / base[2] < 1.2 and boost[3] > base[3], (
        f"rigour: accuracy and damage: {(base, boost)}"
    )


def test_curses_stay_shut_until_the_quest():
    p = player("senntisten")
    assert (
        attempt(p, "pray curses")[1] and attempt(p, "pray turmoil")[1] and not p.active_prayers
    ), "no curses yet"
    assert "turmoil" not in attempt(p, "pray")[0], "the list shows one book"


def _curser(*active):
    p = player()
    p.quests["temple_senntisten"], p.prayer_book = "complete", "curses"
    p.active_prayers = list(active)
    return p


def _cow(**stats):
    return new_monster(Player(), "cow") | {"hp": 10**6, "cur": 10**6} | stats


def test_which_curses_go_together():
    p = _curser()
    for n in ("leech attack", "leech strength", "deflect magic", "soul split"):
        attempt(p, "pray " + n)
    assert p.active_prayers == ["leech attack", "leech strength", "soul split"], (
        f"leeches together, soul split over deflect: {p.active_prayers}"
    )
    attempt(p, "pray turmoil")
    assert p.active_prayers == ["soul split", "turmoil"], (
        f"turmoil ends the leeches: {p.active_prayers}"
    )


def test_soul_split_heals():
    p, m = _curser("soul split", "turmoil"), _cow(defence=100)
    p.attack_type = "slash"
    p.equipment["weapon"] = "abyssal whip"
    p.hp = 20
    random.seed(1)
    for _ in range(40):
        captured(resolve_player_hit, p, m)
    assert p.hp > 40 and p.hp <= p.max_hp, f"soul split heals: {p.hp}"
    assert m["defence"] == 100 and _foe_cut(p, m, "defence") == 0.10, (
        "defence is taken in the fight only"
    )


def test_a_leech_grows():
    p = _curser("leech strength")
    p.leeched = 0.05
    assert abs(p.prayer_mult("strength") - 1.10) < 1e-9, "a leech grows to 10%"


def test_deflecting():
    p = _curser("deflect melee")
    m = _cow(attack=10**6, max_hit=60, atktype=["crush"])
    cur = m["cur"]
    lost = 0
    for _ in range(20):
        p.hp = 99
        p.prayer_points = 99
        captured(resolve_monster_hit, p, m)
        lost += 99 - p.hp
    assert 0 < cur - m["cur"] <= lost / 5 and m["attack"] == 10**6, (
        f"deflect halves and returns some: {(cur - m['cur'], lost)}"
    )


def test_curses_without_a_style_do_nothing_to_verac():
    p, m = _curser("turmoil"), _cow(attack=10**6, max_hit=60, cursed=10)
    m["name"] = "verac the defiled"
    for _ in range(20):
        p.hp = p.prayer_points = 99
        captured(resolve_monster_hit, p, m)
    assert m["cur"] == 10**6 and _foe_cut(p, m, None) == 0


def test_auto_prayer_uses_the_deflect_curse():
    m = _cow(atktype=["crush"], attack=10**6, max_hit=60)
    p = _curser()
    p.unlocks, p.active_prayers = ["auto prayer"], ["turmoil"]
    m["boss"] = True
    captured(auto_pray, p, m)
    assert p.active_prayers == ["turmoil", "deflect melee"], (
        f"auto prayer uses the deflect curse: {p.active_prayers}"
    )
    p.active_prayers = ["soul split"]
    captured(auto_pray, p, m)
    assert p.active_prayers == ["soul split"], "and leaves soul split alone"


def test_redemption_fires_once():
    p = player("lumbridge_castle")
    p.active_prayers, p.hp = ["redemption"], 9
    m = new_monster(Player(), "cow")
    m.update(attack=0, max_hit=1)
    captured(resolve_monster_hit, p, m)
    assert p.hp >= 32 and p.prayer_points == 0 and not p.active_prayers, (
        f"redemption fires once: {p.hp}"
    )

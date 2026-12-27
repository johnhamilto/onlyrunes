"""One turn for every enemy: what it costs, what answers a hit, and how actions combine."""

from __future__ import annotations

import ast
import random
from pathlib import Path

import pytest
from helpers import champion, do, output, player

from onlyrunes.content.fremennik.lunar_isle import _vengeance
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTER_TURNS, MONSTERS
from onlyrunes.systems.combat import turns
from onlyrunes.systems.combat.attacks import (
    Attack,
    every,
    hurt,
    in_turn,
    make_attack,
    moveset,
    sometimes,
    strike,
    wound,
)
from onlyrunes.systems.combat.foes import foe_loses, new_monster
from onlyrunes.systems.combat.quickfight import fight_auto
from onlyrunes.systems.combat.turns import monster_turn

PACKAGE = Path(turns.__file__).parents[2]
IN_THE_TOMBS = [name for name in MONSTERS if MONSTERS[name].get("toa")]
ELSEWHERE = [name for name in MONSTERS if name not in IN_THE_TOMBS]


def _foe(name="cow", **changes):
    return new_monster(Player(), name) | changes


def _turns(name, count, before=lambda p, m: None):
    """Play this many of a monster's turns, healed and with full prayer each time."""
    random.seed(2)
    p, m = champion(), _foe(name)
    for _ in range(count):
        p.hp, p.prayer_points, m["cur"] = p.max_hp, 90.0, m["hp"]
        p.active_prayers = ["protect from melee"]
        before(p, m)
        yield p, m, output(monster_turn, p, m)


# --- the rules hold for every enemy ------------------------------------------------
def test_only_the_turn_charges_for_prayer():
    users = [
        path.name
        for path in PACKAGE.rglob("*.py")
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "drain_prayer"
    ]
    assert users == ["turns.py"], f"an enemy that charges for itself: {users}"


@pytest.mark.parametrize("name", ELSEWHERE)
def test_prayer_is_charged_once(name, monkeypatch):
    charged = []
    monkeypatch.setattr(turns, "drain_prayer", charged.append)
    assert len(list(_turns(name, 20))) == len(charged) == 20


def test_zilyana_strikes_twice_for_one_charge():
    for p, _m, text in _turns("commander zilyana", 10):
        assert "second strike" in text
        assert 90 - p.prayer_points == pytest.approx(p.prayer_drain())


@pytest.mark.parametrize("name", ELSEWHERE)
def test_rings_and_vengeance_answer_every_enemy(name):
    if not MONSTERS[name]["max_hit"]:
        pytest.skip("it cannot hurt you")

    def armed(p, m):
        p.venge, p.equipment["ring"] = True, "ring of recoil"
        p.active_prayers, m["attack"] = [], 10**6  # so that even a rat gets through

    text = "".join(text for _p, _m, text in _turns(name, 80, armed))
    assert "bites back" in text and "Taste vengeance" in text


# --- who has won ---------------------------------------------------------------------
def _spiteful(p):
    """The player's next wound rebounds and kills a foe with 1 hitpoint."""
    p.venge, p.hp = True, p.max_hp


def _hits_for_ten(p, m):
    wound(p, m, 10, "It hits you for 10.")


def test_vengeance_wins_a_fight_at_once(monkeypatch, in_browser):
    monkeypatch.setitem(MONSTER_TURNS, "cow", _hits_for_ten)
    p = player("cow_field", 99, shark=1)
    do(p, "fight cow")
    p.combat["cur"], p.combat["hp"] = 1, 10**4
    _spiteful(p)
    p.hp -= 1
    text = do(p, "eat shark")  # no swing of yours could have killed it
    assert "Taste vengeance" in text and p.combat is None and p.hp > 0, text


def test_a_second_form_follows_vengeance():
    p, m = champion(), _foe("kalphite queen", cur=1)
    p.venge = True
    text = output(_vengeance, p, m, 40)
    assert m["cur"] == m["hp"] and m["phase2"], text
    assert text.index("Taste vengeance") < text.index("SPLITS")


def test_dying_comes_before_winning():
    p, m = champion(), _foe(cur=0)
    p.hp = 0
    assert monster_turn(p, m) == "died"


@pytest.mark.parametrize("name", IN_THE_TOMBS)
def test_nothing_but_your_hits_ends_a_boss_of_the_tombs(name):
    m = _foe(name)
    foe_loses(champion(), m, 10**6)
    assert m["cur"] == 1
    m.update(cur=50, ward=20)
    foe_loses(champion(), m, 10)
    assert m["cur"] == 50, "a ward protects it"


# --- poison and ice work the same in an automatic fight --------------------------------
def test_an_ordinary_enemy_can_poison_an_automatic_fight(monkeypatch):
    def venomous(p, m):
        p.poison = 5

    monkeypatch.setitem(MONSTER_TURNS, "cow", venomous)
    monkeypatch.setitem(MONSTERS["cow"], "hp", 400)
    p = champion()
    assert "Poison courses" in output(fight_auto, p, "cow")
    assert p.poison == 0 and not p.frozen, "it ends with the fight"


# --- building blocks -------------------------------------------------------------------
def _noted(log, word):
    return lambda p, m: log.append(word)


def test_every_and_in_turn_and_sometimes():
    p, log = champion(), []
    act = every(3, _noted(log, "special"), _noted(log, "usual"))
    for turn in range(1, 7):
        act(p, _foe(turn=turn))
    assert log == ["usual", "usual", "special"] * 2
    log.clear()
    in_turn(_noted(log, "a"), _noted(log, "b"))(p, _foe())
    in_turn(lambda p, m: m.update(cur=0), _noted(log, "too late"))(p, _foe())
    assert log == ["a", "b"]
    log.clear()
    never = sometimes(1.0, _noted(log, "x"), _noted(log, "y"), when=lambda p, m: False)
    never(p, _foe())
    sometimes(1.0, _noted(log, "x"), _noted(log, "y"))(p, _foe())
    assert log == ["y", "x"]


def test_a_dazed_turn_is_not_counted():
    p, m = champion(), _foe(stunned=True)
    output(monster_turn, p, m)
    assert "turn" not in m
    output(monster_turn, p, m)
    assert m["turn"] == 1


def test_an_effect_follows_damage_unless_it_always_does():
    p, m, log = champion(), _foe(max_hit=0, attack=10**6), []
    for always in (False, True):
        output(make_attack, p, m, Attack(effect=lambda p, m, dmg: log.append(dmg), always=always))
    assert log == [0]


def test_a_wound_is_answered_and_other_damage_is_not():
    p, m = champion(), _foe(cur=100, hp=100)
    p.venge = True
    output(hurt, p, 10, "A rock falls on you for 10.")
    assert p.venge and m["cur"] == 100
    output(wound, p, m, 10, "It hits you for 10.")
    assert not p.venge and m["cur"] == 93


def test_an_unusual_boss_needs_one_function(monkeypatch):
    """Phases, a special on a timer and an ordinary moveset, in a few lines."""

    def roars(p, m):
        output(hurt, p, 1, "The cow ROARS.")
        m["roars"] = m.get("roars", 0) + 1

    calm = moveset([Attack("a hoof", "raises")])

    def act(p, m):
        if m["cur"] < m["hp"] // 2:
            strike(p, m, "magic", "The cow glows", "The glow fades")
            m["angry"] = True
        else:
            every(2, roars, calm)(p, m)

    monkeypatch.setitem(MONSTER_TURNS, "cow", act)
    p, m = champion(), _foe(hp=100, cur=100)
    for _ in range(4):
        output(monster_turn, p, m)
    assert m["roars"] == 2 and "angry" not in m
    m["cur"] = 10
    output(monster_turn, p, m)
    assert m["angry"]

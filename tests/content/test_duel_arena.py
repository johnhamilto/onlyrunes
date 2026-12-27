"""The Duel Arena: stakes, house rules, winning, losing and yielding."""

from __future__ import annotations

import random

import pytest
from helpers import do, kitted, output, settle, wear_best

from onlyrunes.content.desert.duel_arena import cmd_duel
from onlyrunes.core.player import Player
from onlyrunes.systems.combat.fight import combat_action

BROKEN_RULES = {
    "no food": ("eat", "NO FOOD"),
    "no prayer": ("pray protect from melee", "NO PRAYER"),
    "no specials": ("spec", "NO SPECIALS"),
}


def _duellist():
    p = kitted("duel_arena", 80)
    wear_best(p)
    p.add("coins", 10000)
    return p


def test_a_stake_is_needed():
    d = _duellist()
    out = output(cmd_duel, d, "")
    assert "Stake how much" in out, f"duel needs a stake: {out}"
    out = output(cmd_duel, d, "50")
    assert "Minimum stake" in out, f"minimum stake enforced: {out}"

    random.seed(6)
    coins0 = d.count("coins")
    output(cmd_duel, d, "1000")
    assert d.count("coins") == coins0 - 1000 and d.combat is not None and d.duel is not None, (
        "stake taken + duel starts"
    )
    assert d.combat["level"] == d.combat_level(), "opponent scaled to player"


@pytest.mark.parametrize("rule", BROKEN_RULES)
def test_a_rule_is_enforced(rule):
    d = _duellist()
    output(cmd_duel, d, "1000")
    d.duel["rule"] = rule
    command, answer = BROKEN_RULES[rule]
    out = output(combat_action, d, command)
    assert answer in out, f"rule enforced ({rule}): {out}"


def test_winning_pays_double():
    d = _duellist()
    coins0 = d.count("coins")
    output(cmd_duel, d, "1000")
    d.combat["cur"] = 1
    settle(d)
    assert d.combat is None, "duel resolves"
    assert d.duel is None and d.count("coins") == coins0 + 1000, (
        f"victory pays double: {d.count('coins') - coins0}"
    )


def test_losing_costs_the_stake_not_your_life():
    u = Player("Underdog")
    u.members = True
    u.add("coins", 500)
    u.location = "duel_arena"
    random.seed(2)
    output(cmd_duel, u, "200")
    guard = 0
    while u.combat is not None and guard < 300:
        guard += 1
        do(u, "attack")
    assert u.hp >= 1 and u.duel is None and u.count("coins") == 25 + 500 - 200, (
        f"loss forfeits stake, not life: hp={u.hp} coins={u.count('coins')}"
    )
    assert u.location == "duel_arena", "loser wakes at the arena"


def test_yielding_costs_the_stake():
    y = Player("Coward")
    y.members = True
    y.add("coins", 300)
    y.location = "duel_arena"
    random.seed(4)
    output(cmd_duel, y, "100")
    guard = 0
    while y.combat is not None and guard < 60:
        guard += 1
        do(y, "flee")
    assert y.duel is None and y.count("coins") == 25 + 300 - 100, (
        f"yielding forfeits the stake: {y.count('coins')}"
    )

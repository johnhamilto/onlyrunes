"""The Slayer Tower: level gates, what each horror needs you to wear, the finisher."""

from __future__ import annotations

import random

import pytest
from helpers import do, kitted, output, settle, wear, wear_best

from onlyrunes.core.belongings import SlayerTask
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, REGIONS, ROOMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.autofight import cmd_fight
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.world.walking import cmd_go


def _slayer(level=90, room="lumbridge_castle"):
    p = kitted(room, 90)
    p.skills["slayer"] = XP_TABLE[level]
    wear_best(p)
    p.add("swordfish", 500)
    return p


def test_the_tower_stands_by_canifis():
    assert ROOMS["canifis"]["exits"].get("tower") == "slayer_tower_1", "tower off canifis"
    for rm in ("slayer_tower_1", "slayer_tower_2", "slayer_tower_3"):
        assert ROOMS[rm].get("hostile") and REGIONS.get(rm) == "Morytania", f"{rm} hostile + region"


def test_the_gates():
    p = _slayer(10, "slayer_tower_3")
    out = output(cmd_fight, p, "abyssal demon")
    assert "slayer level 85" in out and p.combat is None, f"abyssal gated at 85: {out}"
    out = output(cmd_fight, p, "gargoyle")
    assert "slayer level 75" in out, f"gargoyle gated at 75: {out}"


def test_no_ambush_by_what_you_cannot_fight():
    p = _slayer(10)
    random.seed(2)
    for _ in range(40):
        p.location = "slayer_tower_2"
        output(cmd_go, p, "up")
        assert p.combat is None, "no ambush by ungated horrors"


def _hurt_by(p, monster):
    """What it says in 80 turns, and whether it drained a stat."""
    foe = new_monster(Player(), monster)
    p.stat_drain = {}
    text = "".join(output(resolve_monster_hit, p, foe) for _ in range(80))
    return text, bool(p.stat_drain)


@pytest.mark.parametrize(
    ("monster", "word", "gear", "without", "with_it"),
    [
        (
            "banshee",
            "SCREAM",
            "earmuffs",
            "banshee screams bare-headed",
            "earmuffs block the scream",
        ),
        (
            "basilisk",
            "gaze",
            "mirror shield",
            "basilisk gaze drains",
            "mirror shield reflects the gaze",
        ),
        (
            "aberrant spectre",
            "stench",
            "slayer helmet",
            "spectre stench sears",
            "slayer helm seals out the stench",
        ),
    ],
)
def test_protective_gear(monster, word, gear, without, with_it):
    p = _slayer()
    text, drained = _hurt_by(p, monster)
    assert word in text and drained, without
    wear(p, gear)
    text, drained = _hurt_by(p, monster)
    assert word not in text and not drained, with_it


def test_a_gargoyle_needs_the_rock_hammer():
    p = _slayer()
    g = new_monster(Player(), "gargoyle")
    g["cur"] = 1
    buf = ""
    random.seed(6)
    for _ in range(60):
        buf += output(resolve_player_hit, p, g)
        if "knits back together" in buf:
            break
    assert "knits back together" in buf and g["cur"] > 0, "gargoyle reforms without hammer"
    p.add("rock hammer")
    g["cur"] = 1
    won = False
    random.seed(6)
    for _ in range(60):
        output(resolve_player_hit, p, g)
        if g["cur"] <= 0:
            won = True
            break
    assert won, "rock hammer finishes it"


def test_the_whip_comes_from_abyssal_demons():
    assert not any(d[0] == "abyssal whip" for d in MONSTERS["greater demon"]["drops"]), (
        "greater demons lost the whip"
    )
    assert any(d[0] == "abyssal whip" for d in MONSTERS["abyssal demon"]["drops"]), (
        "abyssal demons drop the whip"
    )


def test_a_task_done_in_the_tower():
    h = _slayer(99, "slayer_tower_2")
    h.add("rock hammer")
    h.slayer_task = SlayerTask(monster="gargoyle", amount=3, remaining=3)
    random.seed(8)
    output(cmd_go, h, "up")
    settle(h)
    guard = 0
    while h.slayer_task and h.slayer_task.remaining > 0 and guard < 40:
        guard += 1
        if h.combat is None:
            if h.hp < 60:
                do(h, "eat swordfish")
            else:
                do(h, "fight gargoyle")
        else:
            do(h, "attack")
    assert h.slayer_task is None and h.task_streak >= 1, (
        f"gargoyle task completed in the tower: guard={guard}"
    )

"""Hitpoints come back: slowly as you act, at once when you rest."""

from __future__ import annotations

from helpers import finish, output, player, send

from onlyrunes.core.player import Player
from onlyrunes.systems.world.clock import pass_time
from onlyrunes.systems.world.travel import cmd_rest


def test_one_hitpoint_an_action_outside_a_fight():
    p = Player("Healer")
    p.hp = p.max_hp - 3
    output(pass_time, p)
    assert p.hp == p.max_hp - 2, "+1 hp per action out of combat"
    p.combat = {"name": "goblin", "cur": 5, "hp": 5}
    h0 = p.hp
    output(pass_time, p)
    assert p.hp == h0, "no regen mid-fight"
    p.combat = None


def test_resting_heals_fully():
    p = Player("Sleeper")
    p.hp = 3
    p.location = "lumbridge_castle"
    output(cmd_rest, p, "")
    assert p.hp == p.max_hp, "rest heals to full"


def test_breath_comes_back_over_time(in_browser):
    p = player("varrock_square", 50)
    p.hp, p.run_energy = 5, 0
    _t, o = send(p, "rest")
    assert p.hp >= p.max_hp - 1 and 0 < p.run_energy < 20, f"rest heals at once: {p.run_energy}"
    beats = finish(p, o)[0]
    assert p.run_energy == 100 and 6 <= len(beats) <= 10, f"then breath: {len(beats)}"

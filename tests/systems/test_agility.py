"""Rooftop courses: one obstacle an action, and a lap of six."""

from __future__ import annotations

import random

from helpers import kitted, output, player, rolls, send

from onlyrunes.core.term import XP_RATE
from onlyrunes.systems.skills.agility import cmd_agility
from onlyrunes.systems.world.walking import cmd_go


def test_a_lap_is_its_obstacles(in_browser):
    p = player("seers_village", 60)
    with rolls(0.0):
        xp = p.skills["agility"]
        texts = [send(p, "agility")[0] for _ in range(6)]

    assert (
        abs(p.skills["agility"] - xp - 570 * XP_RATE) <= 6
        and "clean lap" in texts[-1]
        and "clean lap" not in texts[-2]
    ), f"a lap is its obstacles: {texts[-1]}"
    assert send(player("ardougne", 89), "agility")[1]["failed"], "level gate"


def test_the_wilderness_course():
    p = kitted("deep_wilderness", 80)
    output(cmd_go, p, "course")
    assert p.location == "wilderness_course", "wildy course reachable"
    xp0 = p.skills["agility"]
    random.seed(2)
    output(cmd_agility, p, "")
    assert p.skills["agility"] - xp0 >= 48, "wildy lap grants big xp"
    q = kitted("wilderness_course", 10)
    out = output(cmd_agility, q, "")
    assert "level 52" in out, f"wildy course gated at 52: {out}"


def test_the_barbarian_course():
    p = kitted("agility_course", 80)
    out = output(cmd_agility, p, "")
    assert "lap" in out.lower() or "slip" in out.lower(), f"barbarian course still runs: {out}"

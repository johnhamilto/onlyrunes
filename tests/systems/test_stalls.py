"""Stealing from stalls: tea, gems, silk, and the guards."""

from __future__ import annotations

import json
import random

from helpers import do, kitted, output

from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.character.food import cmd_eat
from onlyrunes.systems.skills.jewellery import GEM_CUT
from onlyrunes.systems.skills.thieving import cmd_steal
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.web.actions import web_room_actions


def test_what_the_stalls_give():
    p = kitted("varrock_square", 80)
    random.seed(2)
    for _ in range(15):  # guards get lucky sometimes
        do(p, "steal")
        if p.has("cup of tea"):
            break
    assert p.has("cup of tea"), "tea stall stealable"
    p.location = "ardougne"
    got = False
    random.seed(5)
    for _ in range(30):
        output(cmd_steal, p, "gem")
        if any(p.count(g) > 0 for g in GEM_CUT):
            got = True
            break
    assert got, "gem stall yields uncut gems"
    out = do(p, "steal silk 10")
    assert "actions)" in out, f"batch stealing works: {out}"


def test_the_level_gate():
    p = kitted("ardougne", 1)
    out = output(cmd_steal, p, "gem")
    assert "level 75" in out, f"stall level gate: {out}"


def test_guards_never_kill_you():
    q2 = kitted("ardougne", 1)
    q2.hp = 2
    random.seed(1)
    for _ in range(30):
        output(cmd_steal, q2, "baker")  # too low level? baker needs 20 — gate
    q2.skills["thieving"] = XP_TABLE[21]
    for _ in range(40):
        output(cmd_steal, q2, "baker")
    assert q2.hp >= 1, f"guards never kill you: {q2.hp}"


def test_the_room_lists_them():
    p = kitted("ardougne", 80)
    out = output(cmd_look, p, "")
    assert "steal" in out and "gem stall" in out, f"look lists stalls: {out}"
    chips = json.loads(web_room_actions(p))
    labels = [c["actions"][0]["label"] for c in chips if c["kind"] == "gather"]
    assert labels.count("Steal") == 3, f"web Steal chips: {labels}"


def test_tea_is_food():
    p = kitted(level=80)
    p.add("cup of tea")
    p.hp = p.max_hp - 5
    out = output(cmd_eat, p, "cup of tea")
    assert p.hp == p.max_hp - 2, f"tea heals: {out}"

"""Runecrafting at the blood altar."""

from __future__ import annotations

import pytest
from helpers import attempt, do, kitted, output, player, send

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.systems.skills.runecraft import cmd_craftrune
from onlyrunes.systems.world.walking import cmd_go


def test_blood_runes(in_browser):
    p = player("blood_altar", 77, rune_essence=30)
    xp = p.skills["runecrafting"]
    send(p, "craftrune")
    assert (
        p.inventory == {"rune essence": 2, "blood rune": 28}
        and abs(p.skills["runecrafting"] - xp - 119 * 28) <= 1
    ), f"blood rune: {p.inventory}"
    assert send(player("blood_altar", 76, rune_essence=1), "craftrune")[1]["failed"], "blood level"


def test_the_fire_altar():
    p = kitted("al_kharid_square", 80)
    out = output(cmd_go, p, "altar")
    assert p.location == "fire_altar", f"fire altar reachable: {out}"
    p.add("rune essence", 10)
    out = do(p, "craftrune all")
    assert not p.has("rune essence"), f"all the essence went: {out}"
    assert p.count("fire rune") >= 10, f"fire runes crafted: {out}"
    assert p.count("fire rune") >= 20, f"mastery multiplier fired: {out}"


@pytest.mark.parametrize(
    ("room", "rune"),
    [
        ("mind_altar", "mind rune"),
        ("water_altar", "water rune"),
        ("earth_altar", "earth rune"),
        ("body_altar", "body rune"),
    ],
)
def test_every_altar_makes_its_rune(room, rune):
    p = kitted(room, 80, rune_essence=2)
    out = output(cmd_craftrune, p, "")
    assert p.has(rune), f"{rune} craftable: {out}"


@pytest.mark.parametrize(
    ("hub", "altar"),
    [
        ("monastery", "mind_altar"),
        ("swamp", "water_altar"),
        ("varrock_east_bank", "earth_altar"),
        ("barbarian_village", "body_altar"),
    ],
)
def test_altars_are_connected_both_ways(hub, altar):
    ex = "altar"
    ok = ROOMS[hub]["exits"].get(ex) == altar and ROOMS[altar]["exits"].get("out") == hub
    assert ok, f"{altar} wired"


@pytest.mark.parametrize(
    ("hub", "ex", "rune"),
    [("brimhaven", "altar", "nature rune"), ("catherby", "islet", "law rune")],
)
def test_nature_and_law_altars(hub, ex, rune):
    p = kitted(hub, 80, rune_essence=10)
    output(cmd_go, p, ex)
    output(cmd_craftrune, p, "")
    assert p.has(rune), f"{rune} craftable"


def test_chaos_runes_at_the_chaos_temple():
    p = kitted("chaos_temple", 80, rune_essence=5)
    output(cmd_craftrune, p, "")
    assert p.has("chaos rune"), "chaos runes at chaos temple"


def test_the_death_altar_opens_with_priest_in_peril():
    p = kitted("paterdomus", 80)
    q = Player("Fresh")
    q.members = True
    q.location = "paterdomus"
    out = output(cmd_go, q, "crypt")
    assert q.location == "paterdomus", f"death altar locked pre-quest: {out}"
    p.quests["priest_in_peril"] = "complete"
    output(cmd_go, p, "crypt")
    assert p.location == "death_altar", "death altar open post-quest"
    p.add("rune essence", 5)
    output(cmd_craftrune, p, "")
    assert p.has("death rune"), "death runes craftable"


@pytest.mark.parametrize(
    ("room", "rune"), [("cosmic_altar", "cosmic rune"), ("lunar_isle", "astral rune")]
)
def test_cosmic_and_astral_runes(in_browser, room, rune):
    p = player(room, rune_essence=1)
    attempt(p, "craftrune")
    assert p.has(rune), rune

"""Travelling takes time; goto goes room by room; teleports are instant."""

from __future__ import annotations

import json

import pytest
from helpers import finish, player, send

from onlyrunes.systems.world import journeys, walking
from onlyrunes.web.api import web_autostep


@pytest.fixture(autouse=True)
def safe_roads(in_browser, monkeypatch):
    for module in (journeys, walking):
        monkeypatch.setattr(module, "maybe_ambush", lambda p: None)


def _beats(p, line):
    return finish(p, send(p, line)[1])[0]


def test_a_journey_takes_three_beats_running():
    p = player("lumbridge_castle", 1)
    t, o = send(p, "travel varrock")
    assert p.location == "lumbridge_castle" and o["auto"] and o["steady"] and not o["failed"], (
        f"not there yet: {t}"
    )
    left, energy = p.auto["left"], p.run_energy
    send(p, "")
    send(p, "Travel  varrock")
    assert (p.auto["left"], p.run_energy) == (left, energy), "Enter changes nothing"
    beats, t, _last = finish(p, o)
    assert p.location == "varrock_square" and set(beats) == {250} and len(beats) == 3, (
        f"arrives running: {beats}"
    )


def test_without_energy_it_is_slow():
    p = player("varrock_square", 1)
    p.run_energy = 0
    beats = _beats(p, "travel lumbridge")
    assert beats.count(1000) >= 2 and p.location == "lumbridge_castle", (
        f"without energy it is slow: {beats}"
    )


def test_high_agility_never_walks():
    p = player("lumbridge_castle", 99)
    p.run_energy = 3
    for hub in ("ardougne", "lumbridge", "yanille"):
        beats = _beats(p, "travel " + hub)
        assert 1000 not in beats, f"99 agility never walks ({hub}): {beats}"


def test_low_agility_runs_out_of_breath():
    p = player("lumbridge_castle", 1)
    _beats(p, "travel ardougne")
    beats = _beats(p, "travel lumbridge")
    assert 1000 in beats, f"1 agility runs out on a long road: {beats}"


def test_stopping_leaves_you_on_the_way():
    p = player("lumbridge_castle", 50)
    _t, o = send(p, "goto varrock square")
    json.loads(web_autostep(p))
    where = p.location
    t, o = send(p, "stop")
    assert (
        not o["auto"]
        and p.location == where
        and where not in ("lumbridge_castle", "varrock_square")
    ), f"stopped on the way: {where}"


def test_a_closed_door_ends_the_walk():
    p = player("al_kharid_gate", 50)
    t, o = send(p, "goto al kharid square")
    more = finish(p, o)[1]
    assert p.location == "al_kharid_gate" and p.auto is None, f"a closed door ends it: {t + more}"


def test_teleports_are_instant():
    p = player("lumbridge_castle", 60, air_rune=9, law_rune=3)
    p.run_energy = 0
    t, o = send(p, "travel seers village")
    assert p.location == "seers_village" and not o["auto"] and p.count("law rune") == 2, (
        f"travel uses a teleport you can pay for: {t}"
    )
    p = player("lumbridge_castle", 40, earth_rune=1, air_rune=1, law_rune=1)
    send(p, "cast house teleport")
    assert p.location == "your_house", "home by spell"
    p = player("lumbridge_castle", 99, fire_rune=2, law_rune=2)
    p.seen.discard("trollheim")
    assert send(p, "cast trollheim teleport")[1]["failed"] and p.count("law rune") == 2, (
        "Trollheim must be climbed first"
    )


def test_the_blood_altar_can_be_walked_to():
    p = player("canifis", 77)
    _beats(p, "goto blood altar")
    assert p.location == "blood_altar", f"the altar can be walked to: {p.location}"
    assert "blood altar" in send(p, "examine blood rune")[0].lower(), "the guide knows it"

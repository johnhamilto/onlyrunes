"""Journeys, rest, teleports, rooftops, runite, and meals that take a turn."""

import contextlib
import io
import json
import random

import pytest

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.core.term import XP_RATE, session, strip_ansi
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.quickfight import fight_auto
from onlyrunes.systems.skills.gathering import cmd_mine
from onlyrunes.web.api import web_autostep, web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def player(room, level=99, **items):
    p = Player("T")
    p.members, p.location, p.seen = True, room, set(ROOMS)
    for s in p.skills:
        p.skills[s] = XP_TABLE[level]
    p.hp, p.prayer_points = p.max_hp, p.prayer_max()
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(web_command(p, line))
    return strip_ansi(o["text"]), o


def finish(p, o):
    beats, text = [], ""
    while o["auto"] and len(beats) < 400:
        beats.append(o["beat"])
        o = json.loads(web_autostep(p))
        text += strip_ansi(o["text"])
    return beats, text


def test_journey():
    maybe_ambush = lambda p: None  # the road is safe for this test


def test_a_journey_takes_time_less_with_agility_and_never_hurries():
    p = player("lumbridge_castle", 1)
    t, o = run(p, "travel varrock")
    assert p.location == "lumbridge_castle" and o["auto"] and o["steady"] and not o["failed"], (
        "not there yet",
        t,
    )
    left, energy = p.auto["left"], p.run_energy
    run(p, "")
    run(p, "Travel  varrock")
    run(p, "")
    run(p, "Travel  varrock")
    assert (p.auto["left"], p.run_energy) == (left, energy), "Enter changes nothing"
    beats, t = finish(p, o)
    assert p.location == "varrock_square" and set(beats) == {250} and len(beats) == 3, (
        "arrives running",
        beats,
    )
    p.run_energy = 0
    _t, o = run(p, "travel lumbridge")
    beats, _t = finish(p, o)
    assert beats.count(1000) >= 2 and p.location == "lumbridge_castle", (
        "without energy it is slow",
        beats,
    )
    p = player("lumbridge_castle", 99)
    p.run_energy = 3
    for hub in ("ardougne", "lumbridge", "yanille"):
        beats, _t = finish(p, run(p, "travel " + hub)[1])
        assert 1000 not in beats, (f"99 agility never walks ({hub})", beats)
    p = player("lumbridge_castle", 1)
    finish(p, run(p, "travel ardougne")[1])
    beats, _t = finish(p, run(p, "travel lumbridge")[1])
    assert 1000 in beats, ("1 agility runs out on a long road", beats)


def test_goto_moves_room_by_room_and_stopping_leaves_you_on_the_way():
    p = player("lumbridge_castle", 50)
    _t, o = run(p, "goto varrock square")
    json.loads(web_autostep(p))
    where = p.location
    t, o = run(p, "stop")
    assert (
        not o["auto"]
        and p.location == where
        and where not in ("lumbridge_castle", "varrock_square")
    ), ("stopped on the way", where)
    p = player("al_kharid_gate", 50)
    t, o = run(p, "goto al kharid square")
    beats, more = finish(p, o)
    assert p.location == "al_kharid_gate" and p.auto is None, ("a closed door ends it", t + more)


def test_rest_health_at_once_breath_over_time():
    p = player("varrock_square", 50)
    p.hp, p.run_energy = 5, 0
    _t, o = run(p, "rest")
    assert p.hp >= p.max_hp - 1 and 0 < p.run_energy < 20, ("rest heals at once", p.run_energy)
    beats, _t = finish(p, o)
    assert p.run_energy == 100 and 6 <= len(beats) <= 10, ("then breath", len(beats))


def test_teleports_are_instant():
    p = player("lumbridge_castle", 60, air_rune=9, law_rune=3)
    p.run_energy = 0
    t, o = run(p, "travel seers village")
    assert p.location == "seers_village" and not o["auto"] and p.count("law rune") == 2, (
        "travel uses a teleport you can pay for",
        t,
    )
    p = player("lumbridge_castle", 40, earth_rune=1, air_rune=1, law_rune=1)
    run(p, "cast house teleport")
    assert p.location == "your_house", "home by spell"
    p = player("lumbridge_castle", 99, fire_rune=2, law_rune=2)
    p.seen.discard("trollheim")
    assert run(p, "cast trollheim teleport")[1]["failed"] and p.count("law rune") == 2, (
        "Trollheim must be climbed first"
    )


def test_rooftops_one_obstacle_an_action():
    p = player("seers_village", 60)
    real, random.random = random.random, lambda: 0.0
    xp = p.skills["agility"]
    texts = [run(p, "agility")[0] for _ in range(6)]
    random.random = real
    assert (
        abs(p.skills["agility"] - xp - 570 * XP_RATE) <= 6
        and "clean lap" in texts[-1]
        and "clean lap" not in texts[-2]
    ), ("a lap is its obstacles", texts[-1])
    assert run(player("ardougne", 89), "agility")[1]["failed"], "level gate"


def test_runite():
    p = player("al_kharid_square", 85, runite_ore=1, coal=8)
    run(p, "smelt rune bar")
    assert p.inventory == {"rune bar": 1}, ("rune bar", p.inventory)
    anvil = next(r for r in ROOMS if ROOMS[r].get("anvil"))
    assert run(player(anvil, 98, rune_bar=5, hammer=1), "smith rune platebody")[1]["failed"], (
        "platebody needs 99"
    )
    p = player(anvil, 99, rune_bar=5, hammer=1)
    run(p, "smith rune platebody")
    assert p.has("rune platebody") and not p.has("rune bar"), "rune platebody"
    assert run(player("mining_guild", 84, rune_pickaxe=1), "mine runite")[1]["failed"], (
        "mining level"
    )
    p = player("mining_guild", 99, rune_pickaxe=1)
    for _ in range(400):
        session.quiet = True
        cmd_mine(p, "runite")
    session.quiet = False
    assert 60 < p.count("runite ore") < 170, ("scarce", p.count("runite ore"))


def test_blood_runes():
    p = player("blood_altar", 77, rune_essence=30)
    xp = p.skills["runecrafting"]
    run(p, "craftrune")
    assert (
        p.inventory == {"rune essence": 2, "blood rune": 28}
        and abs(p.skills["runecrafting"] - xp - 119 * 28) <= 1
    ), ("blood rune", p.inventory)
    assert run(player("blood_altar", 76, rune_essence=1), "craftrune")[1]["failed"], "blood level"
    p = player("canifis", 77)
    finish(p, run(p, "goto blood altar")[1])
    assert p.location == "blood_altar", ("the altar can be walked to", p.location)
    assert "blood altar" in run(p, "examine blood rune")[0].lower(), "the guide knows it"


def test_essence_grows_with_mining_its_xp_does_not():
    real, random.random = random.random, lambda: 0.0
    for lvl, want in ((9, 1), (10, 2), (99, 10)):
        p = player("essence_mine", lvl)
        xp = p.skills["mining"]
        run(p, "mine")
        assert p.count("rune essence") == want and p.skills["mining"] - xp == 25, (
            f"essence at {lvl}",
            p.inventory,
        )
    p = player("mining_guild", 99, rune_pickaxe=1)
    run(p, "mine coal")
    assert p.count("coal") == 1, ("ore stays at one", p.inventory)
    random.random = real


def test_a_reflex_meal_takes_the_turn_by_hand_and_in_auto_fights():
    p = player("cow_field", 60, shark=5)
    hits = []
    real_hit, resolve_monster_hit = resolve_monster_hit, lambda p, m: hits.append(1)
    run(p, "fight cow")
    p.combat["cur"] = p.combat["hp"] = 10**6
    p.hp = 10
    hits.clear()
    run(p, "attack")
    assert len(hits) == 2 and p.count("shark") == 4, ("by hand: the foe hits again", len(hits))
    swings = []
    real_swing, resolve_player_hit = (
        resolve_player_hit,
        lambda p, m: swings.append(1) or (m.update(cur=0) or "won"),
    )
    p.combat, p.hp = None, 10
    hits.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        fight_auto(p, "cow", {})
    assert len(hits) == 1 and len(swings) == 1 and p.count("shark") == 3, (
        "auto: a meal, a hit, then the swing",
        (hits, swings),
    )
    resolve_monster_hit, resolve_player_hit = real_hit, real_swing

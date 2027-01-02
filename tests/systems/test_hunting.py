"""Hunting: traps at four grounds, falcons, bird houses, the herbiboar, and what the catch is for."""

from __future__ import annotations

import json
import random
from collections import Counter

import pytest
from helpers import (
    attempt,
    buttons,
    finish,
    kitted,
    output,
    play_out,
    player,
    quietly,
    rolls,
    send,
    send_flat,
    wear,
)

from onlyrunes.core.gear import ammo_fits
from onlyrunes.core.tables import HERBS, ITEMS, ROOMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.quickfight import fight_auto
from onlyrunes.systems.records.guide import guide_lines
from onlyrunes.systems.skills.birdhouses import BIRD_HOUSES, FILLS_IN
from onlyrunes.systems.skills.herbiboar import TRACKS, herbiboar_herbs, herbiboar_xp
from onlyrunes.systems.skills.hunter import HUNT, catch_chance
from onlyrunes.web.api import player_from_json, player_to_json
from onlyrunes.web.status import web_panel

pytestmark = pytest.mark.usefixtures("in_browser")


# --- traps -----------------------------------------------------------------------


def test_every_creature_lives_in_a_real_place_and_gives_real_things():
    for name, prey in HUNT.items():
        assert prey.ground in ROOMS and prey.trap in ITEMS, name
        assert all(item in ITEMS for item in prey.loot), name


def test_traps_stay_where_they_were_set():
    p = player("feldip_hills", 99, box_trap=2, logs=4)
    send(p, "settrap red chinchompa")
    assert attempt(p, "settrap moonlight antelope")[1], "the antelope lives elsewhere"
    p.location = "avium_savannah"
    text, _failed = play_out(p, "settrap moonlight all")
    assert len(p.traps) == 5 and p.count("logs") == 0, text
    p.actions += 100
    with rolls(0):
        text, failed = attempt(p, "check")
    assert not failed and "1 of your traps is at Feldip" in text, text
    assert p.count("moonlight antelope antler") == 4 and p.count("logs") == 0, "pits use logs up"
    assert [t["creature"] for t in p.traps.values()] == ["red chinchompa"]
    p.location = "feldip_hills"
    with rolls(0.99):
        text, _failed = attempt(p, "check")
    assert not p.traps and p.count("box trap") == 2, f"a box trap comes back: {text}"


def test_traps_from_an_old_save_still_work():
    p = player("feldip_hills", 60)
    p.traps = {"3": {"creature": "grey chinchompa", "at": 0}}
    p = player_from_json(player_to_json(p))
    p.actions = 99
    send(p, "check")
    assert not p.traps and p.has("box trap")


def test_spotted_fur_helps_you_catch():
    p = player("feldip_hills", 70)
    bare = catch_chance(p, 63)
    wear(p, "spottier cape")
    assert catch_chance(p, 63) == pytest.approx(bare + 0.10)


# --- falconry ----------------------------------------------------------------------


def test_falconry_needs_the_glove():
    p = player("piscatoris_falconry", 60, coins=600)
    assert attempt(p, "falcon")[1] and "shop" in buttons(p)
    send(p, "buy falconer's glove")
    with rolls(0):
        send(p, "falcon")
    assert p.has("dark kebbit fur"), "alone, the best you can catch"
    assert attempt(p, "falcon dashing")[1], "Hunter 69"
    assert "falcon dark kebbit all" in buttons(p)


def test_a_falcon_run_goes_on_after_a_miss():
    p = player("piscatoris_falconry", 99, **{"falconer's_glove": 1})
    random.seed(1)
    _t, reply = send(p, "falcon spotted 12")
    _beats, _text, last = finish(p, reply)
    assert p.count("spotted kebbit fur") == 12 and not last["auto"]


# --- bird houses ----------------------------------------------------------------------


def test_bird_houses_fill_while_you_are_away():
    p = player("fossil_island", 99, yew_logs=6, redwood_logs=1)
    play_out(p, "birdhouse yew all")
    assert len(p.birdhouses) == 4 and p.count("yew logs") == 2, "four spots"
    assert attempt(p, "birdhouse redwood")[1], "no room"
    text, failed = attempt(p, "birdhouse")
    assert failed and "full in" in text, "not yet"
    p = player_from_json(player_to_json(p))
    p.actions += FILLS_IN
    assert json.loads(web_panel(p))["traps"][0] == {
        "creature": "yew bird house",
        "ready": True,
        "left": 0,
    }
    assert "birdhouse" in buttons(p)
    xp = p.skills["hunter"]
    send(p, "birdhouse")
    assert not p.birdhouses and p.count("bird's nest") >= 8 and p.count("raw bird meat") == 40
    assert p.skills["hunter"] - xp == 4 * 5 * BIRD_HOUSES["yew logs"][3]


def test_a_bird_house_needs_both_skills():
    p = player("fossil_island", 50, maple_logs=1, yew_logs=1)
    assert attempt(p, "birdhouse yew")[1] and not attempt(p, "birdhouse maple")[1]
    p.skills["crafting"], p.birdhouses = 0, []
    p.add("maple logs")
    assert attempt(p, "birdhouse maple")[1]


# --- the herbiboar ---------------------------------------------------------------------


def test_following_the_tracks():
    random.seed(4)
    p = player("mushroom_forest", 99)
    assert not attempt(p, "track")[1], "the command box lets go of it"
    before, answers = p.skills["hunter"], []
    for _ in range(TRACKS.steps):
        answers.append(p.trail["answer"])
        assert sorted(f"track {c}" for c in p.trail["choices"]) == sorted(
            b for b in buttons(p) if b.startswith("track ")
        )
        send(p, f"track {answers[-1]}")
    assert p.trail is None and any("grimy" in item for item in p.inventory)
    assert p.skills["hunter"] - before == 5 * (150 + 2476)
    assert all(a != b for a, b in zip(answers, answers[1:], strict=False)), (
        "never the same twice: Enter alone does not pass"
    )


def test_a_wrong_turn_loses_the_trail():
    p = player("mushroom_forest", 80)
    send(p, "track")
    wrong = next(c for c in p.trail["choices"] if c != p.trail["answer"])
    text, _failed = attempt(p, f"track {wrong}")
    assert "cold" in text and p.trail is None and not p.inventory
    send(p, "track")
    assert attempt(p, "track banana")[1] and p.trail, "a word that is not here costs nothing"
    send(p, "go out")
    p.location = "mushroom_forest"
    low = player("mushroom_forest", 79)
    assert attempt(low, "track")[1] and low.trail is None


def test_herbs_depend_on_herblore():
    p = player("mushroom_forest", 99)
    assert "grimy torstol" in herbiboar_herbs(p) and "grimy toadflax" not in herbiboar_herbs(p)
    p.skills["herblore"] = XP_TABLE[31]
    assert all(HERBS[h][1] <= 31 for h in herbiboar_herbs(p))
    assert [herbiboar_xp(player(level=n)) for n in (80, 95, 99)] == [1950, 2400, 2476]


# --- what the catch is for --------------------------------------------------------------


def test_bolts_and_the_crossbows_that_fire_them():
    p = player("lumbridge_castle", 99, chisel=1, kebbit_spike=1, sunlight_antelope_antler=2)
    send(p, "fletch kebbit bolts")
    send(p, "fletch sunlight antler bolts")
    assert p.count("kebbit bolts") == 12 and p.count("sunlight antler bolts") == 12
    assert attempt(p, "fletch hunters' sunlight crossbow")[1], "it starts from the plain one"
    p.add("hunters' crossbow")
    send(p, "fletch hunters' sunlight crossbow")
    assert p.has("hunters' sunlight crossbow") and not p.has("hunters' crossbow")
    for bow, fires in (
        ("hunters' crossbow", {"kebbit bolts"}),
        ("hunters' sunlight crossbow", {"sunlight antler bolts", "moonlight antler bolts"}),
    ):
        every = ("kebbit bolts", "sunlight antler bolts", "moonlight antler bolts", "runite bolts")
        assert {b for b in every if ammo_fits(bow, b)} == fires, bow
    assert not ammo_fits("rune crossbow", "kebbit bolts")


def test_fur_becomes_clothes():
    p = player("lumbridge_castle", 99, needle=1, thread=3, dark_kebbit_fur=2)
    send(p, "craft gloves of silence")
    assert p.has("gloves of silence") and not p.has("dark kebbit fur")


def test_antelope_meat_heals():
    p = player("lumbridge_castle", 99, cooked_moonlight_antelope=1)
    p.hp = 10
    send(p, "eat cooked moonlight antelope")
    assert p.hp >= 36


def test_every_catch_has_a_source_and_a_use_in_the_guide():
    for item in (
        "moonlight antelope antler",
        "dark kebbit fur",
        "black chinchompa",
        "kebbit spike",
    ):
        text = str(guide_lines(item))
        assert "hunter" in text, f"{item}: {text}"


# --- chinchompas -------------------------------------------------------------------------


def _thrower(chin="black chinchompa", n=500):
    p = kitted("cow_field", 99)
    p.inventory[chin] = n
    quietly(p.equip_item, chin, True)
    p.style = "ranged"
    return p


def test_a_throw_uses_one_up_and_the_last_one_counts():
    p = _thrower(n=2)
    m = new_monster(p, "cow") | {"hp": 9999, "cur": 9999}
    quietly(resolve_player_hit, p, m)
    assert p.equipment["weapon"] == "black chinchompa" and not p.has("black chinchompa")
    with rolls(0):
        quietly(resolve_player_hit, p, m)
    assert p.equipment["weapon"] is None
    assert quietly(resolve_player_hit, p, m) == "noattack", "nothing left to throw"


def test_the_blast_reaches_the_next_in_line():
    random.seed(2)
    p = _thrower()
    m = new_monster(p, "hill giant")
    while m["cur"] > 0:
        quietly(resolve_player_hit, p, m)
    name, room, damage = p.blast
    assert (name, room) == ("hill giant", "cow_field") and damage >= m["hp"], "all of it, in black"
    nxt = new_monster(p, "hill giant")
    said = output(resolve_player_hit, p, nxt)
    assert "caught in the last blast" in said and nxt["cur"] <= 1
    other = new_monster(p, "cow")
    assert "last blast" not in output(resolve_player_hit, p, other), "only its own kind"


def test_bosses_stand_alone():
    random.seed(2)
    p = _thrower()
    m = new_monster(p, "king black dragon")
    for _ in range(20):
        quietly(resolve_player_hit, p, m)
    assert p.blast[2] == 0


def test_chinchompas_make_long_fights_short():
    random.seed(3)
    used = Counter()
    for chin in ("chinchompa", "black chinchompa"):
        p = _thrower(chin)
        for _ in range(40):
            p.hp = p.max_hp
            quietly(fight_auto, p, "hill giant", {})
        used[chin] = 499 - p.count(chin)
    assert used["black chinchompa"] < 100 < used["chinchompa"], used


def test_gear_never_reaches_for_a_chinchompa():
    assert best_gear_for_style("ranged")["weapon"] not in ("black chinchompa", "red chinchompa")
    p = kitted("cow_field", 99, black_chinchompa=50, shortbow=1, bronze_arrow=50)
    send_flat(p, "gear ranged")
    assert p.equipment["weapon"] == "shortbow" and p.count("black chinchompa") == 50

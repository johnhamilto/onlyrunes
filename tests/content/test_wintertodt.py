"""The Wintertodt: a round of fires, its signs, the cold, and the supply crates."""

from __future__ import annotations

import json
import random

import pytest
from helpers import attempt, buttons, kitted, output, player, rolls, send, send_flat

from onlyrunes.core.tables import ITEMS, ROOMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.character.spells import staff_runes
from onlyrunes.systems.combat.conditions import conditions_of_foe
from onlyrunes.systems.records.collection_log import log_pages
from onlyrunes.systems.wintertodt.round import SIGNS, WARM_CLOTHES, cold
from onlyrunes.systems.wintertodt.supplies import SUPPLIES, UNIQUES, crates_for, open_crate
from onlyrunes.web.status import web_status

pytestmark = pytest.mark.usefixtures("in_browser")


def _inside(level=99, **items):
    p = kitted("wintertodt_prison", level, knife=1, **(items or {"shark": 20}))
    p.achievements = ["x"]
    send(p, "wintertodt")
    assert p.contest
    return p


def _wise(p):
    r = p.contest
    if r.get("sign"):
        answer = SIGNS[r["sign"]].answer
        if answer != "feed" or r["kindling"] or r["roots"]:
            return answer
    if r["broken"]:
        return "repair"
    if not r["lit"]:
        return "light"
    return "feed" if r["kindling"] else "fletch" if r["roots"] else "chop"


def _play(p, choose=_wise, limit=90):
    said = ""
    for _ in range(limit):
        if not p.contest:
            break
        said += send_flat(p, choose(p))[0]
    return said


def test_who_may_go_in():
    p = kitted("wintertodt_prison", 49, knife=1)
    assert attempt(p, "wintertodt")[1] and not p.contest, "Firemaking 50"
    p = kitted("wintertodt_prison", 50)
    text, failed = attempt(p, "wintertodt")
    assert failed and "knife" in text, "and the tools"
    assert ROOMS["wintertodt_camp"]["shop"] and ROOMS["wintertodt_camp"]["bank"]


def test_a_round_well_played():
    random.seed(3)
    p = _inside()
    fm = p.skills["firemaking"]
    said = _play(p)
    assert "is gone. For now" in said and p.kill_log["wintertodt"] == 1, said[-400:]
    assert p.skills["firemaking"] - fm > 5 * 100 * 99, "a hundred times your level, and more"
    assert "supply crates" in said and p.location == "wintertodt_prison"
    assert p.count("shark") > 12, "someone who reads the signs eats little"
    assert buttons(p)[0] == "wintertodt", "and again"


def test_the_moves_come_first_in_the_row_and_include_every_answer():
    p = _inside()
    assert buttons(p)[0] == "chop"
    send(p, "chop")
    assert buttons(p)[:2] == ["feed", "fletch"]
    p.contest["sign"] = "fall"
    assert {"step", "lift", "repair", "feed"} <= set(buttons(p)), "it does not give itself away"


@pytest.mark.parametrize("sign", SIGNS)
def test_each_sign(sign):
    for right in (True, False):
        p = _inside()
        p.contest.update(sign=sign, roots=9, turn=3)
        text, _reply = send_flat(p, SIGNS[sign].answer if right else "chop")
        r = p.contest
        assert (SIGNS[sign].good in text) == right and (SIGNS[sign].bad in text) != right, text
        if right:
            assert r["lit"] and not r["broken"] and not r["down"]
        elif sign == "snow":
            assert r["roots"] < 9, "half is buried"
        elif sign == "wind":
            assert not r["lit"] and attempt(p, "feed")[1]
            send(p, "light")
            assert r["lit"]
        elif sign == "ice":
            assert r["broken"] and attempt(p, "light")[1], "first repair, then light"
            send(p, "repair")
            send(p, "light")
            assert r["lit"]
        else:
            assert r["down"] == 1
            p.contest["sign"] = ""
            send(p, "lift")
            assert r["down"] == 0


def test_warm_clothes_and_a_bonfire_help():
    p = _inside()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(random, "uniform", lambda a, b: 1)
        bare = cold(p, p.contest)
        for item in WARM_CLOTHES:
            p.equipment[ITEMS[item]["equip"]["slot"]] = item
        dressed = cold(p, p.contest)
        p.bonfire = {"hp": 5, "left": 3}
        by_the_fire = cold(p, p.contest)
        p.contest["lit"] = False
        dark = cold(p, p.contest)
    assert bare > dressed >= by_the_fire < dark


def test_the_cold_wins():
    p = _inside(bread=1)
    p.hp, p.autoeat = 2, False
    text, _reply = send_flat(p, "chop")
    assert p.contest is None and p.location == "wintertodt_camp" and p.hp > 0, text
    assert p.has("bread"), "nothing is lost but the points"


def test_leaving_gives_the_round_up():
    p = _inside()
    send(p, "south")
    assert p.contest is None and p.location == "wintertodt_camp"
    send(p, "north")
    assert p.contest is None


def test_a_meal_takes_a_turn_and_time_heals_nobody():
    p = _inside()
    p.hp, p.autoeat = 50, False
    turn = p.contest["turn"]
    send(p, "look")
    assert p.hp == 50 and p.contest["turn"] == turn, "looking is free, and heals nothing"
    send(p, "eat shark")
    assert p.contest["turn"] == turn + 1


def test_no_runs_inside():
    p = _inside()
    _text, reply = send(p, "chop all")
    assert not reply["auto"] and p.contest["turn"] <= 1


def test_chopping_elsewhere_is_as_before():
    p = player("lumbridge_castle", 99, bronze_axe=1, logs=1, tinderbox=1)
    p.location = next(r for r, d in ROOMS.items() if "oak" in d.get("trees", []))
    with rolls(0):
        send(p, "chop oak")
        send(p, "light logs")
    assert p.has("oak logs") and p.fire


def test_the_strip_says_how_it_stands():
    p = _inside()
    p.contest.update(roots=3, down=1, points=120)
    assert json.loads(web_status(p))["enemy"]["hp"] == 100
    p.contest["cur"] = 85.89999
    assert json.loads(web_status(p))["enemy"]["hp"] == 86, "whole numbers"
    words = [text for text, _tone in conditions_of_foe(p, p.contest)]
    assert words == ["your fire is lit", "1 pyromancer down", "120 points", "3 roots"]


# --- crates ---------------------------------------------------------------------------


def test_crates_grow_with_points():
    with rolls(0.5):
        assert [crates_for(n) for n in (0, 499, 500, 740, 760, 1000)] == [0, 0, 2, 2, 3, 3]


def test_supplies_follow_your_levels():
    random.seed(5)
    for level in (50, 99):
        p = kitted(level=level)
        for _ in range(300):
            output(open_crate, p)
        allowed = {row[1] for rows in SUPPLIES.values() for row in rows if row[0] <= level}
        assert set(p.loot_log) <= allowed | set(UNIQUES), level
    assert "runite ore" in p.loot_log and "iron ore" not in p.loot_log
    assert all(row[1] in ITEMS for rows in SUPPLIES.values() for row in rows)


def test_rare_finds_are_logged_and_clothes_do_not_repeat():
    random.seed(6)
    p = kitted()
    for _ in range(4000):
        output(open_crate, p)
    got = {i: p.count(i) for i in UNIQUES}
    assert all(got[i] == 1 for i in UNIQUES if i != "dragon axe") and got["dragon axe"] > 3, got
    assert set(log_pages()["wintertodt"]["items"]) == set(UNIQUES)
    assert "pyromancer hood" in p.log_first


def test_the_tome_supplies_fire_runes():
    p = player(tome_of_fire=1)
    send(p, "equip tome of fire")
    assert staff_runes(p) == {"fire rune"}


def test_the_whole_outfit_adds_a_little_xp():
    p = player("cow_field", 99, tinderbox=1, logs=2)
    for item in WARM_CLOTHES[:4]:
        p.equipment[ITEMS[item]["equip"]["slot"]] = item
    p.skills["firemaking"] = XP_TABLE[50]
    send(p, "light logs")
    assert p.skills["firemaking"] - XP_TABLE[50] == 205

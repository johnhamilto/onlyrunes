"""Runs: one action a beat, the counters, their speed, and what stops them."""

from __future__ import annotations

import json
import random

import pytest
from helpers import do, player, send

from onlyrunes.core.tables import PICKPOCKET, ROOMS
from onlyrunes.core.term import session, strip_ansi
from onlyrunes.systems.skills import gathering
from onlyrunes.web.api import web_autostep

pytestmark = pytest.mark.usefixtures("in_browser")

TREE = next(name for name, room in ROOMS.items() if "magic" in (room.get("trees") or []))


@pytest.fixture
def even_odds(monkeypatch):
    """Every swing of the axe has one chance in two."""
    monkeypatch.setattr(gathering, "gather_chance", lambda level, req: 0.5)
    random.seed(4)


def _beat(p):
    o = json.loads(web_autostep(p))
    return strip_ansi(o["text"]), o["auto"]


def test_a_count_means_that_many_logs(even_odds):
    p = player(TREE, rune_axe=1)
    t, o = send(p, "chop magic 10")
    assert p.auto["tries"] == 1 and p.count("magic logs") <= 1, f"one action per command: {t}"
    n, going = 1, o["auto"]
    while going:
        before = p.count("magic logs")
        t, going = _beat(p)
        n += 1
        assert p.count("magic logs") - before <= 1, "never more than one a beat"
    assert p.count("magic logs") == 10 and n > 10 and "0 left" in t, f"exactly ten logs: {t}"


def test_all_has_no_end_until_you_stop(even_odds):
    p = player(TREE, rune_axe=1)
    p.bank["magic logs"] = 30
    t, o = send(p, "chop magic all")
    for _ in range(60):
        more, going = _beat(p)
        t += more
    assert going and p.count("magic logs") > 20, "all goes on"
    assert "left" not in t and "held + 30 banked" in t, f"no countdown without an end: {t}"
    had = p.auto["tries"]
    _t, o = send(p, "")
    assert p.auto["tries"] == had + 1 and o["auto"], "Enter hurries it"
    send(p, "Chop  magic all")
    assert p.auto["tries"] == had + 2, "so does the same command"
    t, o = send(p, "stop")
    assert not o["auto"] and "woodcutting xp" in t, f"stop ends it with the totals: {t}"
    send(p, "chop magic auto 3")
    t, o = send(p, "inventory")
    assert p.auto is None and "magic logs" in t, "another command replaces it"
    t, o = send(p, "chop teak all")
    assert not o["auto"] and o["failed"] and "No teak" in t, f"a refusal starts nothing: {t}"


def test_materials_set_the_end():
    p = player(TREE, tinderbox=1, magic_logs=5)
    assert "(4 left)" in send(p, "light magic logs")[0], "single shows what is left"
    t, _o = send(p, "light magic logs 50")
    assert "3 left" in t, f"material beats a larger count: {t}"
    while p.auto:
        t, _g = _beat(p)
    assert "You have no magic logs" in t and "actions)" in t, f"ends when out: {t}"
    p = player("al_kharid_square", iron_ore=9, coal=5)
    assert "(1 left" in send(p, "smelt steel bar")[0], "the scarcest material counts"


def test_a_thief_eats_then_stops_alive(monkeypatch):
    room = next(r for r in ROOMS if ROOMS[r].get("pickpocket"))
    mark = ROOMS[room]["pickpocket"][0]
    _lvl, _xp, coins, _dmg = PICKPOCKET[mark]
    monkeypatch.setitem(PICKPOCKET, mark, (40, 0, coins, 5))
    p = player(room, 40, shark=1)
    send(p, f"pickpocket {mark} all")
    for _ in range(3000):
        if not p.auto:
            break
        _beat(p)
    assert not p.auto and p.hp > 0 and p.location == room and not p.has("shark"), (
        f"eats, then stops before dying: {p.hp}"
    )


def test_the_sawmill_does_the_whole_order_at_once():
    p = player("sawmill", oak_logs=100, coins=10**6)
    t, o = send(p, "saw oak logs all")
    assert p.count("oak plank") == 100 and not o["auto"], f"sawing is instant and complete: {t}"


def test_runecrafting_takes_28_at_a_time():
    p = player("air_altar", rune_essence=61)
    xp = p.skills["runecrafting"]
    t, _o = send(p, "craftrune")
    assert p.count("rune essence") == 33 and p.skills["runecrafting"] - xp == 28 * 25, (
        f"28 essence, 28 times the XP: {t}"
    )
    send(p, "craftrune")
    send(p, "craftrune")
    assert p.count("rune essence") == 0, "the last few still work"


@pytest.mark.parametrize(
    ("lvl", "tools", "want"),
    [
        (1, ["rune_axe"], 600),
        (40, ["bronze_axe", "adamant_axe", "rune_axe"], 400),
        (41, ["bronze_axe", "rune_axe"], 350),
    ],
)
def test_the_best_axe_you_can_use_sets_the_speed(lvl, tools, want):
    p = player("lumbridge_forest", lvl, **{t: 1 for t in tools})
    assert send(p, "chop tree all")[1]["beat"] == want, f"axe speed at {lvl}: {tools}"


def test_other_tools_and_speeds():
    p = player(TREE, 99, rune_axe=1)
    p.equipment["weapon"] = "dragon axe"
    assert send(p, "chop magic all")[1]["beat"] == 300, "a wielded axe counts"
    p = player(TREE, 99, dragon_axe=1, chisel=1, uncut_ruby=5)
    assert send(p, "cut ruby all")[1]["beat"] == 400, "cutting gems keeps the normal speed"
    assert "0.35s" in send(player(TREE, rune_axe=1), "examine rune axe")[0], (
        "examine tells the speed"
    )


def test_a_terminal_run_ends_by_itself():
    session.web = False
    p = player(TREE, rune_axe=1)
    do(p, "chop magic all")
    assert p.auto is None and p.count("magic logs") > 500, "no endless loop"

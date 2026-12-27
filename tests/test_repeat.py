"""Repeated commands: one action per beat, the counters, and what stops them."""

import contextlib
import io
import json

import pytest

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, PICKPOCKET, ROOMS, SHOPS
from onlyrunes.core.term import session, strip_ansi
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.skills.tools import gather_chance
from onlyrunes.web.api import web_autostep, web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def player(room, level=99, **items):
    p = Player("T")
    p.members, p.location = True, room
    for s in p.skills:
        p.skills[s] = XP_TABLE[level]
    p.hp = p.max_hp
    for i, q in items.items():
        p.inventory[i.replace("_", " ")] = q
    return p


def send(p, line):
    o = json.loads(web_command(p, line))
    return strip_ansi(o["text"]), o


def beat(p):
    o = json.loads(web_autostep(p))
    return strip_ansi(o["text"]), o["auto"]


def test_repeat():
    TREE = next(r for r in ROOMS if "magic" in (ROOMS[r].get("trees") or []))
    real = gather_chance
    gather_chance = lambda level, req: 0.5
    # --- a count means that many logs, misses not included; one action per beat ---
    p = player(TREE, rune_axe=1)
    t, o = send(p, "chop magic 10")
    assert p.auto["tries"] == 1 and p.count("magic logs") <= 1, ("one action per command", t)
    n = 1
    while o["auto"] if n == 1 else going:
        before = p.count("magic logs")
        t, going = beat(p)
        n += 1
        assert p.count("magic logs") - before <= 1, "never more than one a beat"
    assert p.count("magic logs") == 10 and n > 10 and "0 left" in t, ("exactly ten logs", t)
    # --- all: no end, no 'left', shows what you own ---
    p = player(TREE, rune_axe=1)
    p.bank["magic logs"] = 30
    t, o = send(p, "chop magic all")
    for _ in range(60):
        more, going = beat(p)
        t += more
    assert going and p.count("magic logs") > 20, "all goes on"
    assert "left" not in t and "held + 30 banked" in t, ("no countdown without an end", t)
    had = p.auto["tries"]
    _t, o = send(p, "")
    assert p.auto["tries"] == had + 1 and o["auto"], "Enter hurries it"
    send(p, "Chop  magic all")
    assert p.auto["tries"] == had + 2, "so does the same command"
    t, o = send(p, "stop")
    assert not o["auto"] and "woodcutting xp" in t, ("stop ends it with the totals", t)
    send(p, "chop magic auto 3")
    t, o = send(p, "inventory")
    assert p.auto is None and "magic logs" in t, "another command replaces it"
    t, o = send(p, "chop teak all")
    assert not o["auto"] and o["failed"] and "No teak" in t, ("a refusal starts nothing", t)
    gather_chance = real
    # --- materials set the end, single or repeated ---
    p = player(TREE, tinderbox=1, magic_logs=5)
    assert "(4 left)" in send(p, "light magic logs")[0], "single shows what is left"
    t, _o = send(p, "light magic logs 50")
    assert "3 left" in t, ("material beats a larger count", t)
    while p.auto:
        t, _g = beat(p)
    assert "You have no magic logs" in t and "actions)" in t, ("ends when out", t)
    p = player("al_kharid_square", iron_ore=9, coal=5)
    assert "(1 left" in send(p, "smelt steel bar")[0], "the scarcest material counts"
    # --- hurt while thieving: eat, then stop alive ---
    room = next(r for r in ROOMS if ROOMS[r].get("pickpocket"))
    mark = ROOMS[room]["pickpocket"][0]
    lvl, xp, coins, _d = PICKPOCKET[mark]
    PICKPOCKET[mark] = (40, 0, coins, 5)
    p = player(room, 40, shark=1)
    send(p, f"pickpocket {mark} all")
    for _ in range(3000):
        if not p.auto:
            break
        beat(p)
    assert not p.auto and p.hp > 0 and p.location == room and not p.has("shark"), (
        "eats, then stops before dying",
        p.hp,
    )
    # --- paid services do the whole order at once ---
    p = player("sawmill", oak_logs=100, coins=10**6)
    t, o = send(p, "saw oak logs all")
    assert p.count("oak plank") == 100 and not o["auto"], ("sawing is instant and complete", t)
    # --- runecrafting takes an inventory at a time ---
    p = player(
        "air_altar" if "air_altar" in ROOMS else next(r for r in ROOMS if ROOMS[r].get("altar")),
        rune_essence=61,
    )
    xp = p.skills["runecrafting"]
    t, _o = send(p, "craftrune")
    assert p.count("rune essence") == 33 and p.skills["runecrafting"] - xp == 28 * 25, (
        "28 essence, 28 times the XP",
        t,
    )
    send(p, "craftrune")
    send(p, "craftrune")
    assert p.count("rune essence") == 0, "the last few still work"
    # --- tool speed: the best one your level allows; a gem is not a tree ---
    for lvl, tools, want in (
        (1, ["rune_axe"], 600),
        (40, ["bronze_axe", "adamant_axe", "rune_axe"], 400),
        (41, ["bronze_axe", "rune_axe"], 350),
    ):
        p = player("lumbridge_forest", lvl, **{t: 1 for t in tools})
        assert send(p, "chop tree all")[1]["beat"] == want, (f"axe speed at {lvl}", tools)
    p = player(TREE, 99, rune_axe=1)
    p.equipment["weapon"] = "dragon axe"
    assert send(p, "chop magic all")[1]["beat"] == 300, "a wielded axe counts"
    p = player(TREE, 99, dragon_axe=1, chisel=1, uncut_ruby=5)
    assert send(p, "cut ruby all")[1]["beat"] == 400, "cutting gems keeps the normal speed"
    assert "0.35s" in send(player(TREE, rune_axe=1), "examine rune axe")[0], (
        "examine tells the speed"
    )
    # --- the tool shops ---
    p = player("lumbridge_castle", 1, coins=12800)
    send(p, "axes")
    t, o = send(p, "buy rune axe")
    assert p.location == "axe_shop" and p.has("rune axe") and p.coins == 0, (
        "rune axe from Lumbridge",
        t,
    )
    send(p, "out")
    assert p.location == "lumbridge_castle", "and back out"
    p = player("dwarven_mine", 1, coins=31999)
    t, o = send(p, "buy rune pickaxe")
    assert o["failed"] and not p.has("rune pickaxe"), ("rune pickaxe costs 32,000", t)
    for kind in ("axes", "pickaxes"):
        assert all(ITEMS[n]["value"] >= c for n, c in SHOPS[kind].items()), (
            f"no cheaper on the exchange: {kind}"
        )
    # --- terminal: an endless run without a person ends by itself ---
    session.web = False
    p = player(TREE, rune_axe=1)
    with contextlib.redirect_stdout(io.StringIO()):
        dispatch(p, "chop magic all")
    assert p.auto is None and p.count("magic logs") > 500, "no endless loop"

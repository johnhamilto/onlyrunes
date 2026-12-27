"""Collection log: what counts, what is announced, old saves, and the pages."""

import contextlib
import io
import json
import random

import pytest

from onlyrunes.content.karamja.fight_caves import CAVE_WAVES
from onlyrunes.content.karamja.inferno import INFERNO_WAVES
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, QUEST_SPAWNS, ROOMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.victory import on_kill, victory
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.records.collection_log import log_count, log_items, log_loot, log_pages
from onlyrunes.systems.records.defenders import DEFENDER_ORDER
from onlyrunes.systems.saves import deserialize
from onlyrunes.web.api import player_from_json, player_to_json, web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def player(room="lumbridge_castle", level=99):
    p = Player("T")
    p.members, p.location = True, room
    for s in p.skills:
        p.skills[s] = XP_TABLE[level]
    p.hp = p.max_hp
    return p


def run(p, line):
    o = json.loads(web_command(p, line))
    return strip_ansi(o["text"]), o


def quiet(f, *args):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        f(*args)
    return strip_ansi(b.getvalue())


def drop(p, monster, *items):
    """Kill something that drops exactly these."""
    m = new_monster(Player(), monster)
    m["drops"] = [(i, 1, 1, 1.0) for i in items]
    p.combat = None
    return quiet(victory, p, m)


def test_log():
    pages = log_pages()
    places = (
        {m for r in ROOMS.values() for m in r.get("monsters") or []}
        | {m for _r, m, _t in QUEST_SPAWNS}
        | set(CAVE_WAVES)
        | set(INFERNO_WAVES)
    )
    assert not [
        s
        for g in pages.values()
        for s in g["from"]
        if s in MONSTERS and s not in places and s != "verzik vitur"
    ], (
        "every page has a source you can reach",
        [s for g in pages.values() for s in g["from"] if s in MONSTERS and s not in places],
    )
    # --- first, repeat, shared items, pages, dry streak ---
    p = player()
    t = drop(p, "zulrah", "magic fang", "coins")
    assert "COLLECTION LOG: magic fang" in t and "zulrah: 1/3" in t, ("first find is announced", t)
    t = drop(p, "zulrah", "magic fang")
    assert "COLLECTION" not in t and p.loot_log["magic fang"] == 2, (
        "the second is counted quietly",
        t,
    )
    drop(p, "zulrah", "coins")
    drop(p, "zulrah", "coins")
    drop(p, "zulrah", "coins")
    drop(p, "zulrah", "coins")
    t, _o = run(p, "log zulrah")
    assert (
        "magic fang x2" in t
        and "zulrah, kill 1" in t
        and "2 since the last" in t
        and "1 in 33" in t
    ), ("the page: found, missing, dry", t)
    assert "coins" not in p.loot_log, "coins stay out"
    drop(p, "callisto", "dragon pickaxe")
    assert all(
        log_count(p, pages[n]["items"]) == 1 for n in ("callisto", "venenatis", "chaos elemental")
    ), "a shared item fills every page"
    assert log_count(p, log_items()) == 2, "and is one item in the total"
    assert "PAGE COMPLETE: kalphite queen" in drop(p, "kalphite queen", "dragon chainbody"), (
        "a one-item page is complete"
    )
    before = p.loot_log.copy()
    p.add("tanzanite fang")
    assert "tanzanite fang" not in p.log_first and p.loot_log == before, "owning is not finding"
    # --- save, reload, and a save from before the log ---
    q = player_from_json(player_to_json(p))
    assert (q.loot_log, q.log_first, q.log_last) == (p.loot_log, p.log_first, p.log_last), (
        "survives a save"
    )
    old = player("grand_exchange")
    old.kill_log, old.inventory["coins"] = {"zulrah": 9}, 10**8
    old.owned.add("magic fang")
    run(old, "ge buy magic fang")
    assert old.has("magic fang") and not getattr(old, "log_first", None), "buying never counts"
    d = json.loads(player_to_json(old))
    for k in ("loot_log", "log_first", "log_last"):
        del d[k]
    q = deserialize(dict(d))
    assert not q.log_first and "9 kills" in run(q, "log zulrah")[0], "an old save starts empty"
    d.update(
        loot_log={"magic fang": 1, "abyssal whip": 1},
        log_last={},
        log_first={"magic fang": ["", 0], "abyssal whip": ["abyssal demon", 7]},
    )
    q = deserialize(d)
    assert list(q.log_first) == ["abyssal whip"] and "magic fang" not in q.loot_log, (
        "credit for owning is removed, real drops stay"
    )
    # --- a bought defender cannot lock the lower ones out ---
    p = player()
    p.inventory["rune defender"] = 1
    real, random.random = random.random, lambda: 0.0
    quiet(on_kill, p, "cyclops")
    p2 = player()
    p2.log_first = {d: ["cyclops", 1] for d in DEFENDER_ORDER[:-1]}
    random.random = lambda: 0.05
    quiet(on_kill, p2, "cyclops")
    assert not p2.has("dragon defender"), "dragon is rarer than the rest"
    random.random = lambda: 0.0
    quiet(on_kill, p2, "cyclops")
    assert p2.has("dragon defender") and "dragon defender" in p2.log_first, (
        "dragon defender after rune"
    )
    random.random = real
    assert "Nobody sells" in run(player("grand_exchange"), "ge buy dragon defender")[0], (
        "dragon defender is not for sale"
    )
    assert list(p.log_first) == ["bronze defender"], ("bronze comes first", p.log_first)
    # --- an auto-fight still shows it ---
    p = player("zulrah_shrine")
    p.location = next(r for r in ROOMS if "cow" in ROOMS[r].get("monsters", []))
    cow = MONSTERS["cow"]["drops"]
    MONSTERS["cow"]["drops"] = [("magic fang", 1, 1, 1.0)]
    t, o = run(p, "fight cow auto 1")
    MONSTERS["cow"]["drops"] = cow
    assert t.count("COLLECTION LOG: magic fang") == 1, ("auto-fight repeats the news once", t)
    # --- the command tree ---
    p = player()
    for i in sorted(log_items())[:-1]:
        quiet(log_loot, p, i, 1, "zulrah")
    assert "log_full" not in earned_achievements(p), "not complete one short"
    quiet(log_loot, p, sorted(log_items())[-1], 1, "zulrah")
    assert {"log_page", "log_half", "log_full"} <= earned_achievements(p) and "Gilded" in run(
        p, "log"
    )[0], "complete"
    p = player()
    for line, want in (
        ("log", "log bosses"),
        ("clog raids", "theatre of blood"),
        ("log rex", "dagannoth kings"),
        ("log missing", "No page is started"),
        ("log recent", "Nothing yet"),
        ("log magic fang", "not found yet"),
        ("log dragon", "Which one?"),
        ("me", f"0/{len(log_items())} items"),
        ("examine magic fang", "collection log: not found"),
        ("examine zulrah", "log zulrah"),
    ):
        t, o = run(p, line)
        assert want in t and not o["failed"], (line, t)
    assert run(p, "log flarg")[1]["failed"], "unknown page fails"
    for n in pages:
        t, _o = run(p, "log " + n)
        assert f"Log: {n}" in t, (f"page opens: {n}", t)

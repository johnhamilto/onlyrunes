"""The collection log: what counts as a find, how it is told, and its pages."""

from __future__ import annotations

import json

import pytest
from helpers import output, player, rolls, send

from onlyrunes.content.karamja.fight_caves import CAVE_WAVES
from onlyrunes.content.karamja.inferno import INFERNO_WAVES
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, QUEST_SPAWNS, ROOMS
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.victory import on_kill, victory
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.records.collection_log import log_count, log_items, log_loot, log_pages
from onlyrunes.systems.records.defenders import DEFENDER_ORDER
from onlyrunes.systems.saves import deserialize
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")


def _drop(p, monster, *items):
    """Kill something that drops exactly these."""
    m = new_monster(Player(), monster)
    m["drops"] = [(i, 1, 1, 1.0) for i in items]
    p.combat = None
    return output(victory, p, m)


def test_every_page_has_a_source_you_can_reach():
    pages = log_pages()
    places = (
        {m for r in ROOMS.values() for m in r.get("monsters") or []}
        | {m for _r, m, _t in QUEST_SPAWNS}
        | set(CAVE_WAVES)
        | set(INFERNO_WAVES)
    )
    unreachable = {
        source
        for page in pages.values()
        for source in page["from"]
        if source in MONSTERS and source not in places and source != "verzik vitur"
    }
    assert not unreachable, f"every page has a source you can reach: {unreachable}"


def test_the_first_find_is_announced():
    p = player()
    t = _drop(p, "zulrah", "magic fang", "coins")
    assert "COLLECTION LOG: magic fang" in t and "zulrah: 1/3" in t, f"first find is announced: {t}"
    t = _drop(p, "zulrah", "magic fang")
    assert "COLLECTION" not in t and p.loot_log["magic fang"] == 2, (
        f"the second is counted quietly: {t}"
    )


def test_the_page_tells_what_is_missing():
    p = player()
    for _ in range(2):
        _drop(p, "zulrah", "magic fang")
    _drop(p, "zulrah", "coins")
    _drop(p, "zulrah", "coins")
    t, _o = send(p, "log zulrah")
    assert (
        "magic fang x2" in t
        and "zulrah, kill 1" in t
        and "2 since the last" in t
        and "1 in 33" in t
    ), f"the page: found, missing, dry: {t}"
    assert "coins" not in p.loot_log, "coins stay out"


def test_a_shared_item_fills_every_page():
    p, pages = player(), log_pages()
    _drop(p, "zulrah", "magic fang")
    _drop(p, "callisto", "dragon pickaxe")
    assert all(
        log_count(p, pages[n]["items"]) == 1 for n in ("callisto", "venenatis", "chaos elemental")
    ), "a shared item fills every page"
    assert log_count(p, log_items()) == 2, "and is one item in the total"
    assert "PAGE COMPLETE: kalphite queen" in _drop(p, "kalphite queen", "dragon chainbody"), (
        "a one-item page is complete"
    )


def test_owning_is_not_finding():
    p = player()
    before = p.loot_log.copy()
    p.add("tanzanite fang")
    assert "tanzanite fang" not in p.log_first and p.loot_log == before, "owning is not finding"
    old = player("grand_exchange", coins=10**8)
    old.owned.add("magic fang")
    send(old, "ge buy magic fang")
    assert old.has("magic fang") and not old.log_first, "buying never counts"


def test_the_log_is_saved():
    p = player()
    _drop(p, "zulrah", "magic fang", "coins")
    q = player_from_json(player_to_json(p))
    assert (q.loot_log, q.log_first, q.log_last) == (p.loot_log, p.log_first, p.log_last), (
        "survives a save"
    )


def test_a_save_from_before_the_log():
    old = player("grand_exchange", magic_fang=1)
    old.kill_log = {"zulrah": 9}
    old.owned.add("magic fang")
    d = json.loads(player_to_json(old))
    for k in ("loot_log", "log_first", "log_last"):
        del d[k]
    q = deserialize(dict(d))
    assert not q.log_first and "9 kills" in send(q, "log zulrah")[0], "an old save starts empty"
    d.update(
        loot_log={"magic fang": 1, "abyssal whip": 1},
        log_last={},
        log_first={"magic fang": ["", 0], "abyssal whip": ["abyssal demon", 7]},
    )
    q = deserialize(d)
    assert list(q.log_first) == ["abyssal whip"] and "magic fang" not in q.loot_log, (
        "credit for owning is removed, real drops stay"
    )


def test_defenders_are_found_in_order():
    p = player()
    p.inventory["rune defender"] = 1
    with rolls(0.0):
        output(on_kill, p, "cyclops")
        p2 = player()
        p2.log_first = {d: ["cyclops", 1] for d in DEFENDER_ORDER[:-1]}
    with rolls(0.05):
        output(on_kill, p2, "cyclops")
        assert not p2.has("dragon defender"), "dragon is rarer than the rest"
    with rolls(0.0):
        output(on_kill, p2, "cyclops")
        assert p2.has("dragon defender") and "dragon defender" in p2.log_first, (
            "dragon defender after rune"
        )

    assert "Nobody sells" in send(player("grand_exchange"), "ge buy dragon defender")[0], (
        "dragon defender is not for sale"
    )
    assert list(p.log_first) == ["bronze defender"], f"bronze comes first: {p.log_first}"


def test_an_auto_fight_shows_a_find_once(monkeypatch):
    p = player("cow_field")
    monkeypatch.setitem(MONSTERS["cow"], "drops", [("magic fang", 1, 1, 1.0)])
    t, _o = send(p, "fight cow auto 1")
    assert t.count("COLLECTION LOG: magic fang") == 1, f"auto-fight repeats the news once: {t}"


def test_completing_it_is_an_achievement():
    p = player()
    for i in sorted(log_items())[:-1]:
        output(log_loot, p, i, 1, "zulrah")
    assert "log_full" not in earned_achievements(p), "not complete one short"
    output(log_loot, p, sorted(log_items())[-1], 1, "zulrah")
    assert {"log_page", "log_half", "log_full"} <= earned_achievements(p) and "Gilded" in send(
        p, "log"
    )[0], "complete"


@pytest.mark.parametrize(
    ("line", "want"),
    [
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
    ],
)
def test_the_command(line, want):
    t, o = send(player(), line)
    assert want in t and not o["failed"], f"{line}: {t}"


def test_every_page_opens():
    p, pages = player(), log_pages()
    assert send(p, "log flarg")[1]["failed"], "unknown page fails"
    for n in pages:
        t, _o = send(p, "log " + n)
        assert f"Log: {n}" in t, f"page opens: {n}: {t}"

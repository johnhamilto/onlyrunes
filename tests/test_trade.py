"""Buying needs a first one of your own; selling pays 40%; alchemy needs a name."""

import json

import pytest

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.economy.shops import resale
from onlyrunes.systems.records.achievements import ACHIEVEMENTS
from onlyrunes.systems.saves import deserialize
from onlyrunes.web.api import player_from_json, player_to_json, web_autostep, web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def player(room="grand_exchange", level=99, **items):
    p = Player("T")
    p.members, p.location = True, room
    for s in p.skills:
        p.skills[s] = XP_TABLE[level]
    p.hp, p.achievements = p.max_hp, list(ACHIEVEMENTS)
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(web_command(p, line))
    return " ".join(strip_ansi(o["text"]).split()), o


def test_trade():
    p = player(coins=10**6)
    t, o = run(p, "ge buy coal")
    assert o["failed"] and "never had coal" in t and p.coins == 10**6, ("never had it", t)
    p.add("coal")
    p.take("coal")
    run(p, "ge buy coal 5")
    assert p.count("coal") == 5, "then it can be bought"
    p = player_from_json(player_to_json(p))
    assert "coal" in p.owned and "gold ore" not in p.owned, "saved"
    run(p, "ge buy torstol")
    p.add("torstol")
    run(p, "ge buy torstol")
    assert p.count("torstol") == 2, "herbs follow the same rule"
    p.add("dragon defender")
    assert run(p, "ge buy dragon defender")[1]["failed"], "unique rewards never sell"
    d = json.loads(player_to_json(player(steel_bar=1)))
    del d["owned"]
    d["bank"], d["equipment"]["head"] = {"shark": 2}, "slayer helmet"
    d["quests"]["theatre_of_blood"] = "complete"
    q = deserialize(d)
    assert {"steel bar", "shark", "slayer helmet", "scythe of vitur"} <= q.owned, (
        "an old save knows its things"
    )


def test_no_profit_from_going_round_in_circles():
    for i, it in ITEMS.items():
        assert resale(i) <= max(1, it["value"]), f"resale {i}"


def test_alchemy():
    p = player(scythe_of_vitur=1, steel_bar=5, nature_rune=9, fire_rune=50, coins=0)
    for line in (
        "cast high alchemy",
        "alch",
        "cast low alchemy",
        "alch high",
        "alch zzz",
        "high alch coins",
    ):
        before = dict(p.inventory)
        t, o = run(p, line)
        assert p.inventory == before and o["failed"], (f"{line!r} does nothing", t)
    run(p, "cast high alchemy steel bar")
    assert p.coins == int(ITEMS["steel bar"]["value"] * 0.6) and p.count("steel bar") == 4, (
        "60%",
        p.inventory,
    )
    run(p, "low alch steel bar")
    assert p.count("steel bar") == 3 and p.coins == int(ITEMS["steel bar"]["value"] * 0.6) + int(
        ITEMS["steel bar"]["value"] * 0.4
    ), "low is 40%"
    t, o = run(p, "high alch steel bar all")
    while o["auto"]:
        o = json.loads(web_autostep(p))
    assert not p.has("steel bar") and p.has("scythe of vitur") and p.count("nature rune") == 4, (
        "a whole stack, and only that",
        p.inventory,
    )
    p = player(nature_rune=1, fire_rune=5)
    assert run(p, "alch nature rune")[1]["failed"] and p.count("fire rune") == 5, (
        "the last nature rune cannot pay for itself"
    )
    p = player(level=30, steel_bar=1, nature_rune=1, fire_rune=5)
    assert (
        run(p, "alch high steel bar")[1]["failed"] and not run(p, "alch steel bar")[1]["failed"]
    ), "level 30 has low only"

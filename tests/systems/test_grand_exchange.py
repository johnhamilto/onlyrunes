"""The Grand Exchange: buy only what you have owned once; no profit in circles."""

from __future__ import annotations

import json

import pytest
from helpers import kitted, play_out, player, send_flat

from onlyrunes.core.tables import ITEMS
from onlyrunes.systems.economy.shops import resale
from onlyrunes.systems.saves import deserialize
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")


def test_buying_needs_a_first_one_of_your_own():
    p = player("grand_exchange", coins=10**6)
    t, o = send_flat(p, "ge buy coal")
    assert o["failed"] and "never had coal" in t and p.coins == 10**6, f"never had it: {t}"
    p.add("coal")
    p.take("coal")
    send_flat(p, "ge buy coal 5")
    assert p.count("coal") == 5, "then it can be bought"
    p = player_from_json(player_to_json(p))
    assert "coal" in p.owned and "gold ore" not in p.owned, "saved"
    send_flat(p, "ge buy torstol")
    p.add("torstol")
    send_flat(p, "ge buy torstol")
    assert p.count("torstol") == 2, "herbs follow the same rule"
    p.add("dragon defender")
    assert send_flat(p, "ge buy dragon defender")[1]["failed"], "unique rewards never sell"


def test_an_old_save_knows_what_it_owned():
    d = json.loads(player_to_json(player(steel_bar=1)))
    del d["owned"]
    d["bank"], d["equipment"]["head"] = {"shark": 2}, "slayer helmet"
    d["quests"]["theatre_of_blood"] = "complete"
    q = deserialize(d)
    assert {"steel bar", "shark", "slayer helmet", "scythe of vitur"} <= q.owned, (
        "an old save knows its things"
    )


def test_reselling_never_pays():
    for i, it in ITEMS.items():
        assert resale(i) <= max(1, it["value"]), f"resale {i}"


def _bank_seller(**items):
    p = kitted("grand_exchange", **items)
    p.inventory["coins"] = 100
    return p


@pytest.mark.parametrize("cmd", ["ge sell bronze bar all", "ge sell all bronze bar"])
def test_selling_all_of_one_thing(cmd):
    p = _bank_seller(bronze_bar=5000, iron_bar=7)
    coins = p.coins
    play_out(p, cmd)
    assert (
        p.count("bronze bar") == 0
        and p.count("iron bar") == 7
        and p.coins == coins + 5000 * int(ITEMS["bronze bar"]["value"] * 0.4)
    ), cmd


def test_a_vague_all_sells_nothing():
    p = _bank_seller(bronze_bar=50, iron_bar=7)
    before = dict(p.inventory)
    for cmd in (
        "ge sell all",
        "ge sell all bar",
        "ge sell steel bar all",
        "ge sell nonsense all",
        "ge buy bronze bar all",
    ):
        out = play_out(p, cmd)
        assert p.inventory == before, f"{cmd + ' changes nothing'}: {out}"
    play_out(p, "ge sell bronze bar 3")
    assert p.count("bronze bar") == 47, "counts still work"

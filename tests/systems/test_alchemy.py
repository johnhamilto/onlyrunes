"""High and low alchemy: only on a named item, for 60% or 40% of its worth."""

from __future__ import annotations

import json

import pytest
from helpers import player, send_flat

from onlyrunes.core.tables import ITEMS
from onlyrunes.web.api import web_autostep

pytestmark = pytest.mark.usefixtures("in_browser")


def test_it_needs_a_name_and_pays_its_share():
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
        t, o = send_flat(p, line)
        assert p.inventory == before and o["failed"], f"{line!r} does nothing: {t}"
    send_flat(p, "cast high alchemy steel bar")
    assert p.coins == int(ITEMS["steel bar"]["value"] * 0.6) and p.count("steel bar") == 4, (
        f"60%: {p.inventory}"
    )
    send_flat(p, "low alch steel bar")
    assert p.count("steel bar") == 3 and p.coins == int(ITEMS["steel bar"]["value"] * 0.6) + int(
        ITEMS["steel bar"]["value"] * 0.4
    ), "low is 40%"
    t, o = send_flat(p, "high alch steel bar all")
    while o["auto"]:
        o = json.loads(web_autostep(p))
    assert not p.has("steel bar") and p.has("scythe of vitur") and p.count("nature rune") == 4, (
        f"a whole stack, and only that: {p.inventory}"
    )


def test_the_last_nature_rune_cannot_pay_for_itself():
    p = player(nature_rune=1, fire_rune=5)
    assert send_flat(p, "alch nature rune")[1]["failed"] and p.count("fire rune") == 5, (
        "the last nature rune cannot pay for itself"
    )


def test_level_30_has_low_alchemy_only():
    p = player(level=30, steel_bar=1, nature_rune=1, fire_rune=5)
    assert (
        send_flat(p, "alch high steel bar")[1]["failed"]
        and not send_flat(p, "alch steel bar")[1]["failed"]
    ), "level 30 has low only"

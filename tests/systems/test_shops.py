"""Buying from shops."""

from __future__ import annotations

import pytest
from helpers import player, send, send_flat

from onlyrunes.core.tables import ITEMS, SHOPS


def test_the_rune_shop_sells_staves(in_browser):
    p = player("varrock_square", coins=1500)
    send_flat(p, "buy staff of air")
    assert p.has("staff of air") and not p.coins, f"the new shops sell: {p.inventory}"


def test_the_axe_shop_near_lumbridge(in_browser):
    p = player("lumbridge_castle", 1, coins=12800)
    send(p, "axes")
    t, o = send(p, "buy rune axe")
    assert p.location == "axe_shop" and p.has("rune axe") and p.coins == 0, (
        f"rune axe from Lumbridge: {t}"
    )
    send(p, "out")
    assert p.location == "lumbridge_castle", "and back out"


def test_a_rune_pickaxe_costs_32000(in_browser):
    p = player("dwarven_mine", 1, coins=31999)
    t, o = send(p, "buy rune pickaxe")
    assert o["failed"] and not p.has("rune pickaxe"), f"rune pickaxe costs 32,000: {t}"


def test_tools_are_no_cheaper_on_the_exchange():
    for kind in ("axes", "pickaxes"):
        assert all(ITEMS[n]["value"] >= c for n, c in SHOPS[kind].items()), (
            f"no cheaper on the exchange: {kind}"
        )


@pytest.mark.parametrize("line", ["buy rune axe 0", "sell bread 0", "ge buy coal 0"])
def test_none_of_something_is_refused(line, in_browser):
    p = player("axe_shop" if "axe" in line or "sell" in line else "grand_exchange", 99, coal=1)
    p.take("coal")
    before = (dict(p.inventory), set(p.owned))
    text, reply = send(p, line)
    assert "How many" in text or "don't have" in text, text
    assert (p.inventory, p.owned) == before, "a purchase of none must not unlock the item"

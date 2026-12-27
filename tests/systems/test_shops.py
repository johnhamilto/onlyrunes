"""Buying from shops."""

from __future__ import annotations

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

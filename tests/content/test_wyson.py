"""Wyson the gardener: mole parts for nests with seeds in them."""

from __future__ import annotations

import random

from helpers import player, send

from onlyrunes.content.asgarnia.wyson import WYSON_NEST


def test_wyson_trades_mole_parts_for_nests(in_browser):
    random.seed(1)
    p = player("falador_park", mole_claw=2, mole_skin=3)
    send(p, "wyson 4")
    assert p.count("mole claw") + p.count("mole skin") == 1, "trades as many as asked"
    send(p, "wyson all")
    assert not p.has("mole skin") and set(p.inventory) <= set(WYSON_NEST) | {"bird's nest"}, (
        "and the rest, for seeds"
    )
    assert p.count("bird's nest") == 5, "one empty nest per part"
    assert send(p, "wyson all")[1]["failed"], "nothing left fails"
    assert send(p, "ge buy torstol seed")[1]["failed"], "a seed can be bought only after the first"

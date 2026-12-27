"""Doing something many times with one command, and why it stops."""

from __future__ import annotations

import random

from helpers import do, kitted

from onlyrunes.core.player import Player
from onlyrunes.core.tables import BATCHABLE, ITEMS, ROOMS


def _copper_room():
    return next(name for name, room in ROOMS.items() if "copper" in room.get("rocks", []))


def test_mining_five_and_mining_all():
    p = kitted(_copper_room(), 60)
    random.seed(22)
    c0 = p.count("copper ore")
    out = do(p, "mine copper 5")
    assert p.count("copper ore") - c0 >= 2, f"batch mines up to 5: {out}"
    assert out.count("+") >= 1 and "xp" in out.lower(), f"batch prints one summary: {out[-200:]}"

    # 'all' caps at 28
    out = do(p, "mine copper all")
    assert "xp" in out.lower() or "chip" in out, f"'all' runs without error: {out[-150:]}"


def test_a_missing_tool_stops_it():
    p2 = Player("Toolless")
    for it in list(p2.inventory):
        if ITEMS.get(it, {}).get("tool") == "pickaxe":
            p2.take(it, p2.count(it))
    p2.location = _copper_room()
    out = do(p2, "mine copper 5")
    assert "pickaxe" in out, f"no pickaxe stops the batch with the reason: {out}"


def test_the_classic_skills_can_be_repeated():
    assert {"chop", "mine", "fish", "cook", "bury", "worship"} <= BATCHABLE, (
        "batchable verbs registered"
    )

"""Marks of grace from agility laps, and the graceful outfit they buy."""

from __future__ import annotations

from helpers import player, rolls, send_flat

from onlyrunes.systems.world.energy import GRACE, graceful


def test_marks_buy_the_outfit(in_browser):
    p = player("draynor_village")
    p.lap = ("draynor_village", 6)
    with rolls(0.0):
        send_flat(p, "agility")
    assert p.count("mark of grace") == 1, f"a mark for a lap: {p.inventory}"
    with rolls(0.0):
        send_flat(p, "agility")
    assert p.count("mark of grace") == 1, "not for an obstacle"
    p.location, p.inventory["mark of grace"] = "burthorpe", 259
    for s in GRACE:
        send_flat(p, "grace " + s)
    assert p.count("graceful hood") == 1 and not p.has("graceful cape"), (
        f"one mark short of the set: {p.inventory}"
    )
    p.add("graceful cape")
    send_flat(p, "equip graceful")
    assert abs(graceful(p) - 0.30) < 1e-9 and not p.has("graceful hood"), (
        f"the full set: {p.equipment}"
    )

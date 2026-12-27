"""Port Phasmatys and its Ectofuntus, where bones are worth more prayer."""

from __future__ import annotations

from helpers import champion, do, output

from onlyrunes.content.morytania.canifis import cmd_worship
from onlyrunes.core.tables import BATCHABLE, ITEMS, REGIONS, ROOMS, TRAVEL_HUBS
from onlyrunes.core.term import XP_RATE


def test_morytania_is_on_the_map():
    for rm in (
        "port_phasmatys",
        "fenkenstrain_castle",
        "mos_le_harmless",
        "harmless_caves",
        "slepe",
        "nightmare_arena",
    ):
        assert rm in ROOMS, f"room {rm} exists"
        assert REGIONS.get(rm) == "Morytania", f"{rm} in Morytania"
    assert (
        ROOMS["canifis"]["exits"].get("east") == "port_phasmatys"
        and ROOMS["canifis"]["exits"].get("north") == "fenkenstrain_castle"
    ), "canifis roads"
    assert TRAVEL_HUBS.get("phasmatys") == "port_phasmatys", "phasmatys hub"


def test_worship():
    pe = champion()
    pe.location = "lumbridge_castle"
    out = output(cmd_worship, pe, "")
    assert "Phasmatys" in out, f"no ectofuntus outside phasmatys: {out}"
    pe.location = "port_phasmatys"
    pe.add("dragon bones", 5)
    xp0 = pe.skills["prayer"]
    out = output(cmd_worship, pe, "dragon bones")
    gained = pe.skills["prayer"] - xp0
    bury_xp = ITEMS["dragon bones"]["bury"][1] * XP_RATE
    assert (
        gained == int(bury_xp * 2.5)
        or gained == int(ITEMS["dragon bones"]["bury"][1] * 2.5) * XP_RATE
    ), f"worship beats burial 2.5x: gained={gained} bury={bury_xp}"
    assert pe.count("dragon bones") == 4, "one bone consumed"
    out = do(pe, "worship all")
    assert pe.count("dragon bones") == 0, f"worship batches: {out}"
    assert "worship" in BATCHABLE, "worship is batchable"

"""Nex: forty kills in the Ancient Prison open her door; she fights in four phases."""

from __future__ import annotations

import random

from helpers import do, flat, kill, settle, swordsman

from onlyrunes.core.tables import MONSTERS
from onlyrunes.systems.records.achievements import check_achievements


def test_forty_kills_open_the_frozen_door():
    p = swordsman("scythe of vitur", "slash")
    p.location = "gwd_entrance"
    out = do(p, "go prison")
    assert p.location == "ancient_prison", f"the ancient prison opens off the GWD: {out[:120]}"
    settle(p)
    out = do(p, "go frozen door")
    assert p.location == "ancient_prison" and "40" in flat(out), (
        f"Nex's door sealed under 40 kills: {flat(out)[:160]}"
    )
    for _ in range(40):
        kill(p, "spiritual warrior")
        p.combat = None
    kc = p.gwd_kc.get("ancient", 0)
    assert kc >= 40, f"Ancient kills feed the door count: kc={kc}"

    # now the door opens (it consumes the count, like GWD god doors)
    out = do(p, "go frozen door")
    assert p.location == "nex_lair", f"40 kills open the frozen door: {out[:120]}"


def test_the_fight():
    p = swordsman("scythe of vitur", "slash")
    p.location = "nex_lair"
    random.seed(6)  # her shadows drain stats without end: a slow start cannot be won
    phases_seen = set()
    do(p, "fight nex")
    n = 0
    while p.combat is not None and n < 400:
        p.hp = p.max_hp
        p.prayer_points = p.prayer_max()  # keep protecting so we survive
        out = do(p, "attack")
        for ph in ("SMOKE", "SHADOW", "BLOOD", "ICE"):
            if ph in out:
                phases_seen.add(ph)
        n += 1
    assert "nex" in p.bosses, "Nex is slain"
    assert len(phases_seen) >= 3, f"Nex cycled multiple phases: {phases_seen}"
    check_achievements(p)
    assert "deaths_end" in p.achievements, "Death's End achievement"
    assert any(row[0].startswith("torva") for row in MONSTERS["nex"]["drops"]), (
        "Nex drops the Torva armoury"
    )

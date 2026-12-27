"""Unlocks bought with slayer points, and which dragons breathe fire."""

from __future__ import annotations

from onlyrunes.core.tables import MONSTERS
from onlyrunes.systems.combat.boss_access import SLAYER_UNLOCKS
from onlyrunes.systems.skills.slayer import SLAYER_REWARDS

SLAYER_REWARDS.update(SLAYER_UNLOCKS)
# The dragon-hunter weapons promise a bonus against anything draconic; these
# older dragons were missing the flag that grants it.
for _d in (
    "green dragon",
    "red dragon",
    "bronze dragon",
    "iron dragon",
    "steel dragon",
    "king black dragon",
    "elvarg",
):
    MONSTERS[_d]["dragon"] = True
for _name, _dragon in MONSTERS.items():
    if _dragon.get("dragonfire") or _name in ("king black dragon", "elvarg", "galvek", "vorkath"):
        _dragon["fiery"] = True  # antifire helps against it
        _dragon["drops"].append(("dragon scale dust", 1, 3, 1.0))

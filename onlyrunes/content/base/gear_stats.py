"""Puts the bonuses in gear_bonuses.py and the levels in monster_stats.py into the tables."""

from __future__ import annotations

from onlyrunes.content.base.gear_bonuses import GEAR_BONUSES
from onlyrunes.content.base.monster_stats import MONSTER_STATS
from onlyrunes.core.tables import ITEMS, MONSTERS


def _apply_gear_bonuses() -> None:
    """Replace simplified item bonuses with real OSRS per-type bonuses."""
    for name, b in GEAR_BONUSES.items():
        it = ITEMS.get(name)
        if not it or not it.get("equip"):
            continue
        eq = it["equip"]
        for old in ("att", "def", "ranged", "magic"):
            eq.pop(old, None)
        eq.update(b)


def _apply_monster_stats() -> None:
    """Give monsters real OSRS levels, max hits and per-type defences."""
    for name, s in MONSTER_STATS.items():
        m = MONSTERS.get(name)
        if not m:
            continue
        m["hp"] = s["hp"]
        m["attack"] = s["att"]
        m["defence"] = s["def"]
        m["max_hit"] = s["maxhit"]
        m["level"] = s.get("cb")
        m["abonus"] = s.get("abonus", 0)
        m["atktype"] = s.get("atktype") or ["crush"]
        m["weakness"] = s.get("weak", "crush")
        m["dbonus"] = {
            "stab": s["dstab"],
            "slash": s["dslash"],
            "crush": s["dcrush"],
            "magic": s["dmagic"],
            "ranged": s["drange"],
        }


_apply_gear_bonuses()
_apply_monster_stats()

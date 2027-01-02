"""Equipment slots, attack types, ammunition, and how good a weapon is."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.tables import ITEMS

EQUIP_SLOTS = [
    "weapon",
    "shield",
    "head",
    "body",
    "legs",
    "ammo",
    "cape",
    "amulet",
    "gloves",
    "boots",
    "ring",
]
# Real OSRS equipment bonuses (from gear_osrs_full.csv) and monster stats
# (from the OSRS monster data), applied to the ITEMS / MONSTERS tables so
# combat uses stab / slash / crush / magic / ranged like the real game.
# Attack keys: astab aslash acrush amagic arange | str rstr mdmg | prayer
# Defence keys: dstab dslash dcrush dmagic drange
ATK_TYPES = ["stab", "slash", "crush", "magic", "ranged"]
AKEY = {
    "stab": "astab",
    "slash": "aslash",
    "crush": "acrush",
    "magic": "amagic",
    "ranged": "arange",
}
DKEY = {
    "stab": "dstab",
    "slash": "dslash",
    "crush": "dcrush",
    "magic": "dmagic",
    "ranged": "drange",
}
# --- ammunition: what each launcher fires, and the level it takes -----------
# As in Old School RuneScape, arrows go in bows and bolts in crossbows, and a
# launcher only takes ammo up to its own level.
AMMO = {
    "bronze arrow": ("arrow", 1),
    "iron arrow": ("arrow", 1),
    "steel arrow": ("arrow", 5),
    "mithril arrow": ("arrow", 20),
    "adamant arrow": ("arrow", 30),
    "rune arrow": ("arrow", 40),
    "adamant bolts": ("bolt", 46),
    "runite bolts": ("bolt", 61),
    "dragon bolts": ("bolt", 64),
    "kebbit bolts": ("kebbit", 50),
    "sunlight antler bolts": ("antler", 66),
    "moonlight antler bolts": ("antler", 66),
}


def equip_stats(item: str | None) -> dict[str, Any]:
    """What wearing this item gives and takes; empty for no item, or one you cannot wear."""
    return ITEMS.get(item or "", {}).get("equip") or {}


def launcher(weapon: str | None) -> str | None:
    """'arrow', 'bolt', a kind of its own, 'self' (needs no ammo), or None for other weapons."""
    eq = equip_stats(weapon)
    if not weapon or "arange" not in eq or eq.get("slot") != "weapon":
        return None
    if eq.get("self_ammo") or eq.get("thrown"):
        return "self"
    kind: str = eq.get("fires") or ("bolt" if "crossbow" in weapon else "arrow")
    return kind


def ammo_fits(weapon: str | None, ammo: str | None) -> bool:
    if ammo not in AMMO:
        return False
    kind, level = AMMO[ammo]
    return launcher(weapon) == kind and equip_stats(weapon).get("req", {}).get("ranged", 1) >= level


def ammo_need(weapon: str) -> str:
    names = [a for a in AMMO if ammo_fits(weapon, a)]
    return "It fires " + ", ".join(a if a.endswith("s") else a + "s" for a in names) + "."


def ranged_value(weapon: str, ammo: str | None) -> int:
    """How good a launcher is with this ammo: accuracy times strength."""
    eq = ITEMS[weapon]["equip"]
    rstr: int = eq.get("rstr", 0) + (ITEMS[ammo]["equip"]["rstr"] if ammo else 0)
    accuracy: int = eq["arange"]
    return (accuracy + 64) * (rstr + 64)


def best_attack_type(item: str) -> str:
    """The melee attack type (stab/slash/crush) a weapon hits best with."""
    eq = equip_stats(item)
    vals: dict[str, int] = {t: eq.get(AKEY[t], 0) for t in ("stab", "slash", "crush")}
    return max(vals, key=lambda t: vals[t]) if any(v > 0 for v in vals.values()) else "slash"

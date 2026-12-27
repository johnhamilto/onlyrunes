"""Player."""

from __future__ import annotations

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
}


def launcher(weapon):
    """'arrow', 'bolt', 'self' (needs no ammo), or None for other weapons."""
    eq = ITEMS.get(weapon or "", {}).get("equip", {})
    if "arange" not in eq or eq.get("slot") != "weapon":
        return None
    return "self" if eq.get("self_ammo") else "bolt" if "crossbow" in weapon else "arrow"


def ammo_fits(weapon, ammo):
    kind, level = AMMO.get(ammo, (None, 0))
    return (
        kind is not None
        and launcher(weapon) == kind
        and ITEMS[weapon]["equip"].get("req", {}).get("ranged", 1) >= level
    )


def ammo_need(weapon):
    names = [a for a in AMMO if ammo_fits(weapon, a)]
    return "It fires " + ", ".join(a if a.endswith("s") else a + "s" for a in names) + "."


def best_ammo(p, weapon):
    """The strongest ammo carried (or worn) that this weapon can fire."""
    have = [
        a
        for a in AMMO
        if ammo_fits(weapon, a)
        and (p.has(a) or p.equipment.get("ammo") == a)
        and p.lvl("ranged") >= ITEMS[a]["equip"].get("req", {}).get("ranged", 1)
    ]
    return max(have, key=lambda a: ITEMS[a]["equip"]["rstr"], default=None)


def ranged_value(weapon, ammo):
    """How good a launcher is with this ammo: accuracy times strength."""
    eq = ITEMS[weapon]["equip"]
    rstr = eq.get("rstr", 0) + (ITEMS[ammo]["equip"]["rstr"] if ammo else 0)
    return (eq["arange"] + 64) * (rstr + 64)


def best_attack_type(item):
    """The melee attack type (stab/slash/crush) a weapon hits best with."""
    eq = ITEMS.get(item, {}).get("equip", {})
    vals = {t: eq.get(AKEY[t], 0) for t in ("stab", "slash", "crush")}
    return max(vals, key=vals.get) if any(v > 0 for v in vals.values()) else "slash"

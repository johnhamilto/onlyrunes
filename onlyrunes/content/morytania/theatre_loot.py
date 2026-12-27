"""What the Theatre of Blood gives: the scythe of vitur, justiciar faceguard and avernic defender."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, add_item

# --- the scythe & vampyric arsenal -------------------------------------------------
add_item(
    "scythe of vitur",
    15_000_000,
    members=True,
    equip={
        "slot": "weapon",
        "astab": 30,
        "aslash": 110,
        "acrush": 70,
        "str": 105,
        "two_handed": True,
        "req": {"attack": 80, "strength": 80},
    },
)
EFFECT_NOTES["scythe of vitur"] = (
    "a vampyre matriarch's scythe — it reaps in a wide arc, the deadliest slash ever forged"
)
add_item(
    "justiciar faceguard",
    5_000_000,
    members=True,
    equip={
        "slot": "head",
        "dstab": 65,
        "dslash": 68,
        "dcrush": 71,
        "dmagic": 5,
        "drange": 70,
        "req": {"defence": 75},
    },
)
EFFECT_NOTES["justiciar faceguard"] = (
    "saradomin justiciar plate, recovered from the Theatre — a wall of defence"
)
add_item(
    "avernic defender",
    4_000_000,
    members=True,
    equip={
        "slot": "shield",
        "astab": 30,
        "aslash": 30,
        "acrush": 30,
        "str": 8,
        "dstab": 65,
        "dslash": 68,
        "dcrush": 71,
        "req": {"defence": 70},
    },
)
EFFECT_NOTES["avernic defender"] = (
    "the finest defender in Gielinor — offhand offence and defence both"
)

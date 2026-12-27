"""What Zulrah drops: the toxic weapons and the serpentine helm."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, add_item
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES

# --- the toxic arsenal --------------------------------------------------------
add_item("tanzanite fang", 800000, members=True)
add_item("magic fang", 800000, members=True)
add_item("serpentine visage", 800000, members=True)
add_item(
    "toxic blowpipe",
    2500000,
    members=True,
    equip={"slot": "weapon", "arange": 60, "rstr": 40, "self_ammo": True, "req": {"ranged": 75}},
)
EFFECT_NOTES["toxic blowpipe"] = "chews its own scales for darts — ranged with no ammo needed"
add_item(
    "serpentine helm",
    1800000,
    members=True,
    equip={
        "slot": "head",
        "dstab": 30,
        "dslash": 32,
        "dcrush": 34,
        "dmagic": 10,
        "drange": 30,
        "str": 3,
        "req": {"defence": 75},
    },
)
EFFECT_NOTES["serpentine helm"] = "venom cannot touch you while it watches from your brow"
add_item(
    "trident of the swamp",
    3000000,
    members=True,
    equip={"slot": "weapon", "amagic": 28, "dmagic": 3, "powered": 25, "req": {"magic": 78}},
)
EFFECT_NOTES["trident of the swamp"] = "the sea trident, envenomed — runeless magic, max 25"
CRAFT_RECIPES.update(
    {
        "toxic blowpipe": ("tanzanite fang", 1, 73, 500),
        "serpentine helm": ("serpentine visage", 1, 52, 400),
    }
)

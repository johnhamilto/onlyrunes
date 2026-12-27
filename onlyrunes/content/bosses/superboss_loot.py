"""What the slayer superbosses drop: tridents, boots, abyssal weapons, granite."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, add_item
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES

# Five lairs open only to master slayers: the Kraken off the Fishing
# Guild's cove (87), Cerberus beneath Taverley (91), the Thermonuclear
# smoke devil under Pollnivneach (93), the Abyssal Sire through a rift in
# the Slayer Tower (85) — and Dusk & Dawn on the tower's roof (75).

# --- spoils -----------------------------------------------------------------
add_item(
    "trident of the seas",
    1200000,
    members=True,
    equip={"slot": "weapon", "amagic": 25, "dmagic": 3, "powered": 22, "req": {"magic": 75}},
)
EFFECT_NOTES["trident of the seas"] = (
    "a powered staff — casts its own magic, no runes needed (max 22, raised by magic-damage gear)"
)
add_item(
    "occult necklace",
    800000,
    members=True,
    equip={"slot": "amulet", "amagic": 12, "mdmg": 10, "req": {"magic": 70}},
)
EFFECT_NOTES["occult necklace"] = "+10% magic damage — the mage's neck"
add_item(
    "smoke battlestaff",
    300000,
    members=True,
    equip={"slot": "weapon", "amagic": 15, "dmagic": 3, "mdmg": 5, "req": {"magic": 60}},
)
add_item("primordial crystal", 300000, members=True)
add_item("pegasian crystal", 300000, members=True)
add_item("eternal crystal", 300000, members=True)
add_item(
    "primordial boots",
    900000,
    members=True,
    equip={
        "slot": "boots",
        "str": 5,
        "dstab": 12,
        "dslash": 12,
        "dcrush": 12,
        "req": {"defence": 75},
    },
)
add_item(
    "pegasian boots",
    800000,
    members=True,
    equip={
        "slot": "boots",
        "arange": 12,
        "drange": 12,
        "dstab": 5,
        "dslash": 5,
        "req": {"ranged": 75, "defence": 75},
    },
)
add_item(
    "eternal boots",
    700000,
    members=True,
    equip={
        "slot": "boots",
        "amagic": 8,
        "dmagic": 8,
        "dstab": 5,
        "dslash": 5,
        "req": {"magic": 75, "defence": 75},
    },
)
CRAFT_RECIPES.update(
    {
        "primordial boots": ("primordial crystal", 1, 60, 200),
        "pegasian boots": ("pegasian crystal", 1, 60, 200),
        "eternal boots": ("eternal crystal", 1, 60, 200),
    }
)
add_item(
    "abyssal dagger",
    1500000,
    members=True,
    equip={"slot": "weapon", "astab": 75, "aslash": 40, "str": 75, "req": {"attack": 70}},
)
add_item(
    "abyssal bludgeon",
    2000000,
    members=True,
    equip={"slot": "weapon", "acrush": 102, "str": 85, "req": {"strength": 70, "attack": 70}},
)
EFFECT_NOTES["abyssal bludgeon"] = "two hands of pure crush — the carapace-cracker"
add_item(
    "granite gloves",
    120000,
    members=True,
    equip={
        "slot": "gloves",
        "str": 2,
        "dstab": 8,
        "dslash": 8,
        "dcrush": 8,
        "req": {"defence": 50},
    },
)
add_item(
    "granite ring", 150000, members=True, equip={"slot": "ring", "str": 2, "dcrush": 8, "dstab": 4}
)
add_item(
    "granite hammer",
    400000,
    members=True,
    equip={"slot": "weapon", "acrush": 57, "str": 56, "req": {"attack": 50, "strength": 50}},
)

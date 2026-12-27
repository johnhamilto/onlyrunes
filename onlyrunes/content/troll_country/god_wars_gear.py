"""What the four generals drop: Bandos and Armadyl armour, the spear, the sword, godsword parts."""

from __future__ import annotations

from onlyrunes.core.tables import add_item

# --- god gear ----------------------------------------------------------------------
add_item(
    "bandos chestplate",
    2500000,
    members=True,
    equip={
        "dstab": 92,
        "dslash": 90,
        "dcrush": 88,
        "dmagic": -5,
        "drange": 92,
        "str": 4,
        "slot": "body",
        "req": {"defence": 65},
    },
)
add_item(
    "bandos tassets",
    2000000,
    members=True,
    equip={
        "dstab": 85,
        "dslash": 82,
        "dcrush": 80,
        "dmagic": -5,
        "drange": 85,
        "str": 2,
        "slot": "legs",
        "req": {"defence": 65},
    },
)
add_item(
    "armadyl chestplate",
    2500000,
    members=True,
    equip={
        "arange": 33,
        "dstab": 55,
        "dslash": 55,
        "dcrush": 55,
        "dmagic": 50,
        "drange": 90,
        "slot": "body",
        "req": {"ranged": 70},
    },
)
add_item(
    "armadyl chainskirt",
    2000000,
    members=True,
    equip={
        "arange": 20,
        "dstab": 50,
        "dslash": 50,
        "dcrush": 50,
        "dmagic": 45,
        "drange": 85,
        "slot": "legs",
        "req": {"ranged": 70},
    },
)
add_item(
    "zamorakian spear",
    2000000,
    members=True,
    equip={
        "astab": 85,
        "aslash": 65,
        "acrush": 65,
        "str": 75,
        "prayer": 2,
        "slot": "weapon",
        "req": {"attack": 70},
    },
)
add_item(
    "saradomin sword",
    1200000,
    members=True,
    equip={
        "aslash": 82,
        "acrush": 60,
        "str": 82,
        "prayer": 1,
        "slot": "weapon",
        "req": {"attack": 70},
    },
)
add_item("godsword shard", 100000, members=True)
add_item("godsword blade", 350000, members=True)
for _h in ("bandos hilt", "armadyl hilt", "zamorak hilt", "saradomin hilt"):
    add_item(_h, 500000, members=True)

"""The Fremennik Province's items, ordinary creatures and shop, and the wave spells."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, SHOPS, SPELLS, add_item, add_mob
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS

# Rellekka lies north of Seers' Village. The Fremennik Trials earn you a
# Fremennik name and the sail to Waterbirth Island, where the Dagannoth
# Kings circle beneath the rock — a tribrid trio: magic fells Rex, arrows
# fell Prime, steel fells Supreme. Their rings have no equal.

# --- items -----------------------------------------------------------------
add_item("lyre", 40, members=True)
add_item("yak-hide", 60, members=True)
add_item("dagannoth bones", 110, bury=("prayer", 62), members=True)
add_item(
    "helm of neitiznot",
    55000,
    members=True,
    equip={
        "slot": "head",
        "dstab": 31,
        "dslash": 29,
        "dcrush": 34,
        "dmagic": 3,
        "drange": 30,
        "str": 3,
        "prayer": 3,
        "quest": "fremennik_trials",
    },
)
add_item(
    "berserker ring",
    45000,
    members=True,
    equip={"slot": "ring", "str": 4, "dstab": 4, "dslash": 4, "dcrush": 4},
)
add_item("warrior ring", 30000, members=True, equip={"slot": "ring", "aslash": 4, "dslash": 4})
add_item("archers ring", 42000, members=True, equip={"slot": "ring", "arange": 4, "drange": 4})
add_item("seers ring", 38000, members=True, equip={"slot": "ring", "amagic": 6, "dmagic": 6})
add_item(
    "dragon axe",
    61000,
    members=True,
    tool="axe",
    tier=7,
    equip={"slot": "weapon", "aslash": 38, "acrush": 32, "str": 42, "req": {"woodcutting": 61}},
)
EFFECT_NOTES["dragon axe"] = (
    "the finest axe in Gielinor — its edge counts as +3 woodcutting levels while you chop"
)
EFFECT_NOTES["helm of neitiznot"] = (
    "the Jarl's gift: a berserker helm without the drawbacks, blessed for prayer"
)
SHOPS["neitiznot"] = {"helm of neitiznot": 55000, "harpoon": 5, "lobster pot": 20}
# --- creatures ---------------------------------------------------------------
add_mob(
    "rock crab",
    {
        "abonus": 0,
        "atktype": ["crush"],
        "att": 5,
        "cb": 13,
        "dstab": 8,
        "dslash": 8,
        "dcrush": 8,
        "dmagic": 0,
        "drange": 8,
        "def": 5,
        "hp": 50,
        "maxhit": 1,
        "str": 10,
        "weak": "crush",
    },
    [("coins", 1, 12, 0.3), ("raw tuna", 1, 1, 0.1)],
    members=True,
    rank="easy",
)
add_mob(
    "yak",
    {
        "abonus": 0,
        "atktype": ["crush"],
        "att": 10,
        "cb": 22,
        "dstab": 5,
        "dslash": 5,
        "dcrush": 5,
        "dmagic": 0,
        "drange": 5,
        "def": 10,
        "hp": 50,
        "maxhit": 2,
        "str": 15,
        "weak": "stab",
    },
    [("yak-hide", 1, 1, 1.0), ("bones", 1, 1, 1.0)],
    members=True,
    rank="easy",
)
add_mob(
    "dagannoth",
    {
        "abonus": 30,
        "atktype": ["ranged"],
        "att": 80,
        "cb": 90,
        "dstab": 60,
        "dslash": 60,
        "dcrush": 60,
        "dmagic": 30,
        "drange": 60,
        "def": 70,
        "hp": 70,
        "maxhit": 9,
        "str": 80,
        "weak": "magic",
    },
    [
        ("bones", 1, 1, 1.0),
        ("coins", 40, 220, 0.8),
        ("blood rune", 2, 6, 0.15),
        ("grimy ranarr", 1, 1, 0.05),
        ("steel arrow", 5, 20, 0.3),
    ],
    members=True,
    rank="elite",
)
add_mob(
    "the draugen",
    {
        "abonus": 20,
        "atktype": ["magic"],
        "att": 60,
        "cb": 69,
        "dstab": 30,
        "dslash": 30,
        "dcrush": 20,
        "dmagic": 40,
        "drange": 30,
        "def": 50,
        "hp": 60,
        "maxhit": 7,
        "str": 60,
        "weak": "crush",
    },
    [("coins", 200, 500, 1.0)],
    members=True,
    rank="hard",
)
DURADEL_TARGETS.append("dagannoth")
# --- wave spells (magic's missing top end — Rex demands a real spellbook) ----
add_item("blood rune", 400, members=True)
SHOPS["rune"]["blood rune"] = 450
SPELLS.update(
    {
        "wind wave": {
            "type": "combat",
            "max": 17,
            "lvl": 62,
            "xp": 36,
            "runes": {"air rune": 5, "blood rune": 1},
        },
        "water wave": {
            "type": "combat",
            "max": 18,
            "lvl": 65,
            "xp": 37.5,
            "runes": {"water rune": 7, "air rune": 5, "blood rune": 1},
        },
        "earth wave": {
            "type": "combat",
            "max": 19,
            "lvl": 70,
            "xp": 40,
            "runes": {"earth rune": 7, "air rune": 5, "blood rune": 1},
        },
        "fire wave": {
            "type": "combat",
            "max": 20,
            "lvl": 75,
            "xp": 42.5,
            "runes": {"fire rune": 7, "air rune": 5, "blood rune": 1},
        },
    }
)

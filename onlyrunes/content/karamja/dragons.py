"""The red and metal dragons of Brimhaven Dungeon."""

from __future__ import annotations

from onlyrunes.core.tables import MONSTERS, add_mob
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS

_DRAGON_KIN = {
    "red dragon": (
        {
            "abonus": 30,
            "atktype": ["slash"],
            "att": 90,
            "cb": 152,
            "dstab": 50,
            "dslash": 50,
            "dcrush": 50,
            "dmagic": 60,
            "drange": 55,
            "def": 90,
            "hp": 140,
            "maxhit": 13,
            "str": 95,
            "weak": "stab",
        },
        [
            ("dragon bones", 1, 1, 1.0),
            ("red dragonhide", 2, 3, 1.0),
            ("coins", 100, 500, 0.8),
            ("fire rune", 10, 30, 0.4),
        ],
    ),
    "bronze dragon": (
        {
            "abonus": 35,
            "atktype": ["slash"],
            "att": 100,
            "cb": 131,
            "dstab": 70,
            "dslash": 70,
            "dcrush": 60,
            "dmagic": 30,
            "drange": 80,
            "def": 100,
            "hp": 122,
            "maxhit": 13,
            "str": 100,
            "weak": "magic",
        },
        [
            ("dragon bones", 1, 1, 1.0),
            ("bronze bar", 2, 4, 1.0),
            ("coins", 200, 800, 0.8),
            ("adamantite ore", 1, 2, 0.2),
        ],
    ),
    "iron dragon": (
        {
            "abonus": 40,
            "atktype": ["slash"],
            "att": 120,
            "cb": 189,
            "dstab": 85,
            "dslash": 85,
            "dcrush": 70,
            "dmagic": 35,
            "drange": 95,
            "def": 110,
            "hp": 165,
            "maxhit": 15,
            "str": 120,
            "weak": "magic",
        },
        [
            ("dragon bones", 1, 1, 1.0),
            ("iron bar", 3, 5, 1.0),
            ("coins", 300, 1200, 0.9),
            ("dragon med helm", 1, 1, 0.015),
        ],
    ),
    "steel dragon": (
        {
            "abonus": 45,
            "atktype": ["slash"],
            "att": 140,
            "cb": 246,
            "dstab": 100,
            "dslash": 100,
            "dcrush": 80,
            "dmagic": 40,
            "drange": 110,
            "def": 120,
            "hp": 190,
            "maxhit": 17,
            "str": 140,
            "weak": "magic",
        },
        [
            ("dragon bones", 1, 1, 1.0),
            ("steel bar", 3, 6, 1.0),
            ("coins", 500, 2000, 1.0),
            ("dragon platelegs", 1, 1, 0.012),
            ("dragon dagger", 1, 1, 0.02),
        ],
    ),
}
for _dk, (_st, _drops) in _DRAGON_KIN.items():
    add_mob(_dk, _st, _drops, members=True, rank="elite")
    MONSTERS[_dk]["dragonfire"] = True
DURADEL_TARGETS.extend(["fire giant", "steel dragon"])

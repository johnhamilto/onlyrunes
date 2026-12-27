"""The God Wars: the followers of four gods, and their generals Graardor, Kree'arra, K'ril and Zilyana."""

from __future__ import annotations

import random

from onlyrunes.content.art.god_wars import GOD_ART
from onlyrunes.content.bosses.common import add_boss, drains, frames, hp_bar, moveset
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, Monster, add_mob
from onlyrunes.core.term import say
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.status import end_monster_turn

# A frozen chasm in the deep Wilderness. Slay a god's followers for kill
# count (10 opens their general's door — and is consumed). Each general
# fights differently; all drop godsword shards, rarely their hilt. Smith 3
# shards into a blade (smithing 80), then 'smith <god> godsword'.
GWD_FOLLOWERS = {
    "spiritual warrior": "bandos",
    "aviansie": "armadyl",
    "bloodveld": "zamorak",
    "knight of saradomin": "saradomin",
}
add_mob(
    "spiritual warrior",
    {
        "abonus": 15,
        "atktype": ["slash"],
        "att": 80,
        "cb": 115,
        "dstab": 40,
        "dslash": 40,
        "dcrush": 35,
        "dmagic": 20,
        "drange": 40,
        "def": 60,
        "hp": 65,
        "maxhit": 11,
        "str": 85,
        "weak": "crush",
    },
    [("big bones", 1, 1, 1.0), ("coins", 80, 400, 0.8)],
    members=True,
    rank="elite",
)
add_mob(
    "aviansie",
    {
        "abonus": 25,
        "atktype": ["ranged"],
        "att": 70,
        "cb": 92,
        "dstab": 30,
        "dslash": 30,
        "dcrush": 30,
        "dmagic": 30,
        "drange": 45,
        "def": 55,
        "hp": 60,
        "maxhit": 10,
        "str": 60,
        "weak": "ranged",
    },
    [("bones", 1, 1, 1.0), ("coins", 60, 350, 0.8), ("adamant bar", 1, 2, 0.15)],
    members=True,
    rank="elite",
)
MONSTERS["aviansie"]["flying"] = True
add_mob(
    "bloodveld",
    {
        "abonus": 10,
        "atktype": ["crush"],
        "att": 75,
        "cb": 76,
        "dstab": 25,
        "dslash": 25,
        "dcrush": 25,
        "dmagic": 25,
        "drange": 25,
        "def": 50,
        "hp": 70,
        "maxhit": 10,
        "str": 80,
        "weak": "slash",
    },
    [("big bones", 1, 1, 1.0), ("coins", 60, 350, 0.8)],
    members=True,
    rank="elite",
)
add_mob(
    "knight of saradomin",
    {
        "abonus": 20,
        "atktype": ["slash"],
        "att": 85,
        "cb": 101,
        "dstab": 45,
        "dslash": 45,
        "dcrush": 40,
        "dmagic": 30,
        "drange": 45,
        "def": 65,
        "hp": 65,
        "maxhit": 11,
        "str": 80,
        "weak": "crush",
    },
    [("bones", 1, 1, 1.0), ("coins", 80, 400, 0.8)],
    members=True,
    rank="elite",
)
# --- the generals -------------------------------------------------------------


_GENERAL_INTRO = frames((GOD_ART, "grey"), (GOD_ART, "byellow", "bold"), (GOD_ART, "bred", "bold"))
_GENERAL_DEATH = frames((GOD_ART, "bred"), (GOD_ART, "grey", "dim"))
GRAARDOR_ATTACKS = [
    {
        "label": "a fist like a falling boulder",
        "verb": "swings",
        "color": ("bred", "bold"),
        "builder": frames((GOD_ART, "bred", "bold")),
        "mult": 1.3,
        "w": 4,
        "atype": "crush",
    },
    {
        "label": "a squall of skull-sized gravel",
        "verb": "hurls",
        "color": ("byellow",),
        "builder": frames((GOD_ART, "byellow")),
        "mult": 0.9,
        "w": 3,
        "atype": "ranged",
    },
    {
        "label": "a ground-splitting stomp",
        "verb": "delivers",
        "color": ("brown", "bold"),
        "builder": frames((GOD_ART, "brown", "bold")),
        "mult": 1.1,
        "w": 2,
        "atype": "crush",
        "effect": drains("defence", 2, "The stomp rattles your armour! (-2 defence)", "bblue"),
    },
]
KREE_ATTACKS = [
    {
        "label": "a shrieking blast of wind",
        "verb": "summons",
        "color": ("bcyan", "bold"),
        "builder": frames((GOD_ART, "bcyan", "bold")),
        "mult": 1.2,
        "w": 3,
        "atype": "ranged",
    },
    {
        "label": "a spiralling tornado",
        "verb": "conjures",
        "color": ("bwhite",),
        "builder": frames((GOD_ART, "bwhite")),
        "mult": 1.0,
        "w": 2,
        "atype": "magic",
    },
]
KRIL_ATTACKS = [
    {
        "label": "twin blazing scimitars",
        "verb": "whirls",
        "color": ("bred", "bold"),
        "builder": frames((GOD_ART, "bred", "bold")),
        "mult": 1.2,
        "w": 3,
        "atype": "slash",
    },
    {
        "label": "a gout of demonfire",
        "verb": "breathes",
        "color": ("orange", "bold"),
        "builder": frames((GOD_ART, "orange", "bold")),
        "mult": 1.0,
        "w": 2,
        "atype": "magic",
    },
]
ZILYANA_MELEE = [
    {
        "label": "her crackling blade",
        "verb": "flickers in with",
        "color": ("bwhite", "bold"),
        "builder": frames((GOD_ART, "bwhite", "bold")),
        "mult": 1.0,
        "w": 1,
        "atype": "slash",
    }
]
ZILYANA_MAGIC = [
    {
        "label": "a bolt of searing light",
        "verb": "hurls",
        "color": ("byellow", "bold"),
        "builder": frames((GOD_ART, "byellow", "bold")),
        "mult": 1.0,
        "w": 1,
        "atype": "magic",
    }
]


def _kril_take_turn(p: Player, m: Monster) -> str | None:
    # his scythe smashes THROUGH protection prayers a quarter of the time
    if p.prayer_protects("melee") and random.random() < 0.25:
        dmg = random.randint(10, m["max_hit"] + 6)
        p.hp -= dmg
        drain = random.randint(8, 16)
        p.prayer_points = max(0, p.prayer_points - drain)
        say(
            "K'ril Tsutsaroth roars — his scythe tears STRAIGHT THROUGH "
            f"your prayer for {dmg}! (-{drain} prayer)",
            "bred",
            "bold",
        )
        print(hp_bar(p))
        return end_monster_turn(p)
    return boss_take_turn(p, m, KRIL_ATTACKS)


def _zilyana_take_turn(p: Player, m: Monster) -> str | None:
    if boss_take_turn(p, m, ZILYANA_MELEE) == "died":
        return "died"
    say("She blurs with impossible speed — a second strike!", "bwhite")
    return boss_take_turn(p, m, ZILYANA_MAGIC)


_GENERALS = {
    "general graardor": (
        "bandos",
        {
            "abonus": 40,
            "atktype": ["crush", "ranged"],
            "att": 180,
            "cb": 624,
            "dstab": 70,
            "dslash": 70,
            "dcrush": 60,
            "dmagic": 60,
            "drange": 70,
            "def": 90,
            "hp": 255,
            "maxhit": 26,
            "str": 190,
            "weak": "stab",
        },
        [
            ("big bones", 1, 1, 1.0),
            ("coins", 2000, 9000, 1.0),
            ("bandos chestplate", 1, 1, 0.08),
            ("bandos tassets", 1, 1, 0.08),
            ("godsword shard", 1, 1, 0.25),
            ("bandos hilt", 1, 1, 0.05),
        ],
        moveset(GRAARDOR_ATTACKS),
    ),
    "kree'arra": (
        "armadyl",
        {
            "abonus": 45,
            "atktype": ["ranged", "magic"],
            "att": 160,
            "cb": 580,
            "dstab": 60,
            "dslash": 60,
            "dcrush": 60,
            "dmagic": 70,
            "drange": 75,
            "def": 80,
            "hp": 230,
            "maxhit": 20,
            "str": 150,
            "weak": "ranged",
        },
        [
            ("big bones", 1, 1, 1.0),
            ("coins", 2000, 9000, 1.0),
            ("armadyl chestplate", 1, 1, 0.08),
            ("armadyl chainskirt", 1, 1, 0.08),
            ("godsword shard", 1, 1, 0.25),
            ("armadyl hilt", 1, 1, 0.05),
        ],
        moveset(KREE_ATTACKS),
    ),
    "k'ril tsutsaroth": (
        "zamorak",
        {
            "abonus": 40,
            "atktype": ["slash", "magic"],
            "att": 170,
            "cb": 650,
            "dstab": 65,
            "dslash": 65,
            "dcrush": 65,
            "dmagic": 65,
            "drange": 65,
            "def": 85,
            "hp": 255,
            "maxhit": 24,
            "str": 180,
            "weak": "slash",
        },
        [
            ("big bones", 1, 1, 1.0),
            ("coins", 2000, 9000, 1.0),
            ("zamorakian spear", 1, 1, 0.08),
            ("godsword shard", 1, 1, 0.25),
            ("zamorak hilt", 1, 1, 0.05),
        ],
        _kril_take_turn,
    ),
    "commander zilyana": (
        "saradomin",
        {
            "abonus": 50,
            "atktype": ["slash", "magic"],
            "att": 175,
            "cb": 596,
            "dstab": 60,
            "dslash": 60,
            "dcrush": 55,
            "dmagic": 70,
            "drange": 60,
            "def": 80,
            "hp": 240,
            "maxhit": 16,
            "str": 150,
            "weak": "crush",
        },
        [
            ("bones", 1, 1, 1.0),
            ("coins", 2000, 9000, 1.0),
            ("saradomin sword", 1, 1, 0.10),
            ("godsword shard", 1, 1, 0.25),
            ("saradomin hilt", 1, 1, 0.05),
        ],
        _zilyana_take_turn,
    ),
}
for _g, (_god, _st, _drops, _turn) in _GENERALS.items():
    add_boss(_g, _st, _drops, _turn, intro=_GENERAL_INTRO, death=_GENERAL_DEATH)
MONSTERS["kree'arra"]["flying"] = True

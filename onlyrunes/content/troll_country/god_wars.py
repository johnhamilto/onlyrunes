"""The God Wars: the followers of four gods, and their generals Graardor, Kree'arra, K'ril and Zilyana."""

from __future__ import annotations

import random

from onlyrunes.content.art.god_wars import GOD_ART
from onlyrunes.content.bosses.common import add_boss, drains, frames
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, Monster, add_mob
from onlyrunes.core.term import say
from onlyrunes.systems.combat.attacks import Attack, in_turn, moveset, sometimes, wound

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
    Attack(
        label="a fist like a falling boulder",
        verb="swings",
        color=("bred", "bold"),
        frames=frames((GOD_ART, "bred", "bold")),
        mult=1.3,
        weight=4,
        style="crush",
    ),
    Attack(
        label="a squall of skull-sized gravel",
        verb="hurls",
        color=("byellow",),
        frames=frames((GOD_ART, "byellow")),
        mult=0.9,
        weight=3,
        style="ranged",
    ),
    Attack(
        label="a ground-splitting stomp",
        verb="delivers",
        color=("brown", "bold"),
        frames=frames((GOD_ART, "brown", "bold")),
        mult=1.1,
        weight=2,
        style="crush",
        effect=drains("defence", 2, "The stomp rattles your armour! (-2 defence)", "bblue"),
    ),
]
KREE_ATTACKS = [
    Attack(
        label="a shrieking blast of wind",
        verb="summons",
        color=("bcyan", "bold"),
        frames=frames((GOD_ART, "bcyan", "bold")),
        mult=1.2,
        weight=3,
        style="ranged",
    ),
    Attack(
        label="a spiralling tornado",
        verb="conjures",
        color=("bwhite",),
        frames=frames((GOD_ART, "bwhite")),
        mult=1.0,
        weight=2,
        style="magic",
    ),
]
KRIL_ATTACKS = [
    Attack(
        label="twin blazing scimitars",
        verb="whirls",
        color=("bred", "bold"),
        frames=frames((GOD_ART, "bred", "bold")),
        mult=1.2,
        weight=3,
        style="slash",
    ),
    Attack(
        label="a gout of demonfire",
        verb="breathes",
        color=("orange", "bold"),
        frames=frames((GOD_ART, "orange", "bold")),
        mult=1.0,
        weight=2,
        style="magic",
    ),
]
ZILYANA_MELEE = [
    Attack(
        label="her crackling blade",
        verb="flickers in with",
        color=("bwhite", "bold"),
        frames=frames((GOD_ART, "bwhite", "bold")),
        mult=1.0,
        weight=1,
        style="slash",
    )
]
ZILYANA_MAGIC = [
    Attack(
        label="a bolt of searing light",
        verb="hurls",
        color=("byellow", "bold"),
        frames=frames((GOD_ART, "byellow", "bold")),
        mult=1.0,
        weight=1,
        style="magic",
    )
]


def _scythe(p: Player, m: Monster) -> None:
    """His scythe smashes THROUGH protection prayers."""
    dmg = random.randint(10, m["max_hit"] + 6)
    drain = random.randint(8, 16)
    p.prayer_points = max(0, p.prayer_points - drain)
    wound(
        p,
        m,
        dmg,
        "K'ril Tsutsaroth roars — his scythe tears STRAIGHT THROUGH "
        f"your prayer for {dmg}! (-{drain} prayer)",
        "bred",
        "bold",
    )


def _second_strike(p: Player, m: Monster) -> None:
    say("She blurs with impossible speed — a second strike!", "bwhite")


_kril_turn = sometimes(
    0.25, _scythe, moveset(KRIL_ATTACKS), when=lambda p, m: p.prayer_protects("melee")
)
_zilyana_turn = in_turn(moveset(ZILYANA_MELEE), _second_strike, moveset(ZILYANA_MAGIC))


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
        _kril_turn,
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
        _zilyana_turn,
    ),
}
for _g, (_god, _st, _drops, _turn) in _GENERALS.items():
    add_boss(_g, _st, _drops, _turn, intro=_GENERAL_INTRO, death=_GENERAL_DEATH)
MONSTERS["kree'arra"]["flying"] = True

"""God wars dungeon  (four generals, kill count, godswords)."""

from __future__ import annotations

import random

from onlyrunes.core.animation import tint
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    MONSTERS,
    REGIONS,
    ROOMS,
    Monster,
    add_item,
    add_mob,
)
from onlyrunes.core.term import bar_meter, paint, say
from onlyrunes.systems.combat.bosses import boss_take_turn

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
_GOD_ART = r"""
        \\  ______________  //
         \\/    \    /    \//
         |  (@)  |  |  (@)  |
          \_____/ || \_____/
           /##### || #####\
          |__/  WAAAGH  \__|
"""


def _god_intro(name: str) -> list[str]:
    return [
        tint(_GOD_ART, "grey"),
        tint(_GOD_ART, "byellow", "bold"),
        tint(_GOD_ART, "bred", "bold"),
    ]


def _god_death(name: str) -> list[str]:
    return [tint(_GOD_ART, "bred"), tint(_GOD_ART, "grey", "dim")]


def _stomp_drain(p: Player, m: Monster, dmg: int) -> None:
    p.stat_drain["defence"] = p.stat_drain.get("defence", 0) + 2
    print("  " + paint("The stomp rattles your armour! (-2 defence)", "bblue"))


GRAARDOR_ATTACKS = [
    {
        "label": "a fist like a falling boulder",
        "verb": "swings",
        "color": ("bred", "bold"),
        "builder": lambda: [tint(_GOD_ART, "bred", "bold")],
        "mult": 1.3,
        "w": 4,
        "atype": "crush",
    },
    {
        "label": "a squall of skull-sized gravel",
        "verb": "hurls",
        "color": ("byellow",),
        "builder": lambda: [tint(_GOD_ART, "byellow")],
        "mult": 0.9,
        "w": 3,
        "atype": "ranged",
    },
    {
        "label": "a ground-splitting stomp",
        "verb": "delivers",
        "color": ("brown", "bold"),
        "builder": lambda: [tint(_GOD_ART, "brown", "bold")],
        "mult": 1.1,
        "w": 2,
        "atype": "crush",
        "effect": _stomp_drain,
    },
]
KREE_ATTACKS = [
    {
        "label": "a shrieking blast of wind",
        "verb": "summons",
        "color": ("bcyan", "bold"),
        "builder": lambda: [tint(_GOD_ART, "bcyan", "bold")],
        "mult": 1.2,
        "w": 3,
        "atype": "ranged",
    },
    {
        "label": "a spiralling tornado",
        "verb": "conjures",
        "color": ("bwhite",),
        "builder": lambda: [tint(_GOD_ART, "bwhite")],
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
        "builder": lambda: [tint(_GOD_ART, "bred", "bold")],
        "mult": 1.2,
        "w": 3,
        "atype": "slash",
    },
    {
        "label": "a gout of demonfire",
        "verb": "breathes",
        "color": ("orange", "bold"),
        "builder": lambda: [tint(_GOD_ART, "orange", "bold")],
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
        "builder": lambda: [tint(_GOD_ART, "bwhite", "bold")],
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
        "builder": lambda: [tint(_GOD_ART, "byellow", "bold")],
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
        print("  " + paint("HP ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 18))
        return "died" if p.hp <= 0 else None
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
        lambda p, m: boss_take_turn(p, m, GRAARDOR_ATTACKS),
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
        lambda p, m: boss_take_turn(p, m, KREE_ATTACKS),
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
    add_mob(_g, _st, _drops, members=True)
    MONSTERS[_g]["boss"] = True
    MONSTERS[_g]["rank"] = "boss"
    BOSSES.add(_g)
    BOSS_TURN[_g] = _turn
    BOSS_INTRO[_g] = _god_intro
    BOSS_DEATH[_g] = _god_death
MONSTERS["kree'arra"]["flying"] = True
# --- the rooms ------------------------------------------------------------------
ROOMS.update(
    {
        "gwd_entrance": dict(
            name="God Wars Dungeon",
            desc="A frozen chasm where four god armies wage an endless war. "
            "Sealed doors bear each god's sigil — slay their followers for "
            "the kill count to enter (10 per door).",
            exits={
                "up": "deep_wilderness",
                "bandos": "bandos_stronghold",
                "armadyl": "armadyl_eyrie",
                "zamorak": "zamorak_fortress",
                "saradomin": "saradomin_encampment",
            },
            gwd=True,
            members=True,
        ),
        "bandos_stronghold": dict(
            name="Bandos' Stronghold",
            desc="Ogre-forged iron and the stink of war. Spiritual warriors "
            "drill for a battle that never ends.",
            exits={"out": "gwd_entrance", "door": "graardor_arena"},
            monsters=["spiritual warrior"],
            gwd=True,
            members=True,
        ),
        "graardor_arena": dict(
            name="Graardor's Arena",
            desc="A shattered throne room. GENERAL GRAARDOR bellows a challenge "
            "that cracks the ice.",
            exits={"out": "bandos_stronghold"},
            monsters=["general graardor"],
            kc_lock=("bandos", 10),
            gwd=True,
            members=True,
        ),
        "armadyl_eyrie": dict(
            name="Armadyl's Eyrie",
            desc="A wind-scoured spire open to the black sky. Aviansie wheel "
            "overhead on vast wings.",
            exits={"out": "gwd_entrance", "door": "kree_arena"},
            monsters=["aviansie"],
            gwd=True,
            members=True,
        ),
        "kree_arena": dict(
            name="Kree'arra's Roost",
            desc="The eyrie's summit. KREE'ARRA hangs in the howling air — "
            "blades will barely reach him up there.",
            exits={"out": "armadyl_eyrie"},
            monsters=["kree'arra"],
            kc_lock=("armadyl", 10),
            gwd=True,
            members=True,
        ),
        "zamorak_fortress": dict(
            name="Zamorak's Fortress",
            desc="Black iron and open flame. Bloodvelds drag their tongues across the ice.",
            exits={"out": "gwd_entrance", "door": "kril_arena"},
            monsters=["bloodveld"],
            gwd=True,
            members=True,
        ),
        "kril_arena": dict(
            name="K'ril's Sanctum",
            desc="A cathedral of fire. K'RIL TSUTSAROTH unfurls to his full "
            "height — prayers mean little to his scythe.",
            exits={"out": "zamorak_fortress"},
            monsters=["k'ril tsutsaroth"],
            kc_lock=("zamorak", 10),
            gwd=True,
            members=True,
        ),
        "saradomin_encampment": dict(
            name="Saradomin's Encampment",
            desc="White banners over cold ground. Knights of Saradomin hold "
            "their line with weary discipline.",
            exits={"out": "gwd_entrance", "door": "zilyana_arena"},
            monsters=["knight of saradomin"],
            gwd=True,
            members=True,
        ),
        "zilyana_arena": dict(
            name="Zilyana's Ground",
            desc="A ring of shattered ice. COMMANDER ZILYANA paces faster than the eye can follow.",
            exits={"out": "saradomin_encampment"},
            monsters=["commander zilyana"],
            kc_lock=("saradomin", 10),
            gwd=True,
            members=True,
        ),
    }
)
ROOMS["deep_wilderness"]["exits"]["chasm"] = "gwd_entrance"
ROOMS["deep_wilderness"]["desc"] += (
    " A frozen chasm yawns in the north — the God Wars rage below ('chasm')."
)
for _rm in (
    "gwd_entrance",
    "bandos_stronghold",
    "graardor_arena",
    "armadyl_eyrie",
    "kree_arena",
    "zamorak_fortress",
    "kril_arena",
    "saradomin_encampment",
    "zilyana_arena",
):
    REGIONS[_rm] = "Wilderness"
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

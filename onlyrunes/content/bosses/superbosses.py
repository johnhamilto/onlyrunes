"""The slayer superbosses: Kraken, Cerberus, the smoke devil, the Abyssal Sire, the Grotesque Guardians."""

from __future__ import annotations

import random

from onlyrunes.content.bosses.common import add_boss, hurt, moveset, poisons
from onlyrunes.content.bosses.effects import (
    fx_hellfire,
    fx_jaws,
    fx_lash,
    fx_miasma,
    fx_pillar,
    fx_slag,
    fx_smash,
    fx_smoke,
    fx_souls,
    fx_tentacle,
)
from onlyrunes.core.animation import animate
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, ROOMS, Monster, add_mob
from onlyrunes.core.term import say
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.status import end_monster_turn
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS

# --- the everyday horrors -------------------------------------------------------
add_mob(
    "hellhound",
    {
        "abonus": 30,
        "atktype": ["slash"],
        "att": 100,
        "cb": 122,
        "dstab": 30,
        "dslash": 30,
        "dcrush": 30,
        "dmagic": 30,
        "drange": 30,
        "def": 90,
        "hp": 116,
        "maxhit": 11,
        "str": 100,
        "weak": "slash",
    },
    [("bones", 1, 1, 1.0), ("coins", 50, 300, 0.7)],
    members=True,
    rank="elite",
)
add_mob(
    "smoke devil",
    {
        "abonus": 35,
        "atktype": ["magic"],
        "att": 110,
        "cb": 160,
        "dstab": 45,
        "dslash": 45,
        "dcrush": 45,
        "dmagic": 50,
        "drange": 50,
        "def": 80,
        "hp": 90,
        "maxhit": 12,
        "str": 110,
        "weak": "slash",
    },
    [
        ("bones", 1, 1, 1.0),
        ("coins", 100, 500, 0.8),
        ("fire rune", 20, 60, 0.5),
        ("grimy ranarr", 1, 2, 0.15),
    ],
    members=True,
    rank="elite",
)
MONSTERS["smoke devil"]["slayer_req"] = 93
ROOMS["taverley_dungeon"]["monsters"].append("hellhound")
DURADEL_TARGETS.extend(["hellhound", "smoke devil"])


# --- the five ---------------------------------------------------------------------
def _cerb_take_turn(p: Player, m: Monster) -> str | None:
    cyc = m.get("cerb_cycle", 0)
    m["cerb_cycle"] = cyc + 1
    if cyc % 4 == 3:
        animate(fx_souls(), delay=0.14, center=True)
        say(
            "CERBERUS howls — three SUMMONED SOULS streak in, sword, bow and staff!", "bred", "bold"
        )
        total = 0
        for style in ("melee", "ranged", "magic"):
            dmg = random.randint(0, 8)
            if p.prayer_protects(style):
                dmg = 0
            total += dmg
        hurt(
            p,
            total,
            f"The souls tear {total} from you. (each is blocked only by its matching prayer)",
        )
        return end_monster_turn(p)
    return boss_take_turn(p, m, CERB_ATTACKS)


def _thermy_take_turn(p: Player, m: Monster) -> str | None:
    animate(fx_smoke(), delay=0.13, center=True)
    say("The smoke itself attacks — there is nowhere it isn't.", "grey", "bold")
    dmg = random.randint(2, 16)
    if p.prayer_protects("magic"):
        dmg = int(dmg * 0.5)
    hurt(p, dmg, f"The smoke scours your lungs for {dmg}.")
    return end_monster_turn(p)


CERB_ATTACKS = [
    {
        "label": "a lunge of three sets of jaws",
        "verb": "snaps with",
        "color": ("bred", "bold"),
        "builder": fx_jaws,
        "mult": 1.15,
        "w": 3,
        "atype": "slash",
    },
    {
        "label": "a lash of hellfire",
        "verb": "breathes",
        "color": ("orange", "bold"),
        "builder": fx_hellfire,
        "mult": 1.0,
        "w": 2,
        "atype": "magic",
    },
]
KRAKEN_ATTACKS = [
    {
        "label": "a pillar of crushing water",
        "verb": "hurls",
        "color": ("bblue", "bold"),
        "builder": fx_pillar,
        "mult": 1.15,
        "w": 3,
        "atype": "magic",
    },
    {
        "label": "a flailing tentacle",
        "verb": "sweeps",
        "color": ("teal",),
        "builder": fx_tentacle,
        "mult": 0.9,
        "w": 2,
        "atype": "crush",
    },
]
SIRE_ATTACKS = [
    {
        "label": "a scythe of abyssal tentacles",
        "verb": "lashes out",
        "color": ("purple", "bold"),
        "builder": fx_lash,
        "mult": 1.15,
        "w": 3,
        "atype": "crush",
        "effect": poisons(0.4, 3, "Miasma seeps into the wound — POISONED!"),
    },
    {
        "label": "a wave of choking miasma",
        "verb": "vents",
        "color": ("green",),
        "builder": fx_miasma,
        "mult": 0.9,
        "w": 2,
        "atype": "magic",
    },
]
GROTESQUE_ATTACKS = [
    {
        "label": "a wrecking swing of stone fists",
        "verb": "hammers down",
        "color": ("grey", "bold"),
        "builder": fx_smash,
        "mult": 1.1,
        "w": 3,
        "atype": "crush",
    },
    {
        "label": "a volley of molten slag",
        "verb": "rains",
        "color": ("orange",),
        "builder": fx_slag,
        "mult": 1.0,
        "w": 2,
        "atype": "ranged",
    },
]
_SUPERBOSSES = {
    "kraken": (
        87,
        {
            "abonus": 40,
            "atktype": ["magic"],
            "att": 160,
            "cb": 291,
            "dstab": 220,
            "dslash": 220,
            "dcrush": 220,
            "dmagic": 10,
            "drange": 220,
            "def": 90,
            "hp": 255,
            "maxhit": 20,
            "str": 150,
            "weak": "magic",
        },
        [
            ("trident of the seas", 1, 1, 0.04),
            ("raw shark", 3, 8, 0.8),
            ("coins", 3000, 12000, 1.0),
            ("blood rune", 10, 30, 0.5),
        ],
        moveset(KRAKEN_ATTACKS),
    ),
    "cerberus": (
        91,
        {
            "abonus": 45,
            "atktype": ["slash", "magic"],
            "att": 180,
            "cb": 318,
            "dstab": 75,
            "dslash": 60,
            "dcrush": 75,
            "dmagic": 75,
            "drange": 75,
            "def": 100,
            "hp": 260,
            "maxhit": 23,
            "str": 180,
            "weak": "slash",
        },
        [
            ("primordial crystal", 1, 1, 0.05),
            ("pegasian crystal", 1, 1, 0.05),
            ("eternal crystal", 1, 1, 0.05),
            ("big bones", 1, 1, 1.0),
            ("coins", 4000, 15000, 1.0),
        ],
        _cerb_take_turn,
    ),
    "thermonuclear smoke devil": (
        93,
        {
            "abonus": 40,
            "atktype": ["magic"],
            "att": 170,
            "cb": 301,
            "dstab": 65,
            "dslash": 50,
            "dcrush": 65,
            "dmagic": 70,
            "drange": 70,
            "def": 95,
            "hp": 240,
            "maxhit": 16,
            "str": 160,
            "weak": "slash",
        },
        [
            ("occult necklace", 1, 1, 0.04),
            ("smoke battlestaff", 1, 1, 0.03),
            ("coins", 4000, 15000, 1.0),
            ("fire rune", 30, 90, 0.8),
        ],
        _thermy_take_turn,
    ),
    "abyssal sire": (
        85,
        {
            "abonus": 45,
            "atktype": ["crush", "magic"],
            "att": 185,
            "cb": 350,
            "dstab": 60,
            "dslash": 80,
            "dcrush": 80,
            "dmagic": 75,
            "drange": 80,
            "def": 105,
            "hp": 280,
            "maxhit": 24,
            "str": 190,
            "weak": "stab",
        },
        [
            ("abyssal whip", 1, 1, 0.04),
            ("abyssal dagger", 1, 1, 0.03),
            ("abyssal bludgeon", 1, 1, 0.02),
            ("coins", 5000, 18000, 1.0),
            ("grimy ranarr", 2, 5, 0.4),
        ],
        moveset(SIRE_ATTACKS),
    ),
    "grotesque guardians": (
        75,
        {
            "abonus": 40,
            "atktype": ["crush", "ranged"],
            "att": 170,
            "cb": 328,
            "dstab": 70,
            "dslash": 70,
            "dcrush": 50,
            "dmagic": 70,
            "drange": 70,
            "def": 95,
            "hp": 228,
            "maxhit": 22,
            "str": 170,
            "weak": "crush",
        },
        [
            ("granite gloves", 1, 1, 0.06),
            ("granite ring", 1, 1, 0.05),
            ("granite hammer", 1, 1, 0.04),
            ("coins", 4000, 14000, 1.0),
            ("big bones", 1, 1, 1.0),
        ],
        moveset(GROTESQUE_ATTACKS),
    ),
}
for _sb, (_req, _st, _drops, _turn) in _SUPERBOSSES.items():
    add_boss(_sb, _st, _drops, _turn, slayer_req=_req)
MONSTERS["grotesque guardians"]["transform"] = True
MONSTERS["grotesque guardians"]["transform_flies"] = True
MONSTERS["grotesque guardians"]["transform_msg"] = (
    "DUSK shatters — and from the rubble DAWN takes wing, screaming!"
)

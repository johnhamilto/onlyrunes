"""Nightmare."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.core.animation import tint
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    MONSTER_ART,
    MONSTERS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    REGIONS,
    ROOMS,
    TRAVEL_HUBS,
    Monster,
    add_mob,
)
from onlyrunes.core.term import paint, say
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- THE NIGHTMARE ----------------------------------------------------------------
NIGHTMARE_ART = r"""
        .-.      _______      .-.
       (   `-._.'       `._.-'   )
        )    ___    _    ___    (
       (    ( o )  (_)  ( o )    )
        )    `-'  _____  `-'    (
       (         (     )        )
        `-.___.-' `---' `-.___.-'
             )_____________(
"""


def _nightmare_intro(name: str) -> list[str]:
    return [
        tint(NIGHTMARE_ART, "grey", "dim"),
        tint(NIGHTMARE_ART, "purple", "bold"),
        tint(NIGHTMARE_ART, "bmagenta", "bold"),
    ]


def _nightmare_death(name: str) -> list[str]:
    return [tint(NIGHTMARE_ART, "bmagenta"), tint(NIGHTMARE_ART, "grey", "dim")]


def _nightmare_spores(p: Player, m: Monster, dmg: int) -> None:
    if random.random() < 0.35 and not p.frozen:
        p.frozen = True
        print(
            "  "
            + paint(
                "Numbing spores burst around you — your next attack will falter! (sleep)",
                "bmagenta",
            )
        )


NIGHTMARE_ATTACKS = [
    {
        "label": "a husk-handed swipe",
        "verb": "lashes out with",
        "color": ("purple", "bold"),
        "builder": lambda: [tint(NIGHTMARE_ART, "purple", "bold")],
        "mult": 1.2,
        "w": 3,
        "atype": "crush",
    },
    {
        "label": "a surge of drowning shadow",
        "verb": "wills forth",
        "color": ("bmagenta", "bold"),
        "builder": lambda: [tint(NIGHTMARE_ART, "bmagenta", "bold")],
        "mult": 1.1,
        "w": 3,
        "atype": "magic",
    },
    {
        "label": "a cloud of grave-spores",
        "verb": "exhales",
        "color": ("green",),
        "builder": lambda: [tint(NIGHTMARE_ART, "green")],
        "mult": 0.8,
        "w": 2,
        "atype": "magic",
        "effect": _nightmare_spores,
    },
]


def _nightmare_take_turn(p: Player, m: Monster) -> Any:
    for thr, flag in ((200, "night_p2"), (100, "night_p3")):
        if m["cur"] <= thr and not m.get(flag):
            m[flag] = True
            m["cur"] = min(m["hp"], m["cur"] + 40)
            say(
                "Sleepwalkers shamble from the dark and the Nightmare "
                "DRINKS their dreams — her wounds knit closed! (+40)",
                "bmagenta",
                "bold",
            )
            return None
    return boss_take_turn(p, m, NIGHTMARE_ATTACKS)


add_mob(
    "the nightmare",
    {
        "abonus": 45,
        "atktype": ["crush", "magic"],
        "att": 180,
        "cb": 814,
        "dstab": 70,
        "dslash": 70,
        "dcrush": 55,
        "dmagic": 70,
        "drange": 70,
        "def": 100,
        "hp": 300,
        "maxhit": 20,
        "str": 170,
        "weak": "crush",
    },
    [
        ("big bones", 1, 1, 1.0),
        ("coins", 5000, 20000, 1.0),
        ("nightmare staff", 1, 1, 0.01),
        ("grimy ranarr", 2, 5, 0.4),
        ("uncut diamond", 1, 2, 0.25),
    ],
    members=True,
)
MONSTERS["the nightmare"]["boss"] = True
MONSTERS["the nightmare"]["rank"] = "boss"
BOSSES.add("the nightmare")
BOSS_TURN["the nightmare"] = _nightmare_take_turn
BOSS_INTRO["the nightmare"] = _nightmare_intro
BOSS_DEATH["the nightmare"] = _nightmare_death
MONSTER_ART["the nightmare"] = NIGHTMARE_ART
# --- the region --------------------------------------------------------------------
ROOMS.update(
    {
        "port_phasmatys": dict(
            name="Port Phasmatys",
            desc="A harbour town of the polite dead: ghost bankers, ghost "
            "dockers, ghost queues. The ECTOFUNTUS burns green over the "
            "town ('worship' your bones for rich prayer xp), and a "
            "charter ship rocks at the quay ('sail').",
            exits={"west": "canifis", "sail": "mos_le_harmless", "south": "slepe"},
            bank=True,
            ectofuntus=True,
            members=True,
        ),
        "fenkenstrain_castle": dict(
            name="Fenkenstrain's Castle",
            desc="A lightning-rodded pile above a graveyard that won't stay "
            "filled. Dr Fenkenstrain needs a steady hand, and his "
            "escaped EXPERIMENTS lumber harmlessly about — tough as "
            "walls, slow as grief.",
            exits={"south": "canifis"},
            npc="fenkenstrain",
            monsters=["experiment"],
            members=True,
        ),
        "mos_le_harmless": dict(
            name="Mos Le'Harmless",
            desc="A pirate haven of rum, dice and regret. The tavern never "
            "shuts, and a cave mouth in the cliffs breathes cold air "
            "('caves').",
            exits={"sail": "port_phasmatys", "caves": "harmless_caves"},
            bank=True,
            shop="pirate",
            monsters=["pirate"],
            members=True,
        ),
        "harmless_caves": dict(
            name="Mos Le'Harmless Caves",
            desc="Wet black tunnels where the dark itself grows faces. CAVE "
            "HORRORS stalk between the stalagmites — slayers prize the "
            "masks they wear.",
            exits={"out": "mos_le_harmless"},
            monsters=["cave horror"],
            hostile=True,
            members=True,
        ),
        "slepe": dict(
            name="Slepe",
            desc="A town asleep on its feet: doors ajar, hearths cold, "
            "townsfolk curled where they fell. Something in the "
            "cathedral is EATING their dreams ('cathedral').",
            exits={"north": "port_phasmatys", "cathedral": "nightmare_arena"},
            members=True,
        ),
        "nightmare_arena": dict(
            name="The Sisterhood Sanctuary",
            desc="Beneath Slepe's cathedral, sleepers ring a pit of violet "
            "mist. THE NIGHTMARE hangs in the air above them, vast and "
            "wrong, drinking sleep.",
            exits={"out": "slepe"},
            monsters=["the nightmare"],
            members=True,
        ),
    }
)
ROOMS["canifis"]["exits"]["east"] = "port_phasmatys"
ROOMS["canifis"]["exits"]["north"] = "fenkenstrain_castle"
ROOMS["canifis"]["desc"] += (
    " The road east runs for Port Phasmatys, and Fenkenstrain's castle broods north."
)
for _rm in (
    "port_phasmatys",
    "fenkenstrain_castle",
    "mos_le_harmless",
    "harmless_caves",
    "slepe",
    "nightmare_arena",
):
    REGIONS[_rm] = "Morytania"
TRAVEL_HUBS["phasmatys"] = "port_phasmatys"
TRAVEL_NAMES.append("Phasmatys")
# --- Creature of Fenkenstrain (1 QP) ---------------------------------------------
ALL_QUESTS["fenkenstrain"] = "Creature of Fenkenstrain"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["fenkenstrain"] = 1
NPC_NAMES["fenkenstrain"] = "Dr Fenkenstrain"
QUEST_STARTS["fenkenstrain"] = "Dr Fenkenstrain, his castle north of Canifis"
QUEST_HINTS["fenkenstrain"] = {
    "parts": "bring the doctor 5 big bones, a needle and thread",
    "creature": "his creature broke loose — 'fight the experiment'!",
    "loose": "report the escape to Dr Fenkenstrain",
}

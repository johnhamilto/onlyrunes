"""Zalcano."""

from __future__ import annotations

import random

from onlyrunes.content.art.superbosses import fx, fx_slag, fx_smash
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
from onlyrunes.core.term import paint
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- Zalcano (the skilling boss — pickaxes only) -----------------------------------
ZALCANO_ART = r"""
           _____________
          /  (o)   (o)  \
         |   _________   |     ZALCANO — a demon
        /|  |  ##### |   |\     bound in stone.
       ( |  |__#####_|   | )
        \|_____________ /|/     (only a PICKAXE
         //  ||    ||  \\        cracks her!)
        ^^   ||    ||   ^^
"""


def _zalcano_rocks(p: Player, m: Monster, dmg: int) -> None:
    if dmg > 0 and random.random() < 0.35:
        extra = min(random.randint(2, 7), max(0, p.hp - 1))
        if extra:
            p.hp -= extra
            print("  " + paint(f"Falling rubble batters you for {extra} more!", "brown"))


ZALCANO_ATTACKS = [
    {
        "label": "a hail of molten stone",
        "verb": "hurls",
        "color": ("orange", "bold"),
        "builder": fx_slag,
        "mult": 1.0,
        "w": 3,
        "atype": "ranged",
        "effect": _zalcano_rocks,
    },
    {
        "label": "a shockwave through the floor",
        "verb": "slams",
        "color": ("brown", "bold"),
        "builder": fx_smash,
        "mult": 0.9,
        "w": 2,
        "atype": "crush",
    },
]


def _zalcano_intro(name: str) -> list[str]:
    return fx((ZALCANO_ART, "grey", "dim"), (ZALCANO_ART, "brown"), (ZALCANO_ART, "orange", "bold"))


def _zalcano_death(name: str) -> list[str]:
    return fx((ZALCANO_ART, "orange"), (ZALCANO_ART, "grey", "dim"))


add_mob(
    "zalcano",
    {
        "abonus": 35,
        "atktype": ["ranged", "crush"],
        "att": 180,
        "cb": 336,
        "dstab": 100,
        "dslash": 100,
        "dcrush": 40,
        "dmagic": 100,
        "drange": 100,
        "def": 140,
        "hp": 300,
        "maxhit": 18,
        "str": 160,
        "weak": "crush",
    },
    [
        ("crystal shard", 4, 10, 1.0),
        ("gold ore", 3, 10, 0.7),
        ("uncut ruby", 1, 3, 0.4),
        ("adamant bar", 1, 3, 0.4),
        ("coins", 5000, 16000, 1.0),
        ("crystal armour seed", 1, 1, 0.04),
    ],
    members=True,
)
MONSTERS["zalcano"]["boss"] = True
MONSTERS["zalcano"]["rank"] = "boss"
MONSTERS["zalcano"]["pick_only"] = True
BOSSES.add("zalcano")
BOSS_TURN["zalcano"] = lambda p, m: boss_take_turn(p, m, ZALCANO_ATTACKS)
BOSS_INTRO["zalcano"] = _zalcano_intro
BOSS_DEATH["zalcano"] = _zalcano_death
MONSTER_ART["zalcano"] = ZALCANO_ART
# --- the region --------------------------------------------------------------------
ROOMS.update(
    {
        "underground_pass": dict(
            name="The Underground Pass",
            desc="A tunnel of rope bridges and old traps under the mountains, "
            "lit by guttering torches. Something skitters in the dark. "
            "Daylight glimmers far to the west.",
            exits={"east": "ardougne", "west": "isafdar"},
            monsters=["skeleton", "giant spider", "dark wizard"],
            hostile=True,
            members=True,
        ),
        "isafdar": dict(
            name="Isafdar",
            desc="An ancient elven forest, deep-shadowed and trapped. Elf "
            "warriors watch from the leaves — and ELUNED, a priestess of "
            "Seren, beckons urgently ('talk'). Crystal spires glitter "
            "north at the city gates ('gates').",
            exits={"east": "underground_pass", "gates": "prifddinas_gates"},
            monsters=["elf warrior"],
            npc="song_of_the_elves",
            hostile=True,
            members=True,
        ),
        "prifddinas_gates": dict(
            name="The Gates of Prifddinas",
            desc="Towering crystal gates, sealed for an age. The city hums "
            "behind them like a struck chord.",
            exits={"south": "isafdar", "city": "prifddinas"},
            members=True,
        ),
        "prifddinas": dict(
            name="Prifddinas",
            desc="The crystal city, singing softly. Elves work looms and "
            "forges of light between towers grown from seed. A bank "
            "shines like cut glass; below, the GAUNTLET's maw glows "
            "('gauntlet'), and Zalcano rages in her mine ('mine').",
            exits={
                "gates": "prifddinas_gates",
                "gauntlet": "the_gauntlet",
                "mine": "zalcano_chamber",
            },
            bank=True,
            ge=True,
            prayer_altar=True,
            members=True,
            qlock=(
                "song_of_the_elves",
                ["complete"],
                "The crystal gates are sealed — the Fragment of Seren bars "
                "the way. (Quest: Song of the Elves — Eluned in Isafdar)",
            ),
        ),
        "the_gauntlet": dict(
            name="The Gauntlet",
            desc="A shifting maze of crystal where the city sends its "
            "champions. At its heart, the CRYSTALLINE HUNLLEF paces — "
            "its armoury is the finest crystal in the world.",
            exits={"out": "prifddinas"},
            monsters=["crystalline hunllef"],
            members=True,
        ),
        "zalcano_chamber": dict(
            name="Zalcano's Mine",
            desc="A gutted mine glowing furnace-red. ZALCANO, a demon bound "
            "into living stone, tears ore from the walls and hurls it "
            "molten. Steel means nothing here — bring a pickaxe.",
            exits={"out": "prifddinas"},
            monsters=["zalcano"],
            members=True,
        ),
    }
)
ROOMS["ardougne"]["exits"]["pass"] = "underground_pass"
ROOMS["ardougne"]["desc"] += (
    " West of the city, a dark tunnel mouth opens under the mountains ('pass')."
)
REGIONS.update(
    {
        "underground_pass": "Kandarin",
        "isafdar": "Tirannwn",
        "prifddinas_gates": "Tirannwn",
        "prifddinas": "Tirannwn",
        "the_gauntlet": "Tirannwn",
        "zalcano_chamber": "Tirannwn",
    }
)
TRAVEL_HUBS["prifddinas"] = "prifddinas"
TRAVEL_NAMES.append("Prifddinas")
# --- Song of the Elves (5 QP) ---------------------------------------------------
ALL_QUESTS["song_of_the_elves"] = "Song of the Elves"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["song_of_the_elves"] = 5
NPC_NAMES["song_of_the_elves"] = "Eluned"
QUEST_STARTS["song_of_the_elves"] = (
    "Eluned, Isafdar (through the Underground Pass west of Ardougne)"
)
QUEST_HINTS["song_of_the_elves"] = {
    "seren": "slay the FRAGMENT OF SEREN at the gates of Prifddinas ('gates' from Isafdar)"
}

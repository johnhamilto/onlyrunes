"""Morytania & the barrows  (priest in peril -> canifis -> the six brothers)."""

from __future__ import annotations

import random

from onlyrunes.content.quests.misthalin import complete_banner
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    BROTHERS,
    ITEMS,
    MONSTER_EFFECTS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_TALK,
    REGIONS,
    ROOMS,
    SHOPS,
    TRAVEL_HUBS,
    Monster,
    add_item,
    add_mob,
)
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# Across the River Salve lies haunted Morytania: complete Priest in Peril
# (King Roald -> Drezel -> slay the temple guardian) to cross. Canifis prowls
# with werewolves, ghasts rot your food in Mort Myre, and at the Barrows you
# can 'dig' into six burial mounds, face each wight's signature power, and
# 'loot' the crypt chest for the famous barrows gear — with set effects.
add_item("spade", 3, tool="spade")
SHOPS["general"]["spade"] = 3
add_item("rotten food", 1)
# --- Morytania monsters ------------------------------------------------------
add_mob(
    "werewolf",
    {
        "abonus": 0,
        "atktype": ["slash"],
        "att": 60,
        "cb": 88,
        "dstab": 20,
        "dslash": 20,
        "dcrush": 20,
        "dmagic": 10,
        "drange": 20,
        "def": 50,
        "hp": 70,
        "maxhit": 10,
        "str": 70,
        "weak": "magic",
    },
    [("bones", 1, 1, 1.0), ("coins", 20, 150, 0.8), ("grimy ranarr", 1, 1, 0.05)],
    members=True,
    rank="hard",
)
add_mob(
    "ghast",
    {
        "abonus": 5,
        "atktype": ["crush"],
        "att": 50,
        "cb": 79,
        "dstab": 10,
        "dslash": 10,
        "dcrush": 10,
        "dmagic": 10,
        "drange": 10,
        "def": 40,
        "hp": 45,
        "maxhit": 8,
        "str": 55,
        "weak": "crush",
    },
    [("coins", 10, 60, 0.5)],
    members=True,
    rank="hard",
)
add_mob(
    "temple guardian",
    {
        "abonus": 0,
        "atktype": ["crush"],
        "att": 30,
        "cb": 30,
        "dstab": 5,
        "dslash": 5,
        "dcrush": 5,
        "dmagic": 0,
        "drange": 5,
        "def": 20,
        "hp": 49,
        "maxhit": 6,
        "str": 35,
        "weak": "slash",
    },
    [("bones", 1, 1, 1.0)],
    members=True,
    rank="medium",
)


def _ghast_rot(p: Player, m: Monster, dmg: int) -> None:
    foods = [i for i in p.inventory if "heal" in ITEMS.get(i, {}) and not ITEMS[i].get("potion")]
    if foods:
        food = random.choice(foods)
        p.take(food)
        p.add("rotten food")
        print("  " + paint(f"The ghast's touch rots your {food}!", "green"))


MONSTER_EFFECTS["ghast"] = _ghast_rot
# --- The region ----------------------------------------------------------------
ROOMS.update(
    {
        "paterdomus": dict(
            name="Paterdomus",
            desc="The temple over the River Salve, last light before Morytania. "
            "Drezel the priest keeps a nervous vigil.",
            exits={"west": "varrock_east_bank", "cross": "canifis"},
            npc="drezel",
            prayer_altar=True,
            monsters=[],
            members=True,
        ),
        "canifis": dict(
            name="Canifis",
            desc="A fog-bound town where the locals smile with too many teeth. "
            "A bank and a quiet tavern serve... whatever the locals are.",
            exits={"back": "paterdomus", "south": "mort_myre"},
            bank=True,
            monsters=["werewolf"],
            pickpocket=["man"],
            members=True,
        ),
        "mort_myre": dict(
            name="Mort Myre Swamp",
            desc="A drowned forest of grasping mist. Ghasts drift between the "
            "trees, hungry for the food in your pack.",
            exits={"north": "canifis", "south": "barrows_mounds"},
            monsters=["ghast"],
            members=True,
        ),
        "barrows_mounds": dict(
            name="The Barrows",
            desc="Six ancient burial mounds rise from the marsh. The air thrums "
            "with old wrath. ('dig' a mound — bring a spade)",
            exits={"north": "mort_myre"},
            barrows=True,
            members=True,
        ),
    }
)
ROOMS["varrock_east_bank"]["exits"]["east"] = "paterdomus"
ROOMS["varrock_east_bank"]["desc"] += " The road east runs toward the River Salve."
ROOMS["canifis"]["qlock"] = (
    "priest_in_peril",
    ("complete",),
    "The temple doors to Morytania are sealed. (Quest: Priest in Peril — "
    "speak to King Roald in Varrock Palace)",
)
REGIONS.update(
    {
        "paterdomus": "Morytania",
        "canifis": "Morytania",
        "mort_myre": "Morytania",
        "barrows_mounds": "Morytania",
    }
)
TRAVEL_HUBS["canifis"] = "canifis"
TRAVEL_NAMES.append("Canifis")
# --- Priest in Peril (the gate quest) --------------------------------------------
ALL_QUESTS["priest_in_peril"] = "Priest in Peril"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["priest_in_peril"] = 1
NPC_NAMES["priest_in_peril"] = "King Roald"
NPC_NAMES["drezel"] = "Drezel"


def talk_roald(p: Player) -> None:
    stage = quest_stage(p, "priest_in_peril")
    if stage == "not_started":
        banner("Quest Start: Priest in Peril", color="purple", line_color="bmagenta")
        say(
            'King Roald: "The priest DREZEL, who keeps the temple on the '
            "River Salve east of here, has not reported in weeks. Go east "
            'from the bank and see that he still stands his watch."'
        )
        p.quests["priest_in_peril"] = "started"
    elif stage == "complete":
        say('King Roald: "Varrock sleeps safer for your work at the Salve."')
    else:
        say('King Roald: "The temple lies east of the east bank. See to Drezel!"')


def talk_drezel(p: Player) -> None:
    stage = quest_stage(p, "priest_in_peril")
    if stage == "started":
        say(
            'Drezel: "Thank the gods! Something has crawled up from the '
            "crypt — a GUARDIAN of grave-dust and bone. I cannot bless the "
            'Salve while it prowls. Slay it, please!"',
            "byellow",
        )
        p.quests["priest_in_peril"] = "guardian"
    elif stage == "guardian":
        say("Drezel: \"The guardian still prowls the temple — 'fight temple guardian'!\"")
    elif stage == "cleansed":
        complete_banner("Priest in Peril")
        say(
            "Drezel blesses the river and throws open the eastern doors. "
            '"Morytania lies beyond — tread carefully, friend." '
            "1406 prayer xp awarded!"
        )
        p.gain_xp("prayer", 1406)
        p.quests["priest_in_peril"] = "complete"
    elif stage == "complete":
        say('Drezel: "The Salve holds. May it always."')
    else:
        say('Drezel: "A traveller? Speak to King Roald if you would aid Varrock."')


@on_kill.listen()
def _guardian_kill(p: Player, target: str) -> None:
    if target == "temple guardian" and quest_stage(p, "priest_in_peril") == "guardian":
        p.quests["priest_in_peril"] = "cleansed"
        say("The guardian collapses into grave-dust. Tell Drezel the crypt is safe!", "bgreen")


QUEST_TALK["priest_in_peril"] = talk_roald
QUEST_TALK["drezel"] = talk_drezel
ROOMS["varrock_palace"]["npc"] = "priest_in_peril"
ROOMS["varrock_palace"]["desc"] += " King Roald holds court within."
QUEST_HINTS["priest_in_peril"] = {
    "started": "find Drezel at Paterdomus — east from East Varrock's bank",
    "guardian": "slay the temple guardian at Paterdomus",
    "cleansed": "speak to Drezel to bless the Salve",
}
# --- The six brothers ---------------------------------------------------------------
# name -> (attack style key, signature note)
BROTHERS.update(
    {
        "ahrim the blighted": "magic",
        "dharok the wretched": "melee",
        "guthan the infested": "melee",
        "karil the tainted": "ranged",
        "torag the corrupted": "melee",
        "verac the defiled": "melee",
    }
)

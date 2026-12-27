"""Regional gap-fill  (the world's completed regions get their missing bits)."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.core.animation import tint
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    MONSTER_ART,
    MONSTERS,
    REGIONS,
    ROOMS,
    RUNECRAFT,
    Monster,
    add_item,
    add_mob,
)
from onlyrunes.core.term import paint, say
from onlyrunes.systems.combat.bosses import boss_take_turn

# --- Pickables (data-driven 'pick') ------------------------------------------
add_item("banana", 2, heal=2)
ROOMS["lumbridge_farm"]["pick"] = ["grain"]
ROOMS["draynor_village"]["pick"] = ["grain"]
ROOMS["karamja_port"]["pick"] = ["banana"]
ROOMS["karamja_port"]["desc"] += " Banana palms sway overhead."
ROOMS["seers_village"]["pick"] = ["flax"]
ROOMS["seers_village"]["desc"] += " A blue flax field ripples south of town."
ROOMS["falador_east"]["pick"] = ["cabbage"]
ROOMS["falador_east"]["desc"] += " The famous cabbage patch grows by the wall."
# --- Fishing spots the regions were missing -----------------------------------
ROOMS["draynor_village"]["fish_tools"] = ["net"]
ROOMS["draynor_village"]["desc"] += " Fishing spots bubble along the riverbank."
ROOMS["karamja_port"]["fish_tools"] = ["net", "rod", "cage", "harpoon"]
ROOMS["karamja_port"]["desc"] += " The dock heaves with lobster pots and harpoon fishers."
# --- Edgeville's famous yews ----------------------------------------------------
ROOMS["edgeville"]["trees"] = ["yew"]
ROOMS["edgeville"]["desc"] += " A stand of old yews grows south of the bank."
# --- The Wilderness gets its green dragons + the Chaos Temple -------------------
ROOMS["deep_wilderness"]["monsters"].append("green dragon")
ROOMS["deep_wilderness"]["desc"] += " Green dragons wheel over the blasted ground."
ROOMS.update(
    {
        "chaos_temple": dict(
            name="Chaos Temple",
            desc="A ruined shrine to the god of chaos, deep in the wastes. "
            "Burying bones at its blood-stained altar honours something "
            "hungry. (bones buried here give +50% prayer xp)",
            exits={"south": "deep_wilderness"},
            prayer_altar=True,
            chaos_altar=True,
            monsters=["dark wizard"],
        )
    }
)
ROOMS["deep_wilderness"]["exits"]["temple"] = "chaos_temple"
REGIONS["chaos_temple"] = "Wilderness"
# --- The Giant Mole beneath Falador Park -----------------------------------------
add_item("mole claw", 3500)
add_item("mole skin", 1500)
MOLE_ART = r"""
        ______________
       /  .-.    .-.  \
      |  ( o )  ( o )  |__
      |   `-'.--.`-'   |  \__
       \    (####)    /  \/..\
     ___\__ `~~~~' __/____\/\/
    /_/\_\/_______\/_/\_\_\/
"""


def _mole_intro(name: str) -> list[str]:
    return [tint(MOLE_ART, "brown"), tint(MOLE_ART, "byellow"), tint(MOLE_ART, "brown", "bold")]


def _mole_death(name: str) -> list[str]:
    return [tint(MOLE_ART, "brown"), tint(MOLE_ART, "grey", "dim")]


def _mole_dirt(p: Player, m: Monster, dmg: int) -> None:
    p.stat_drain["attack"] = p.stat_drain.get("attack", 0) + 2
    print("  " + paint("Dirt sprays into your eyes! (-2 attack)", "bblue"))


MOLE_ATTACKS = [
    {
        "label": "a raking claw swipe",
        "verb": "lashes out with",
        "color": ("brown", "bold"),
        "builder": lambda: [tint(MOLE_ART, "brown", "bold")],
        "mult": 1.2,
        "w": 4,
        "atype": "slash",
    },
    {
        "label": "a spray of blinding dirt",
        "verb": "kicks up",
        "color": ("byellow",),
        "builder": lambda: [tint(MOLE_ART, "byellow")],
        "mult": 0.8,
        "w": 2,
        "atype": "ranged",
        "effect": _mole_dirt,
    },
    {
        "label": "a burrowing charge from below",
        "verb": "erupts in",
        "color": ("brown", "bold"),
        "builder": lambda: [tint(MOLE_ART, "brown")],
        "mult": 1.4,
        "w": 2,
        "atype": "crush",
    },
]


def _mole_take_turn(p: Player, m: Monster) -> Any:
    if m["cur"] < m["hp"] and random.random() < 0.2:
        heal = random.randint(8, 15)
        m["cur"] = min(m["hp"], m["cur"] + heal)
        say(
            "The Giant Mole burrows away in a spray of soil... and "
            f"resurfaces, refreshed. (+{heal})",
            "brown",
        )
        return None
    return boss_take_turn(p, m, MOLE_ATTACKS)


add_mob(
    "giant mole",
    {
        "abonus": 10,
        "atktype": ["slash", "crush"],
        "att": 60,
        "cb": 90,
        "dstab": 30,
        "dslash": 40,
        "dcrush": 40,
        "dmagic": 20,
        "drange": 40,
        "def": 60,
        "hp": 120,
        "maxhit": 12,
        "str": 70,
        "weak": "stab",
    },
    [
        ("big bones", 1, 1, 1.0),
        ("mole claw", 1, 1, 1.0),
        ("mole skin", 1, 3, 1.0),
        ("coins", 200, 1500, 0.9),
    ],
    rank="boss",
)
MONSTERS["giant mole"]["boss"] = True
BOSSES.add("giant mole")
BOSS_INTRO["giant mole"] = _mole_intro
BOSS_DEATH["giant mole"] = _mole_death
BOSS_TURN["giant mole"] = _mole_take_turn
MONSTER_ART["giant mole"] = MOLE_ART
ROOMS.update(
    {
        "falador_park": dict(
            name="Falador Park",
            desc="A tidy garden of hedges and flowerbeds — ruined by an "
            "enormous molehill in the lawn. ('dig' it, if you dare)",
            exits={"south": "falador_square"},
        ),
        "mole_lair": dict(
            name="Mole Lair",
            desc="A vast earthen warren beneath the park. Something huge moves "
            "in the dark, showering soil from the ceiling.",
            exits={"up": "falador_park"},
            monsters=["giant mole"],
            dig_entry=True,
        ),
    }
)
ROOMS["falador_square"]["exits"]["park"] = "falador_park"
ROOMS["falador_square"]["desc"] += " Falador Park lies north ('park')."
REGIONS.update({"falador_park": "Falador", "mole_lair": "Falador"})
# --- High runecrafting altars -------------------------------------------------
RUNECRAFT.update(
    {"chaos rune": (35, 8.5), "nature rune": (44, 9), "law rune": (54, 9.5), "death rune": (65, 10)}
)
ROOMS["chaos_temple"]["altar"] = "chaos"  # the temple earns its name
ROOMS["chaos_temple"]["desc"] += (
    " The blood-stained altar also binds essence into chaos runes ('craftrune')."
)
ROOMS.update(
    {
        "nature_altar": dict(
            name="Nature Altar",
            desc="A living shrine deep in the Karamja jungle, vines coiling "
            "over ancient stone. ('craftrune' with rune essence)",
            exits={"out": "brimhaven"},
            altar="nature",
            members=True,
        ),
        "law_altar": dict(
            name="Law Altar",
            desc="A wind-swept holy islet off Catherby's shore, humming with "
            "order. ('craftrune' with rune essence)",
            exits={"boat": "catherby"},
            altar="law",
            members=True,
        ),
        "death_altar": dict(
            name="Death Altar",
            desc="A lightless crypt beneath Paterdomus where the air itself "
            "feels thin. ('craftrune' with rune essence)",
            exits={"up": "paterdomus"},
            altar="death",
            members=True,
            qlock=(
                "priest_in_peril",
                ("complete",),
                "Drezel bars the crypt stair. (Quest: Priest in Peril)",
            ),
        ),
    }
)
ROOMS["brimhaven"]["exits"]["altar"] = "nature_altar"
ROOMS["brimhaven"]["desc"] += " A vine-choked shrine glows in the jungle ('altar')."
ROOMS["catherby"]["exits"]["islet"] = "law_altar"
ROOMS["catherby"]["desc"] += " A ferryman poles out to a holy islet ('islet')."
ROOMS["paterdomus"]["exits"]["crypt"] = "death_altar"
REGIONS.update({"nature_altar": "Karamja", "law_altar": "Kandarin", "death_altar": "Morytania"})
# --- Wilderness agility course (level 52; great xp, real teeth) ---------------
ROOMS.update(
    {
        "wilderness_course": dict(
            name="Wilderness Agility Course",
            desc="A gauntlet of rope swings and log balances strung over a "
            "ravine in the wastes. Only the sure-footed survive. "
            "('agility' to run a lap)",
            exits={"south": "deep_wilderness"},
            agility_course=(52, 48, 9),
        )
    }
)
ROOMS["deep_wilderness"]["exits"]["course"] = "wilderness_course"
ROOMS["deep_wilderness"]["desc"] += (
    " Ropes and logs of an agility course sway over a ravine ('course')."
)
REGIONS["wilderness_course"] = "Wilderness"
# --- Slayer rewards (Vannaka trades slayer points) ------------------------------
add_item(
    "slayer helmet",
    50000,
    members=True,
    equip={
        "dstab": 30,
        "dslash": 32,
        "dcrush": 27,
        "dmagic": -1,
        "drange": 30,
        "slot": "head",
        "req": {"defence": 10},
    },
)

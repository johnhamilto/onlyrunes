"""The Giant Mole, and Falador Park above its lair."""

from __future__ import annotations

import random

from onlyrunes.content.art.giant_mole import MOLE_ART
from onlyrunes.content.bosses.common import add_boss, drains, frames
from onlyrunes.core.player import Player
from onlyrunes.core.tables import REGIONS, ROOMS, Monster, add_item
from onlyrunes.core.term import say
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.status import end_monster_turn

# --- The Giant Mole beneath Falador Park -----------------------------------------
add_item("mole claw", 3500)
add_item("mole skin", 1500)


MOLE_ATTACKS = [
    {
        "label": "a raking claw swipe",
        "verb": "lashes out with",
        "color": ("brown", "bold"),
        "builder": frames((MOLE_ART, "brown", "bold")),
        "mult": 1.2,
        "w": 4,
        "atype": "slash",
    },
    {
        "label": "a spray of blinding dirt",
        "verb": "kicks up",
        "color": ("byellow",),
        "builder": frames((MOLE_ART, "byellow")),
        "mult": 0.8,
        "w": 2,
        "atype": "ranged",
        "effect": drains("attack", 2, "Dirt sprays into your eyes! (-2 attack)", "bblue"),
    },
    {
        "label": "a burrowing charge from below",
        "verb": "erupts in",
        "color": ("brown", "bold"),
        "builder": frames((MOLE_ART, "brown")),
        "mult": 1.4,
        "w": 2,
        "atype": "crush",
    },
]


def _mole_take_turn(p: Player, m: Monster) -> str | None:
    if m["cur"] < m["hp"] and random.random() < 0.2:
        heal = random.randint(8, 15)
        m["cur"] = min(m["hp"], m["cur"] + heal)
        say(
            "The Giant Mole burrows away in a spray of soil... and "
            f"resurfaces, refreshed. (+{heal})",
            "brown",
        )
        return end_monster_turn(p)
    return boss_take_turn(p, m, MOLE_ATTACKS)


add_boss(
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
    _mole_take_turn,
    intro=frames((MOLE_ART, "brown"), (MOLE_ART, "byellow"), (MOLE_ART, "brown", "bold")),
    death=frames((MOLE_ART, "brown"), (MOLE_ART, "grey", "dim")),
    art=MOLE_ART,
    members=False,
)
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

"""Count Draynor, the vampyre in Draynor Manor, and Obor, the hill giant."""

from __future__ import annotations

from onlyrunes.content.art.classic_bosses import BAT_CALM, BAT_DIE1, BAT_DIE2, BAT_FANG, OBOR_ART
from onlyrunes.content.bosses.common import drains, frames, moveset
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BOSS_DEATH, BOSS_INTRO, BOSS_TURN, Monster
from onlyrunes.core.term import bar_meter, paint


def _count_lifesteal(p: Player, m: Monster, dmg: int) -> None:
    heal = max(1, dmg // 2)
    m["cur"] = min(m["hp"], m["cur"] + heal)
    print(
        "  "
        + paint(f"The Count drinks your blood and heals {heal}!", "bmagenta")
        + "  "
        + bar_meter(max(m["cur"], 0), m["hp"], 18, fill_color="bred")
    )


# Movesets: each turn picks one (weighted). mult scales the boss's max hit;
# atype is the damage type (vs your defence + prayer); effect fires on a hit.
OBOR_ATTACKS = [
    {
        "label": "his giant club",
        "verb": "smashes down with",
        "color": ("brown", "bold"),
        "builder": frames((OBOR_ART, "gold", "bold"), (OBOR_ART, "byellow", "bold")),
        "mult": 1.4,
        "w": 3,
        "atype": "crush",
    },
    {
        "label": "the ground in a thunderous stomp",
        "verb": "slams",
        "color": ("orange", "bold"),
        "builder": frames((OBOR_ART, "byellow", "bold"), (OBOR_ART, "gold", "bold")),
        "mult": 1.0,
        "w": 2,
        "atype": "crush",
        "effect": drains("defence", 3, "The impact rattles your guard! (-3 defence)", "orange"),
    },
    {
        "label": "a massive boulder",
        "verb": "hurls",
        "color": ("byellow", "bold"),
        "builder": frames((OBOR_ART, "gold", "bold"), (OBOR_ART, "orange", "bold")),
        "mult": 1.1,
        "w": 2,
        "atype": "ranged",
    },
]
COUNT_ATTACKS = [
    {
        "label": "his raking claws",
        "verb": "slashes with",
        "color": ("bred", "bold"),
        "builder": frames((BAT_CALM, "bmagenta"), (BAT_FANG, "bred", "bold")),
        "mult": 1.0,
        "w": 3,
        "atype": "slash",
    },
    {
        "label": "his fangs, drinking deep",
        "verb": "bites with",
        "color": ("bmagenta", "bold"),
        "builder": frames((BAT_FANG, "bmagenta", "bold"), (BAT_FANG, "bred", "bold")),
        "mult": 0.9,
        "w": 2,
        "atype": "stab",
        "effect": _count_lifesteal,
    },
    {
        "label": "a shrieking swarm of bats",
        "verb": "summons",
        "color": ("bmagenta", "bold"),
        "builder": frames((BAT_DIE2, "bmagenta", "bold"), (BAT_DIE2, "bred", "bold")),
        "mult": 0.8,
        "w": 2,
        "atype": "crush",
        "effect": drains(
            "attack",
            2,
            "The swarm claws and screeches — you're disoriented! (-2 attack)",
            "bmagenta",
        ),
    },
]
BOSS_INTRO["count draynor"] = frames(
    (BAT_CALM, "grey"),
    (BAT_FANG, "bred", "bold"),
    (BAT_CALM, "bmagenta"),
    (BAT_FANG, "bred", "bold"),
    (BAT_CALM, "bmagenta", "bold"),
)
BOSS_INTRO["obor"] = frames(
    (OBOR_ART, "byellow"),
    (OBOR_ART, "gold", "bold"),
    (OBOR_ART, "byellow", "bold"),
    (OBOR_ART, "gold", "bold"),
    (OBOR_ART, "byellow", "bold"),
)
BOSS_DEATH["count draynor"] = frames(
    (BAT_DIE1, "bred"), (BAT_DIE1, "grey"), (BAT_DIE2, "bmagenta", "dim")
)
BOSS_DEATH["obor"] = frames((OBOR_ART, "gold"), (OBOR_ART, "brown"), (OBOR_ART, "grey", "dim"))
BOSS_TURN["obor"] = moveset(OBOR_ATTACKS)
BOSS_TURN["count draynor"] = moveset(COUNT_ATTACKS)

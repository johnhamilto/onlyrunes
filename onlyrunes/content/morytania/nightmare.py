"""The Nightmare, who heals twice and puts players to sleep."""

from __future__ import annotations

import random

from onlyrunes.content.art.nightmare import NIGHTMARE_ART
from onlyrunes.content.bosses.common import add_boss, frames
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import paint, say
from onlyrunes.systems.combat.attacks import Attack, moveset

# --- THE NIGHTMARE ----------------------------------------------------------------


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
    Attack(
        label="a husk-handed swipe",
        verb="lashes out with",
        color=("purple", "bold"),
        frames=frames((NIGHTMARE_ART, "purple", "bold")),
        mult=1.2,
        weight=3,
        style="crush",
    ),
    Attack(
        label="a surge of drowning shadow",
        verb="wills forth",
        color=("bmagenta", "bold"),
        frames=frames((NIGHTMARE_ART, "bmagenta", "bold")),
        mult=1.1,
        weight=3,
        style="magic",
    ),
    Attack(
        label="a cloud of grave-spores",
        verb="exhales",
        color=("green",),
        frames=frames((NIGHTMARE_ART, "green")),
        mult=0.8,
        weight=2,
        style="magic",
        effect=_nightmare_spores,
    ),
]


_nightmare_attack = moveset(NIGHTMARE_ATTACKS)


def _nightmare_take_turn(p: Player, m: Monster) -> None:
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
            return
    _nightmare_attack(p, m)


add_boss(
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
    _nightmare_take_turn,
    intro=frames(
        (NIGHTMARE_ART, "grey", "dim"),
        (NIGHTMARE_ART, "purple", "bold"),
        (NIGHTMARE_ART, "bmagenta", "bold"),
    ),
    death=frames((NIGHTMARE_ART, "bmagenta"), (NIGHTMARE_ART, "grey", "dim")),
    art=NIGHTMARE_ART,
)

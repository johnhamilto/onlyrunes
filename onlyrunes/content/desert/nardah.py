"""The blessing of Nardah's fountain, and the duelist of the Duel Arena."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import add_mob
from onlyrunes.core.term import say
from onlyrunes.systems.world.membership import ALTARS


# the Nardah fountain washes away everything
def _nardah_blessing(p: Player) -> None:
    p.hp = p.max_hp
    p.poison = 0
    p.stat_drain = {}
    say(
        "The fountain's blessing washes over you \u2014 wounds, poison and weariness, all gone.",
        "bcyan",
    )


ALTARS["nardah"] = _nardah_blessing
# --- the Duel Arena -----------------------------------------------------------------
add_mob(
    "arena duelist",
    {
        "abonus": 15,
        "atktype": ["slash"],
        "att": 60,
        "cb": 70,
        "dstab": 30,
        "dslash": 30,
        "dcrush": 30,
        "dmagic": 25,
        "drange": 30,
        "def": 50,
        "hp": 70,
        "maxhit": 9,
        "str": 60,
        "weak": "crush",
    },
    [],
    members=True,
    rank="hard",
)

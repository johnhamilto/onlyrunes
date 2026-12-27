"""Tombs of amascut: a raid with a difficulty the player sets."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.core.tables import EFFECT_NOTES, PETS, add_item
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.records.collection_log import LOG_PAGES, log_pages

# Bosses, thresholds, stats and invocation values follow Old School RuneScape,
# with hitpoints, damage and some defences lowered for a turn-based fight. Each boss runs a fixed cycle. Before
# a special it shows a sign (m["tell"]), and the player's next action answers it:
# the right word avoids the damage and costs the attack.
#
# p.raid  the raid in progress, or None: {inv, level, done, solved, puzzle, deaths,
#         points, kit}
# p.toa   {clears, best, inv}: raids finished, best level beaten, last invocations


# --- treasures -----------------------------------------------------------------
def _toa_items() -> None:
    fang = {"slot": "weapon", "astab": 105, "aslash": 75, "str": 103, "req": {"attack": 82}}
    add_item("osmumten's fang", 12_000_000, members=True, equip=fang)
    add_item(
        "tumeken's shadow",
        20_000_000,
        members=True,
        equip={
            "slot": "weapon",
            "amagic": 35,
            "dmagic": 20,
            "two_handed": True,
            "powered": 34,
            "rune_fed": {"soul rune": 2, "chaos rune": 5},
            "req": {"magic": 85},
        },
    )
    for name, value, slot, stats in (
        ("masori mask", 6_000_000, "head", (12, 3, 4, 3, 6, 4, 2)),
        ("masori body", 14_000_000, "body", (43, 37, 35, 38, 25, 33, 4)),
        ("masori chaps", 10_000_000, "legs", (27, 26, 24, 29, 19, 22, 2)),
    ):
        keys = ("arange", "dstab", "dslash", "dcrush", "dmagic", "drange", "rstr")
        add_item(
            name,
            value,
            members=True,
            equip={"slot": slot, **dict(zip(keys, stats)), "req": {"ranged": 80, "defence": 30}},
        )
    add_item("lightbearer", 3_000_000, members=True, equip={"slot": "ring"})
    add_item(
        "elidinis' ward",
        5_000_000,
        members=True,
        equip={
            "slot": "shield",
            "amagic": 25,
            "dmagic": 25,
            "mdmg": 3,
            "prayer": 4,
            "req": {"magic": 80},
        },
    )
    for name, heal in (("honey locust", 20), ("ambrosia", 60)):
        add_item(name, 1, members=True, no_ge=True, heal=heal)


_toa_items()
EFFECT_NOTES.update(
    {
        "osmumten's fang": "stabs roll for accuracy twice, and hit for 15% to 85% of your max",
        "tumeken's shadow": "triples the magic bonuses you wear, or four times inside the Tombs. "
        "Each cast uses 2 soul runes and 5 chaos runes",
        "lightbearer": "special energy comes back twice as fast",
        "honey locust": "raid food. It turns to dust outside the Tombs",
        "ambrosia": "raid food. It also refills prayer and clears poison",
    }
)
SPECIAL_ATTACKS["osmumten's fang"] = {
    "name": "Eviscerate",
    "cost": 25,
    "hits": 1,
    "acc": 1.5,
    "dmg": 1.0,
    "desc": "+50% accuracy, and damage up to your full max hit",
}
#: weight of each unique in the chest, out of 24
TOA_UNIQUES = {
    "osmumten's fang": 7,
    "lightbearer": 7,
    "elidinis' ward": 3,
    "masori mask": 2,
    "masori body": 2,
    "masori chaps": 2,
    "tumeken's shadow": 1,
}
_LOG_PAGES_TOA = "tombs of amascut"
PETS["the wardens"] = "tumeken's guardian"
add_item("tumeken's guardian", 1, members=True, no_ge=True)
EFFECT_NOTES["tumeken's guardian"] = "a pet from the wardens. 'pet guardian' lets it follow you"


# --- the log, and the buttons ------------------------------------------------------------
@log_pages.around
def _toa_log_pages(inner: Callable[..., Any]) -> dict[str, dict[str, Any]]:
    if not LOG_PAGES:
        pets = inner().pop("boss pets")
        total = sum(TOA_UNIQUES.values())
        LOG_PAGES[_LOG_PAGES_TOA] = {
            "section": "raids",
            "from": ["the wardens"],
            "items": {i: [("the wardens", 0.09 * w / total)] for i, w in TOA_UNIQUES.items()},
        }
        LOG_PAGES["boss pets"] = pets
    return LOG_PAGES

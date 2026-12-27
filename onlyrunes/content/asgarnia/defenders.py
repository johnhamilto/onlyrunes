"""Defenders, the cyclopes of the Warriors' Guild that drop them, and the trolls."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import EFFECT_NOTES, add_item, add_mob
from onlyrunes.core.term import say
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.records.collection_log import log_loot
from onlyrunes.systems.records.defenders import (
    DEFENDER_ORDER,
    DEFENDER_TIERS,
    DRAGON_DEFENDER_CHANCE,
)

for _dn, _da, _ds, _dv in DEFENDER_TIERS:
    add_item(
        f"{_dn} defender",
        _dv,
        members=True,
        equip={
            "slot": "shield",
            "astab": _da,
            "aslash": _da,
            "acrush": _da,
            "dstab": _da,
            "dslash": _da,
            "dcrush": _da,
            "str": _ds,
        },
    )
# The last one is rarer, asks for Defence 60 and is never for sale.
DEFENDER_ORDER.append("dragon defender")
add_item(
    "dragon defender",
    100000,
    members=True,
    no_ge=True,
    equip={
        "slot": "shield",
        "astab": 25,
        "aslash": 24,
        "acrush": 23,
        "dstab": 25,
        "dslash": 24,
        "dcrush": 23,
        "str": 6,
        "req": {"defence": 60},
    },
)
EFFECT_NOTES["dragon defender"] = (
    "the best defender the guild has: a rare drop "
    "from its cyclopes once you have found the rune one"
)
EFFECT_NOTES["rune defender"] = (
    "an off-hand blade — attack bonuses in the shield slot; guild cyclopes award each tier in order"
)


def _best_defender(p: Player) -> int:
    """Index of the best defender the player owns anywhere, or -1."""
    best = -1
    for i, d in enumerate(DEFENDER_ORDER):
        if p.has(d) or d in p.equipment.values() or d in p.bank:
            best = i
    return best


@on_kill.listen()
def _cyclops_kill(p: Player, target: str) -> None:
    if target == "cyclops":
        found = p.log_first
        nxt = next(
            (i for i, d in enumerate(DEFENDER_ORDER) if d not in found), _best_defender(p) + 1
        )  # in order; none is ever skipped
        if nxt < len(DEFENDER_ORDER) and random.random() < (
            DRAGON_DEFENDER_CHANCE if DEFENDER_ORDER[nxt] == "dragon defender" else 0.20
        ):
            p.add(DEFENDER_ORDER[nxt])
            log_loot(p, DEFENDER_ORDER[nxt], 1, "cyclops")
            say(f"The cyclops was guarding a {DEFENDER_ORDER[nxt].upper()}!", "gold", "bold")


# --- creatures ---------------------------------------------------------------
add_mob(
    "cyclops",
    {
        "abonus": 15,
        "atktype": ["crush"],
        "att": 50,
        "cb": 56,
        "dstab": 25,
        "dslash": 25,
        "dcrush": 25,
        "dmagic": 10,
        "drange": 25,
        "def": 45,
        "hp": 60,
        "maxhit": 7,
        "str": 50,
        "weak": "stab",
    },
    [("big bones", 1, 1, 1.0), ("coins", 20, 120, 0.7)],
    members=True,
    rank="hard",
)
add_mob(
    "mountain troll",
    {
        "abonus": 20,
        "atktype": ["crush"],
        "att": 60,
        "cb": 69,
        "dstab": 40,
        "dslash": 40,
        "dcrush": 30,
        "dmagic": 20,
        "drange": 40,
        "def": 55,
        "hp": 60,
        "maxhit": 8,
        "str": 65,
        "weak": "slash",
    },
    [
        ("big bones", 1, 1, 1.0),
        ("coins", 20, 150, 0.7),
        ("earth rune", 5, 20, 0.3),
        ("grimy ranarr", 1, 1, 0.04),
    ],
    members=True,
    rank="hard",
)
add_mob(
    "thrower troll",
    {
        "abonus": 25,
        "atktype": ["ranged"],
        "att": 65,
        "cb": 76,
        "dstab": 40,
        "dslash": 40,
        "dcrush": 35,
        "dmagic": 25,
        "drange": 45,
        "def": 60,
        "hp": 64,
        "maxhit": 9,
        "str": 70,
        "weak": "slash",
    },
    [("big bones", 1, 1, 1.0), ("coins", 30, 180, 0.7), ("law rune", 1, 4, 0.15)],
    members=True,
    rank="hard",
)
add_mob(
    "troll general",
    {
        "abonus": 30,
        "atktype": ["crush"],
        "att": 90,
        "cb": 91,
        "dstab": 55,
        "dslash": 55,
        "dcrush": 45,
        "dmagic": 30,
        "drange": 55,
        "def": 75,
        "hp": 90,
        "maxhit": 11,
        "str": 90,
        "weak": "slash",
    },
    [
        ("big bones", 1, 1, 1.0),
        ("coins", 100, 500, 0.9),
        ("nature rune", 5, 15, 0.3),
        ("grimy ranarr", 1, 2, 0.08),
    ],
    members=True,
    rank="elite",
)

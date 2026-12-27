"""Cooking raw food on a range or a fire."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player, cape_perk, house_perk
from onlyrunes.core.tables import COOK_XP, RAW_TO_COOKED, ROOMS, command
from onlyrunes.core.term import clamp, say


# --- processing -----------------------------------------------------------
def _has_fire(p: Player) -> bool:
    f = p.fire
    return bool(f and f["room"] == p.location and f["left"] > 0)


@command("cook", repeats=True)
def cmd_cook(p: Player, arg: str) -> bool | None:
    r = ROOMS[p.location]
    if not (r.get("range") or r.get("fire") or _has_fire(p) or house_perk(p, "kitchen range")):
        say(
            "You need a cooking range or a fire ('light logs' with a "
            "tinderbox — or 'goto range' finds a kitchen)."
        )
        return None
    raw = arg.strip().lower()
    cookable = [i for i in p.inventory if i in RAW_TO_COOKED]
    if not raw:
        if not cookable:
            say("You have nothing to cook.")
            return None
        raw = cookable[0]
    if raw not in RAW_TO_COOKED:
        say(f"You can't cook {raw}.")
        return None
    if not p.has(raw):
        say(f"You have no {raw}.")
        return None
    cooked, burnt, req = RAW_TO_COOKED[raw]
    p.take(raw)
    if p.lvl("cooking") < req:
        say(f"You need cooking level {req} for that.")
        p.add(raw)
        return None
    burn_chance = clamp(0.55 - (p.lvl("cooking") - req) * 0.03, 0.02, 0.55)
    if p.equipment.get("gloves") == "cooking gauntlets":
        burn_chance = max(0.02, burn_chance - 0.15)  # steady, heatproof hands
    if cape_perk(p, "cooking") or random.random() > burn_chance:
        p.add(cooked)
        say(f"You cook the {raw} into {cooked}.")
        p.gain_xp("cooking", COOK_XP[raw])
        return True
    p.add(burnt)
    say(f"Oops! You burn the {raw}.")
    return False

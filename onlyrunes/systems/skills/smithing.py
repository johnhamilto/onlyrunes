"""Smelting ore into bars, and smithing bars into gear."""

from __future__ import annotations

import random
from collections.abc import Callable

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, cape_perk, house_perk, wears_ring
from onlyrunes.core.tables import ITEMS, ROOMS, SMELT, SMITH_BARS, SMITH_METAL_LVL, command
from onlyrunes.core.term import an, say
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.skills.tools import smith_level


def smelt_needs(p: Player, bar: str) -> dict[str, int]:
    """The ores for a bar: half the coal with the smithing cape's perk."""
    return {
        o: (q + 1) // 2 if o == "coal" and cape_perk(p, "smithing") else q
        for o, q in SMELT[bar][0].items()
    }


@command("smelt", repeats=True)
def cmd_smelt(p: Player, arg: str) -> bool | None:
    r = room_view(p)
    if not r.get("furnace"):
        say("You need a furnace. ('goto furnace' knows the way.)")
        return None
    bar = arg.strip().lower()
    if not bar.endswith("bar"):
        bar = bar + " bar" if bar else ""
    if bar not in SMELT:
        say("Smeltable bars: " + ", ".join(SMELT))
        return None
    _ores, req, xp = SMELT[bar]
    ores = smelt_needs(p, bar)
    if p.lvl("smithing") < req:
        say(f"You need smithing level {req} to smelt {bar}.")
        return None
    for ore, q in ores.items():
        if not p.has(ore, q):
            say(f"You need {q}x {ore}.")
            return None
    for ore, q in ores.items():
        p.take(ore, q)
    # iron has a 50% chance to fail (a ring of forging never fails)
    if bar == "iron bar" and not wears_ring(p, "ring of forging") and random.random() < 0.5:
        say("The iron ore is too impure — the bar is ruined.")
        p.gain_xp("smithing", xp // 4)
        return False
    p.add(bar)
    say(f"You smelt {an(bar)}.")
    if house_perk(p, "forge") and random.random() < 0.10:
        p.add(bar)
        say("The forge gives you a second one.", "bgreen")
    p.gain_xp("smithing", xp)
    return True


SMITH_SPECIAL: dict[
    str, Callable[[Player, str], bool | None]
] = {}  # word in the name -> its own recipe


@command("smith", repeats=True)
@extensible
def cmd_smith(p: Player, arg: str) -> bool | None:
    r = ROOMS[p.location]
    if not (r.get("anvil") or house_perk(p, "workbench")):
        say("You need an anvil. ('goto anvil' knows the way.)")
        return None
    if not p.find_tool("hammer"):
        say("You need a hammer.")
        return None
    arg = arg.strip().lower()
    for word, forge in SMITH_SPECIAL.items():
        if word in arg:
            return forge(p, arg)
    parts = arg.split()
    if len(parts) < 2:
        say("Smith what? e.g. 'smith iron platebody'. Items: " + ", ".join(SMITH_BARS))
        return None
    metal = parts[0]
    item_type = " ".join(parts[1:])
    if metal not in SMITH_METAL_LVL or item_type not in SMITH_BARS:
        say(f"Metals: {', '.join(SMITH_METAL_LVL)}. Items: {', '.join(SMITH_BARS)}")
        return None
    nbars = SMITH_BARS[item_type]
    bar = f"{metal} bar"
    result = f"{metal} {item_type}"
    base_lvl = SMITH_METAL_LVL[metal]
    req = smith_level(metal, item_type)
    if p.lvl("smithing") < req:
        say(f"You need smithing level {req} to smith {an(result)}.")
        return None
    if not p.has(bar, nbars):
        say(f"You need {nbars}x {bar}.")
        return None
    if result not in ITEMS:
        say(f"You don't know how to smith {an(result)}.")
        return None
    p.take(bar, nbars)
    if house_perk(p, "forge") and random.random() < 0.10:
        p.add(bar)
        say("The forge saves you a bar.", "bgreen")
    p.add(result)
    say(f"You hammer out {an(result)}.")
    p.gain_xp("smithing", nbars * (12 + base_lvl // 3))
    return True

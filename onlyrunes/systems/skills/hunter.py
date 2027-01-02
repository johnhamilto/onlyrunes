"""Hunter: setting traps for creatures and checking them later."""

from __future__ import annotations

import random
from collections import Counter
from typing import NamedTuple

from onlyrunes.core.player import Player, cape_perk
from onlyrunes.core.tables import ROOMS, command
from onlyrunes.core.term import an, clamp, say

# Buy traps at the Feldip Hunting Grounds south of Ardougne, 'settrap' for a
# creature, adventure a while, and 'check' your traps. More levels = more
# simultaneous traps.


class Prey(NamedTuple):
    trap: str
    level: int
    spring: int  # actions until it springs
    xp: int
    loot: dict[str, int]
    ground: str = "feldip_hills"
    used_up: bool = False  # a pit is dug anew each time


#: levels and XP are Old School's; how long a trap takes is this game's own
HUNT: dict[str, Prey] = {
    "crimson swift": Prey("bird snare", 1, 12, 34, {"raw bird meat": 1, "feather": 8}),
    "copper longtail": Prey("bird snare", 9, 12, 61, {"raw bird meat": 1, "feather": 12}),
    "barb-tailed kebbit": Prey("box trap", 33, 16, 168, {"kebbit spike": 2}),
    "grey chinchompa": Prey("box trap", 53, 18, 198, {"chinchompa": 1}),
    "red chinchompa": Prey("box trap", 63, 20, 265, {"red chinchompa": 1}),
    "sunlight antelope": Prey(
        "logs",
        72,
        20,
        380,
        {
            "sunlight antelope antler": 1,
            "raw sunlight antelope": 1,
            "sunlight antelope fur": 1,
            "big bones": 1,
        },
        "avium_savannah",
        True,
    ),
    "black chinchompa": Prey(
        "box trap", 73, 20, 315, {"black chinchompa": 1}, "wilderness_hunting"
    ),
    "moonlight antelope": Prey(
        "logs",
        91,
        20,
        450,
        {
            "moonlight antelope antler": 1,
            "raw moonlight antelope": 1,
            "moonlight antelope fur": 1,
            "big bones": 1,
        },
        "avium_savannah",
        True,
    ),
}
GROUNDS = sorted({prey.ground for prey in HUNT.values()})
#: clothes of spotted fur: how much they add to the chance of a catch
CAMOUFLAGE = {"spotted cape": 0.05, "spottier cape": 0.10}


def prey_here(room: str) -> dict[str, Prey]:
    return {name: prey for name, prey in HUNT.items() if prey.ground == room}


def catch_chance(p: Player, level: int) -> float:
    """For a trap or a falcon."""
    cape = CAMOUFLAGE.get(p.equipment.get("cape") or "", 0)
    return clamp(0.45 + (p.lvl("hunter") - level) * 0.015 + cape, 0.45, 0.95)


def _trap_slots(p: Player) -> int:
    return 1 + cape_perk(p, "hunter") + p.lvl("hunter") // 20  # 1 at lvl 1 -> 5 at 80+


def hunter_gate(p: Player) -> bool:
    if not p.members:
        say("Hunter is a members skill. Type 'membership' to unlock it.", "bmagenta")
        return False
    return True


def ground_name(room: str) -> str:
    return str(ROOMS[room]["name"])


@command("settrap", "trap", repeats=("settrap",))
def cmd_settrap(p: Player, arg: str) -> bool | None:
    if not hunter_gate(p):
        return None
    here = prey_here(p.location)
    if not here:
        say("Traps go in hunting grounds: " + ", ".join(map(ground_name, GROUNDS)) + ".", "grey")
        return None
    want = arg.strip().lower()
    creature = next((c for c in here if want and want in c), None)
    if not creature:
        elsewhere = next((c for c in HUNT if want and want in c), None)
        if elsewhere:
            say(f"The {elsewhere} lives at {ground_name(HUNT[elsewhere].ground)}.", "byellow")
            return None
        say(
            "Trap what? " + "; ".join(f"{c} (lvl {v.level}, {v.trap})" for c, v in here.items()),
            "bcyan",
        )
        return None
    prey = HUNT[creature]
    if p.lvl("hunter") < prey.level:
        say(f"You need hunter level {prey.level} for {creature}s.", "byellow")
        return None
    if not p.has(prey.trap):
        where = "to cover the pit" if prey.used_up else "(sold in Feldip)"
        what = prey.trap if prey.trap.endswith("s") else an(prey.trap)
        say(f"You need {what} {where}.", "byellow")
        return None
    traps = p.traps
    if len(traps) >= _trap_slots(p):
        say(
            f"You can only manage {_trap_slots(p)} trap(s) at your level — "
            "'check' the ones you have.",
            "byellow",
        )
        return None
    p.take(prey.trap)
    slot = str(max([int(k) for k in traps] + [0]) + 1)
    traps[slot] = {"creature": creature, "at": p.actions}
    how = "cover a spiked pit" if prey.used_up else f"set the {prey.trap}"
    say(f"You {how} for {an(creature)}. Give it ~{prey.spring} actions, then 'check'.", "orange")
    p.gain_xp("hunter", max(3, prey.xp // 8))
    return True


@command("check", "checktraps", "traps")
def cmd_checktraps(p: Player, _a: str) -> bool | None:
    if not hunter_gate(p):
        return None
    if not p.traps:
        say("You have no traps set. ('settrap' at a hunting ground)", "grey")
        return None
    here = [
        s for s in sorted(p.traps, key=int) if HUNT[p.traps[s]["creature"]].ground == p.location
    ]
    away = Counter(HUNT[t["creature"]].ground for t in p.traps.values())
    away.pop(p.location, None)
    for room, n in away.items():
        say(f"{n} of your traps {'is' if n == 1 else 'are'} at {ground_name(room)}.", "grey")
    for slot in here:
        _check(p, slot)
    return True if here else None


def _check(p: Player, slot: str) -> None:
    creature = p.traps[slot]["creature"]
    prey = HUNT[creature]
    left = prey.spring - (p.actions - p.traps[slot]["at"])
    if left > 0:
        trap = "pit" if prey.used_up else prey.trap
        say(f"  The {trap} for the {creature} hasn't sprung yet (~{left} actions).", "byellow")
        return
    del p.traps[slot]
    if not prey.used_up:
        p.add(prey.trap)
    if random.random() >= catch_chance(p, prey.level):
        after = "" if prey.used_up else " You reset the pieces."
        say(f"  The {creature} got away.{after}", "grey")
        return
    for item, n in prey.loot.items():
        p.add(item, n)
    got = ", ".join(f"{n}x {item}" for item, n in prey.loot.items())
    say(f"  Caught {an(creature)}! ({got})", "bgreen")
    p.gain_xp("hunter", prey.xp)

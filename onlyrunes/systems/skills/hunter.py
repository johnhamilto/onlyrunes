"""Hunter: setting traps for creatures and checking them later."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player, cape_perk
from onlyrunes.core.tables import command
from onlyrunes.core.term import an, clamp, say

# Buy traps at the Feldip Hunting Grounds south of Ardougne, 'settrap' for a
# creature, adventure a while, and 'check' your traps. More levels = more
# simultaneous traps.

# creature -> (trap item, level, actions to spring, catch xp, {loot: qty})
HUNT: dict[str, tuple[str, int, int, int, dict[str, int]]] = {
    "crimson swift": ("bird snare", 1, 12, 34, {"raw bird meat": 1, "feather": 8}),
    "copper longtail": ("bird snare", 9, 12, 61, {"raw bird meat": 1, "feather": 12}),
    "barb-tailed kebbit": ("box trap", 33, 16, 168, {"kebbit spike": 2}),
    "grey chinchompa": ("box trap", 53, 18, 198, {"chinchompa": 1}),
    "red chinchompa": ("box trap", 63, 20, 265, {"red chinchompa": 1}),
}


def _trap_slots(p: Player) -> int:
    return 1 + cape_perk(p, "hunter") + p.lvl("hunter") // 20  # 1 at lvl 1 -> 5 at 80+


def _hunter_gate(p: Player) -> bool:
    if not p.members:
        say("Hunter is a members skill. Type 'membership' to unlock it.", "bmagenta")
        return False
    return True


@command("settrap", "trap")
def cmd_settrap(p: Player, arg: str) -> bool | None:
    if not _hunter_gate(p):
        return None
    if p.location != "feldip_hills":
        say("The hunting grounds are south of Ardougne.", "grey")
        return None
    want = arg.strip().lower()
    creature = next((c for c in HUNT if want and want in c), None)
    if not creature:
        say(
            "Trap what? " + "; ".join(f"{c} (lvl {v[1]}, {v[0]})" for c, v in HUNT.items()), "bcyan"
        )
        return None
    trap, lvl, spring, xp, loot = HUNT[creature]
    if p.lvl("hunter") < lvl:
        say(f"You need hunter level {lvl} for {creature}s.", "byellow")
        return None
    if not p.has(trap):
        say(f"You need {an(trap)} (sold here).", "byellow")
        return None
    traps = p.traps
    if len(traps) >= _trap_slots(p):
        say(
            f"You can only manage {_trap_slots(p)} trap(s) at your level — "
            "'check' the ones you have.",
            "byellow",
        )
        return None
    p.take(trap)
    slot = str(max([int(k) for k in traps] + [0]) + 1)
    traps[slot] = {"creature": creature, "at": p.actions}
    p.traps = traps
    say(
        f"You set the {trap} for {an(creature)}. Give it ~{spring} actions, then 'check'.", "orange"
    )
    p.gain_xp("hunter", max(3, xp // 8))
    return True


@command("check", "checktraps", "traps")
def cmd_checktraps(p: Player, _a: str) -> bool | None:
    if not _hunter_gate(p):
        return None
    traps = p.traps
    if not traps:
        say("You have no traps set. ('settrap' at the Feldip Hunting Grounds)", "grey")
        return None
    if p.location != "feldip_hills":
        say(
            f"Your {len(traps)} trap(s) are at the Feldip Hunting Grounds — "
            "go there to 'check' them.",
            "grey",
        )
        return None
    for slot in sorted(traps, key=int):
        info = traps[slot]
        creature = info["creature"]
        trap, lvl, spring, xp, loot = HUNT[creature]
        elapsed = p.actions - info["at"]
        if elapsed < spring:
            say(
                f"  The {trap} for the {creature} hasn't sprung yet (~{spring - elapsed} actions).",
                "byellow",
            )
            continue
        del traps[slot]
        chance = clamp(0.45 + (p.lvl("hunter") - lvl) * 0.015, 0.45, 0.95)
        if random.random() < chance:
            got = ", ".join(f"{q}x {i}" for i, q in loot.items())
            for i, q in loot.items():
                p.add(i, q)
            p.add(trap)  # trap recovered
            say(f"  Caught {an(creature)}! ({got})", "bgreen")
            p.gain_xp("hunter", xp)
        else:
            p.add(trap)
            say(f"  The {creature} sprang the trap and escaped. You reset the pieces.", "grey")
    return True

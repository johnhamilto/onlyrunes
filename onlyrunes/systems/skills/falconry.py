"""Falconry at Piscatoris: send Matthias's falcon after kebbits for their fur."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import say
from onlyrunes.systems.skills.hunter import catch_chance, hunter_gate

FALCON_ROOM = "piscatoris_falconry"
GLOVE = "falconer's glove"
#: kebbit -> (Hunter level, XP, fur)
FALCONRY: dict[str, tuple[int, int, str]] = {
    "spotted kebbit": (43, 104, "spotted kebbit fur"),
    "dark kebbit": (57, 132, "dark kebbit fur"),
    "dashing kebbit": (69, 156, "dashing kebbit fur"),
}


@command("falcon", repeats=True)
def cmd_falcon(p: Player, arg: str) -> bool | None:
    """Send the falcon after a kebbit: alone, the best that you can catch."""
    if not hunter_gate(p):
        return None
    if p.location != FALCON_ROOM:
        say("Matthias keeps his falcons at Piscatoris, north of the Fishing Guild.", "grey")
        return None
    level = p.lvl("hunter")
    want = arg.strip().lower()
    can = [k for k, (lvl, _xp, _fur) in FALCONRY.items() if level >= lvl]
    target = next((k for k in FALCONRY if want in k), None) if want else (can[-1] if can else None)
    if not target:
        say("Kebbits here: " + ", ".join(f"{k} {v[0]}" for k, v in FALCONRY.items()) + ".", "bcyan")
        return None
    lvl, xp, fur = FALCONRY[target]
    if level < lvl:
        say(f"You need hunter level {lvl} for the {target}.", "byellow")
        return None
    if not p.has(GLOVE):
        say(f"Matthias lends a falcon to anyone with a {GLOVE}. He sells them. ('shop')", "byellow")
        return None
    if random.random() >= catch_chance(p, lvl):
        say(f"The falcon stoops and misses. The {target} is gone.", "grey")
        return False
    p.add(fur)
    say(f"The falcon pins the {target}, and you take its fur.", "bgreen")
    p.gain_xp("hunter", xp)
    return True

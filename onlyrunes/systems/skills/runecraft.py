"""Runecrafting at an altar, or at the one in your house."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, house_perk
from onlyrunes.core.tables import RUNECRAFT, command
from onlyrunes.core.term import say
from onlyrunes.systems.house.upgrades import room_view


@command("craftrune", repeats=True)
@extensible
def cmd_craftrune(p: Player, arg: str) -> bool | None:
    r = room_view(p)
    altar = r.get("altar")
    if house_perk(p, "rune altar"):  # any rune you know; best by default
        want = arg.strip().lower()
        known = [x for x in RUNECRAFT if p.lvl("runecrafting") >= RUNECRAFT[x][0] and want in x]
        if not known:
            say(
                "You can't craft that rune yet. You know: "
                + ", ".join(x for x in RUNECRAFT if p.lvl("runecrafting") >= RUNECRAFT[x][0])
                + ".",
                "byellow",
            )
            return None
        altar = max(known, key=lambda x: RUNECRAFT[x][0])[:-5]
    if not altar:
        say("You need a runecrafting altar.")
        return None
    rune = altar + " rune"
    if rune not in RUNECRAFT:
        say("You can't craft that rune here.")
        return None
    if not p.has("rune essence"):
        say("You need rune essence.")
        return None
    req, xp = RUNECRAFT[rune]
    if p.lvl("runecrafting") < req:
        say(f"You need runecrafting level {req}.")
        return None
    n = min(28, p.count("rune essence"))  # an inventory at a time
    p.take("rune essence", n)
    mult = 1 + min(2, max(0, (p.lvl("runecrafting") - req) // 11))
    p.add(rune, mult * n)
    say(
        f"You bind {n} essence into {mult * n}x {rune}."
        + (f" (Your mastery draws x{mult} runes from each essence!)" if mult > 1 else "")
    )
    p.gain_xp("runecrafting", xp * n)
    return True

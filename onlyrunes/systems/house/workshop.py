"""Lets 'build' make the house upgrades as well as furniture."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.player import Player, has_upgrade
from onlyrunes.core.tables import HOUSE_UPGRADES
from onlyrunes.core.term import banner, say, session
from onlyrunes.systems.house.building import FURNITURE, cmd_build
from onlyrunes.systems.house.upgrades import plank_xp, upgrade_short


@cmd_build.around
def _workshop_build(inner: Callable[..., bool | None], p: Player, arg: str) -> bool | None:
    want = arg.strip().lower()
    name = want if want in HOUSE_UPGRADES else None
    if want and not name and not any(want in f for f in FURNITURE):
        name = next((n for n in HOUSE_UPGRADES if want in n), None)
    if not name:
        r = inner(p, arg)
        if not want and not session.quiet and p.location == "your_house":
            say("  'upgrades' lists twenty bigger projects.", "grey")
        return r
    if not p.members or p.location != "your_house":
        return inner(p, "crude chair")  # says why not
    if has_upgrade(p, name):
        say(f"You already have the {name}.", "grey")
        return None
    need, short = upgrade_short(p, name)
    if need or short:
        say(f"For the {name} you still need: " + ", ".join(need + short) + ".", "byellow")
        return None
    if not p.find_tool("hammer"):
        say("You need a hammer.", "byellow")
        return None
    _lvl, _skills, mats, xp, perk = HOUSE_UPGRADES[name]
    for i, q in mats.items():
        p.take(i, q)
    p.house.append(name)
    if name == "bird table":
        p.home["nests_at"] = p.actions
    if not session.quiet:
        banner(f"Built: {name}", color="gold", line_color="brown")
    say(f"Now you have: {perk}.", "bgreen")
    p.gain_xp("construction", plank_xp(p, xp))
    return True

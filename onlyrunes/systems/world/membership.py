"""Membership, which opens the members' areas and skills, and the table of altars."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import banner, say


@command("membership")
def cmd_membership(p: Player, arg: str) -> None:
    arg = arg.strip().lower()
    if arg in ("off", "cancel"):
        p.members = False
        say("Membership disabled. Members areas are locked again.", "grey")
        return
    if p.members:
        say("You are already a member! Members areas and skills are unlocked.", "bmagenta")
        return
    p.members = True
    banner("MEMBERSHIP UNLOCKED", color="bmagenta", line_color="magenta")
    say(
        "Welcome, member! You can now reach members areas (Deep Dungeon, the "
        "King Black Dragon's lair) and train members skills (thieving, "
        "agility). This tribute game grants it free.",
        "bmagenta",
    )
    say("(Type 'membership off' to disable members content.)", "grey")


ALTARS: dict[str, Callable[[Player], None]] = {}  # room -> what else its altar does

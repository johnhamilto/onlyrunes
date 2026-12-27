"""Agility: laps of a course, or rooftops one obstacle at a time."""

from __future__ import annotations

import random

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, command
from onlyrunes.core.term import clamp, say, session
from onlyrunes.systems.combat.defeat import handle_death

# The plain course, where a room has no numbers of its own: (level, xp a lap, fall damage)
AGILITY_COURSE = (1, 8, 2)


@command("agility", "lap", "course", repeats=True)
@extensible
def cmd_agility(p: Player, arg: str) -> bool | None:
    if not p.members:
        say("Agility is a members skill. Type 'membership' to unlock it.", "bmagenta")
        return None
    course = ROOMS[p.location].get("agility_course")
    if not course:
        say("You need an agility course (the one at Barbarian Village).")
        return None
    lvl, xp, dmg, *more = AGILITY_COURSE if course is True else course
    laps = more[0] if more else 1  # obstacles in a lap
    if p.lvl("agility") < lvl:
        say(f"You need agility level {lvl} for this course.", "byellow")
        return None
    last_course, done = p.lap
    n = done + 1 if last_course == p.location else 1
    p.lap = (p.location, n % laps)
    where = f"obstacle {n} of {laps}" if laps > 1 else "the course"
    if laps > 1:
        session.step_note = "lap done" if n == laps else f"{n}/{laps}"
    if random.random() < clamp(0.6 + p.lvl("agility") * 0.01, 0.6, 0.97):
        say(f"You clear {where}" + (" and finish a clean lap!" if n == laps else "."), "bgreen")
        p.gain_xp("agility", xp)
        return True
    p.hp = max(0, p.hp - dmg)
    say(
        f"You slip on {where} and take {dmg} damage, but pick yourself up. "
        f"(HP: {max(p.hp, 0)}/{p.max_hp})",
        "bred",
    )
    p.gain_xp("agility", xp / 2)
    if p.hp <= 0:
        handle_death(p)
    return True  # a lap, even if a poor one

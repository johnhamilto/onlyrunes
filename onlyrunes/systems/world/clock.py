"""Time: one tick for every action."""

from __future__ import annotations

import random

from onlyrunes.core.hooks import Event
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.core.term import paint, say

time_passes: Event[[Player]] = Event()  # one action's worth of time


def pass_time(p: Player) -> None:
    p.actions += 1
    time_passes(p)


@time_passes.listen(order=20)
def _recover(p: Player) -> None:
    """Special energy and hitpoints come back slowly, out of combat, but nothing
    recovers under the desert sun."""
    if p.combat is not None:
        return
    if p.spec_energy < 100:
        quick = p.equipment.get("ring") == "lightbearer"
        p.spec_energy = min(100, p.spec_energy + (20 if quick else 10))
    if 0 < p.hp < p.max_hp and not ROOMS[p.location].get("desert") and not p.contest:
        p.hp += 1


@time_passes.listen(order=30)
def _desert_sun(p: Player) -> None:
    if not ROOMS[p.location].get("desert"):
        return
    p.heat += 1
    if p.heat < 8:
        return
    p.heat = 0
    if p.has("waterskin"):
        p.take("waterskin")
        say(
            f"You take a pull from a waterskin against the heat. ({p.count('waterskin')} left)",
            "bcyan",
        )
        return
    dmg = min(random.randint(2, 4), max(0, p.hp - 1))
    if dmg > 0:
        p.hp -= dmg
        print(
            "  "
            + paint(
                f"The desert sun sears you for {dmg}! (carry waterskins — Shantay sells them)",
                "orange",
            )
        )


@time_passes.listen(order=40)
def _campfire_burns(p: Player) -> None:
    if not p.fire:
        return
    p.fire["left"] -= 1
    if p.fire["left"] <= 0:
        room, p.fire = p.fire["room"], None
        if p.location == room:
            say("Your fire burns down to embers.", "grey")

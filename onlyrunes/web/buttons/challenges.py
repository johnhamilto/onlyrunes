"""Buttons for courses, wave fights and the Barrows."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.core.buttons import Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BROTHERS
from onlyrunes.systems.combat.boss_access import boss_auto_block
from onlyrunes.systems.house.upgrades import room_view


@room_buttons(order=50)
def _waves(p: Player) -> Iterator[Group]:
    room = room_view(p)
    if room.get("agility_course"):
        yield Group("obstacle course", "gather", [("Run a lap", "agility")])
    for flag, name, wave in (
        ("fight_caves", "the Fight Caves", p.cave_wave),
        ("inferno", "the Inferno", p.inferno_wave),
    ):
        if room.get(flag) and wave:
            yield Group(f"wave {wave}", "monster", [("Next wave", "next")])
        elif room.get(flag):
            yield Group(name, "monster", [("Challenge", "challenge")])


@room_buttons(order=70)
def _barrows(p: Player) -> Iterator[Group]:
    if not room_view(p).get("barrows"):
        return
    left = [brother for brother in BROTHERS if brother not in p.barrows]
    if not left:
        yield Group("the crypt chest", "gather", [("Loot chest", "loot")])
        return
    buttons = [(f"Dig ({left[0].split(' ')[0]})", "dig")]
    if not any(boss_auto_block(p, brother) for brother in left):
        buttons.append(("Auto", "dig auto"))
    yield Group(f"burial mounds ({len(left)} left)", "monster", buttons)

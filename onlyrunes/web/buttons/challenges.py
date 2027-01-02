"""Buttons for courses, wave fights and the Barrows."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.core.buttons import Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BROTHERS
from onlyrunes.systems.combat.boss_access import boss_auto_block
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.skills.rogues_den import DEN, MAZE
from onlyrunes.systems.skills.trails import choices, on_trail


@room_buttons(order=50)
def _waves(p: Player) -> Iterator[Group]:
    room = room_view(p)
    if room.get("agility_course"):
        yield Group(
            "obstacle course",
            "thing",
            ["agility"],
            words=("rooftop course", "agility course", "course"),
        )
    for flag, name, wave in (
        ("fight_caves", "the Fight Caves", p.cave_wave),
        ("inferno", "the Inferno", p.inferno_wave),
    ):
        if room.get(flag) and wave:
            yield Group(f"wave {wave}", "npc", ["next"])
        elif room.get(flag):
            yield Group(name, "npc", ["challenge"])


@room_buttons(order=2)
def _rogues(p: Player) -> Iterator[Group]:
    if p.location != DEN or not p.members:
        return
    if on_trail(p, MAZE):
        yield Group("maze", "thing", [(c, f"maze {c}") for c in choices(p)])
        return
    yield Group("maze", "thing", ["maze"])
    yield Group("safes", "thing", ["crack", "crack all"])


@room_buttons(order=70)
def _barrows(p: Player) -> Iterator[Group]:
    if not room_view(p).get("barrows"):
        return
    left = [brother for brother in BROTHERS if brother not in p.barrows]
    if not left:
        yield Group("the crypt chest", "thing", ["loot"], words=("chest",))
        return
    buttons = [(f"dig ({left[0].split(' ')[0]})", "dig")]
    if not any(boss_auto_block(p, brother) for brother in left):
        buttons.append(("dig auto", "dig auto"))
    yield Group("burial mounds", "npc", [*buttons], f"{len(left)} left", ("mounds",))

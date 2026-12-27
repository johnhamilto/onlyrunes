"""Buttons for the Tombs of Amascut: the lobby, the puzzles, the vault."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

from onlyrunes.content.toa.puzzles import BABOONS, puzzle
from onlyrunes.content.toa.raid import toa_level
from onlyrunes.content.toa.state import TOA_AUTO_CLEARS, raid, toa
from onlyrunes.core.buttons import Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.systems.quests.journal import quest_stage


def _mirrors(state: dict[str, Any]) -> list[Group]:
    return [
        Group(
            "mirrors",
            "service",
            [
                (f"{name.upper()} {mirror[2]}", f"turn {name}")
                for name, mirror in state["mirrors"].items()
            ],
        )
    ]


def _tiles(state: dict[str, Any]) -> list[Group]:
    return [
        Group(
            "tiles",
            "service",
            [(f"{n}{'*' if state['lit'][n - 1] else ''}", f"press {n}") for n in range(1, 10)],
        )
    ]


def _baboons(_state: dict[str, Any]) -> list[Group]:
    return [Group("accuse", "service", [(b.capitalize(), f"accuse {b}") for b in BABOONS])]


def _jars(_state: dict[str, Any]) -> list[Group]:
    jars = [
        Group(
            f"{jar} jar",
            "service",
            [("Fill", f"fill {jar}"), ("Empty", f"empty {jar}"), ("Pour over", f"pour {jar}")],
        )
        for jar in ("small", "big")
    ]
    return [*jars, Group("the palm", "service", [("Water it", "water")])]


_PUZZLES: dict[str, Callable[[dict[str, Any]], list[Group]]] = {
    "het": _mirrors,
    "scabaras": _tiles,
    "apmeken": _baboons,
    "crondis": _jars,
}


@room_buttons(order=0)
def _tombs(p: Player) -> Iterator[Group]:
    if p.location == "toa_lobby":
        yield Group(
            f"raid level {toa_level(toa(p)['inv'])}",
            "service",
            [("Start raid", "raid start"), ("Invocations", "invoke")],
        )
    elif p.location == "jaltevas" and quest_stage(p, "beneath_cursed_sands") == "door":
        yield Group("three dials", "service", [("Look", "dial")])
    elif raid(p):
        yield from _in_the_raid(p)


def _in_the_raid(p: Player) -> Iterator[Group]:
    path, state = puzzle(p)
    if p.location == "toa_nexus":
        yield Group("raid", "service", [("Status", "raid"), ("Leave raid", "raid leave")])
    elif p.location == "toa_vault" and p.raid and p.raid["loot"] == "waiting":
        yield Group("sarcophagus", "service", [("Open", "claim")])
    elif path in _PUZZLES and state:
        yield from _PUZZLES[path](state)
        if toa(p)["clears"] >= TOA_AUTO_CLEARS:
            yield Group("shortcut", "service", [("Solve", "solve")])

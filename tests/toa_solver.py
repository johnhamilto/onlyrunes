"""Solves the four puzzles of the Tombs of Amascut from the raid's own state."""

from __future__ import annotations

import itertools
import json
from collections.abc import Callable
from typing import Any

from onlyrunes.content.toa.puzzles import _baboon_worlds, _light_path, _press
from onlyrunes.core.player import Player

Puzzle = dict[str, Any]
FLIPPED = {"/": "\\", "\\": "/"}


def mirrors_to_turn(puzzle: Puzzle) -> list[str] | None:
    """The mirrors to turn so the light reaches the seal."""
    for turn in itertools.product((False, True), repeat=len(puzzle["mirrors"])):
        turned = json.loads(json.dumps(puzzle))
        names = [name for name, chosen in zip(turned["mirrors"], turn, strict=True) if chosen]
        for name in names:
            turned["mirrors"][name][2] = FLIPPED[turned["mirrors"][name][2]]
        if _light_path(turned)[1] == turned["seal"]:
            return names
    return None


def tiles_to_press(puzzle: Puzzle) -> tuple[int, ...] | None:
    """The fewest tiles that light the whole floor."""
    for count in range(10):
        for tiles in itertools.combinations(range(9), count):
            floor = {"lit": list(puzzle["lit"])}
            for tile in tiles:
                _press(floor, tile)
            if all(floor["lit"]):
                return tiles
    return None


def water_steps(small: int, big: int) -> dict[tuple[int, int], list[str]]:
    """Every pair of amounts two jugs can hold, with the shortest way to each."""
    ways: dict[tuple[int, int], list[str]] = {(0, 0): []}
    todo = [(0, 0)]
    for s, b in todo:
        to_big, to_small = min(s, big - b), min(b, small - s)
        for command, amounts in {
            "fill small": (small, b),
            "fill big": (s, big),
            "empty small": (0, b),
            "empty big": (s, 0),
            "pour small": (s - to_big, b + to_big),
            "pour big": (s + to_small, b - to_small),
        }.items():
            if amounts not in ways:
                ways[amounts] = [*ways[s, b], command]
                todo.append(amounts)
    return ways


def _solve_water(puzzle: Puzzle) -> list[str]:
    ways = water_steps(puzzle["size"]["small"], puzzle["size"]["big"])
    return next([*steps, "water"] for amounts, steps in ways.items() if puzzle["goal"] in amounts)


SOLVERS: dict[str, Callable[[Puzzle], list[str]]] = {
    "het": lambda puzzle: [f"turn {name}" for name in mirrors_to_turn(puzzle) or ()],
    "scabaras": lambda puzzle: [f"press {tile + 1}" for tile in tiles_to_press(puzzle) or ()],
    "apmeken": lambda puzzle: [f"accuse {_baboon_worlds(puzzle)[0]}"],
    "crondis": _solve_water,
}


def solve(p: Player, path: str) -> list[str]:
    """The commands that solve a path's puzzle."""
    return SOLVERS[path](p.raid["puzzle"][path])

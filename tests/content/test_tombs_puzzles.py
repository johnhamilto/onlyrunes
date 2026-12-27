"""The Tombs' four puzzles: always solvable, never solved at the start."""

from __future__ import annotations

import random

import pytest
from toa_solver import mirrors_to_turn, tiles_to_press, water_steps

from onlyrunes.content.toa.puzzles import (
    _WATER_SETS,
    _baboon_worlds,
    _new_baboons,
    _new_light,
    _new_tiles,
)


@pytest.fixture(params=range(60))
def seeded(request):
    random.seed(request.param)


def test_light(seeded):
    puzzle = _new_light()
    assert mirrors_to_turn(puzzle), f"light: {puzzle['mirrors']}"


def test_tiles(seeded):
    assert tiles_to_press(_new_tiles()), "tiles"


def test_baboons(seeded):
    puzzle = _new_baboons()
    assert len(set(_baboon_worlds(puzzle))) == 1, f"baboons: {puzzle}"


@pytest.mark.parametrize(("small", "big", "goals"), _WATER_SETS)
def test_water(small, big, goals):
    reachable = water_steps(small, big)
    assert all(any(goal in amounts for amounts in reachable) for goal in goals), (
        f"water {small} {big}"
    )

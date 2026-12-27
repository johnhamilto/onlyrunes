"""Better tools work faster."""

from __future__ import annotations

import pytest
from helpers import champion, output

from onlyrunes.systems.skills import gathering
from onlyrunes.systems.skills.gathering import cmd_chop, cmd_mine
from onlyrunes.systems.skills.tools import gather_chance


@pytest.fixture
def levels_used(monkeypatch):
    """The skill level each swing of an axe or pickaxe counted as."""
    levels = []

    def spy(level, req):
        levels.append(level)
        return gather_chance(level, req)

    monkeypatch.setattr(gathering, "gather_chance", spy)
    return levels


def test_a_dragon_axe_cuts_as_if_three_levels_higher(levels_used):
    p = champion(room="seers_village")
    output(cmd_chop, p, "maple")
    p.add("dragon axe")
    output(cmd_chop, p, "maple")
    base_lvl, daxe_lvl = levels_used[0], levels_used[-1]
    assert daxe_lvl == base_lvl + 3, (
        f"dragon axe grants +3 effective levels: {base_lvl} -> {daxe_lvl}"
    )


def test_a_dragon_pickaxe_mines_as_if_three_levels_higher(levels_used):
    p = champion(room="shilo_village")
    output(cmd_mine, p, "gem rock")
    p.add("dragon pickaxe")
    output(cmd_mine, p, "gem rock")
    base_lvl, daxe_lvl = levels_used[0], levels_used[-1]
    assert daxe_lvl == base_lvl + 3, f"dragon pickaxe grants +3 mining: {base_lvl} -> {daxe_lvl}"

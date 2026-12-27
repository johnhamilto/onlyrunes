"""Birds' nests fall while you chop, also in the middle of a batch."""

from __future__ import annotations

import random

from helpers import do, output

from onlyrunes.core.player import Player
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.skills.gathering import cmd_chop
from onlyrunes.systems.skills.nests import NEST_LOOT


def _lumberjack():
    q = Player("Lumberjack")
    q.location = "edgeville"
    q.skills["woodcutting"] = XP_TABLE[60]
    q.add("rune axe")
    return q


def test_a_nest_falls_and_holds_a_prize():
    q = _lumberjack()
    random.seed(11)
    buf = ""
    got = False
    for _ in range(300):
        buf += output(cmd_chop, q, "yew")
        if "bird's nest" in buf:
            got = True
            break
    assert got, "nests fall eventually"
    assert any(q.has(i) for i, _ in NEST_LOOT), "nest gave a prize"


def test_a_batch_still_tells_you():
    q2 = _lumberjack()
    buf = ""
    for _ in range(30):
        buf += do(q2, "chop yew 28")
        if "bird's nest" in buf:
            break
    assert "bird's nest" in buf, "nest visible mid-batch"

"""The chaos temple in the wilderness, where bones are worth more."""

from __future__ import annotations

from helpers import champion, output, settle

from onlyrunes.core.tables import ROOMS
from onlyrunes.core.term import XP_RATE
from onlyrunes.systems.skills.prayer import cmd_bury
from onlyrunes.systems.world.walking import cmd_go


def test_bones_at_the_chaos_altar():
    p = champion(room="wilderness_edge")
    output(cmd_go, p, "north")
    settle(p)
    out = output(cmd_go, p, "temple")
    settle(p)
    assert p.location == "chaos_temple", f"chaos temple reachable: {out}"
    p.add("big bones")
    xp0 = p.skills["prayer"]
    out = output(cmd_bury, p, "big bones")
    assert p.skills["prayer"] - xp0 == int(15 * 1.5) * XP_RATE, (
        f"chaos altar +50%: gained {p.skills['prayer'] - xp0}"
    )
    assert "green dragon" in ROOMS["deep_wilderness"]["monsters"], "green dragons in deep wild"

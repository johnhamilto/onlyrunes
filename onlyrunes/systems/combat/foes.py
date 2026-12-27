"""Foes."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, Monster

STYLE_COLOR = {"melee": "bred", "ranged": "bgreen", "magic": "bblue"}


def the(m: Monster) -> str:
    """'the cow', but not 'the the nightmare'."""
    return m["name"] if m["name"].startswith("the ") else "the " + m["name"]


@extensible
def new_monster(p: Player, mname: str) -> dict[str, Any]:
    m = dict(MONSTERS[mname])
    m["cur"] = m["hp"]
    m["name"] = mname
    return m

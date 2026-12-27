"""A monster made ready to fight, and how to name it in a sentence."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, Monster

STYLE_COLOR = {"melee": "bred", "ranged": "bgreen", "magic": "bblue"}


def the(m: Monster) -> str:
    """'the cow', but not 'the the nightmare'."""
    name: str = m["name"]
    return name if name.startswith("the ") else "the " + name


@extensible
def new_monster(p: Player, mname: str) -> Monster:
    m = dict(MONSTERS[mname])
    m["cur"] = m["hp"]
    m["name"] = mname
    return m

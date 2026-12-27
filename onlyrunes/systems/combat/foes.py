"""Foes."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.tables import MONSTERS

STYLE_COLOR = {"melee": "bred", "ranged": "bgreen", "magic": "bblue"}


def the(m):
    """'the cow', but not 'the the nightmare'."""
    return m["name"] if m["name"].startswith("the ") else "the " + m["name"]


@extensible
def new_monster(p, mname):
    m = dict(MONSTERS[mname])
    m["cur"] = m["hp"]
    m["name"] = mname
    return m

"""Marks of grace from rooftop laps, and the graceful clothes that Grace sells for them."""

from __future__ import annotations

import random
from collections.abc import Callable

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import say
from onlyrunes.systems.character.equipment import cmd_equip
from onlyrunes.systems.skills.agility import cmd_agility
from onlyrunes.systems.skills.tools import ROOFTOPS
from onlyrunes.systems.world.energy import GRACE

MARK_CHANCE = 0.20


@command("grace")
def cmd_grace(p: Player, arg: str) -> bool | None:
    if p.location != "burthorpe":
        say(
            "Grace trades graceful clothes for marks of grace in Burthorpe. Finished "
            "rooftop laps give marks.",
            "grey",
        )
        return None
    want = arg.strip().lower().replace("graceful ", "")
    if want not in GRACE:
        say(
            f'Grace: "Marks for clothes, dear." You have {p.count("mark of grace")}. '
            + ", ".join(f"{s} {n}" for s, (n, _x) in GRACE.items())
            + ". ('grace hood' buys one)",
            "bcyan",
        )
        return None
    cost = GRACE[want][0]
    if not p.take("mark of grace", cost):
        say(f'Grace: "That is {cost} marks. You have {p.count("mark of grace")}."', "byellow")
        return None
    p.add(f"graceful {want}")
    say(f"Grace hands you the graceful {want}. ('equip graceful' puts all of it on)", "bgreen")
    return True


@cmd_agility.around
def _maybe_find_mark(
    inner: Callable[[Player, str], bool | None], p: Player, arg: str
) -> bool | None:
    r = inner(p, arg)
    if (
        r
        and p.location in ROOFTOPS
        and p.lap[1] == 0
        and p.location == p.lap[0]
        and random.random() < MARK_CHANCE
    ):
        p.add("mark of grace")
        say("A mark of grace glints on the last ledge.", "byellow")
    return r


@cmd_equip.around
def _equip_graceful(inner: Callable[[Player, str], None], p: Player, arg: str) -> None:
    if arg.strip().lower() != "graceful":
        inner(p, arg)
        return
    own = [f"graceful {s}" for s in GRACE if p.has(f"graceful {s}")]
    if not own:
        say("You carry no graceful clothes. (Grace in Burthorpe has them)", "byellow")
        return
    for i in own:
        p.equip_item(i, silent=True)
    say("You put on: " + ", ".join(own) + ".", "bgreen")

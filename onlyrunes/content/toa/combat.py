"""What only the Tombs change in a fight: invocations about food, and the raid's own food."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.core.player import Player
from onlyrunes.core.term import say
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.character.food import cmd_eat
from onlyrunes.systems.combat.specials import spec_cost
from onlyrunes.systems.raids.state import chosen, raid
from onlyrunes.systems.skills.potions import cmd_drink


@foods_carried.around
def _foods_allowed(inner: Callable[..., Any], p: Player) -> list[str]:
    food = inner(p)
    if p.raid:
        food = [
            i
            for i in food
            if not chosen(p, "dehydration" if i == "saradomin brew" else "on a diet")
        ]
    return food


@cmd_eat.around
def _eat_in_raid(inner: Callable[..., Any], p: Player, arg: str) -> Any:
    if raid(p) and (chosen(p, "on a diet") or chosen(p, "dehydration")):
        want = arg.strip().lower()
        held = [i for i in foods_carried.base(p) if want in i]
        if held and not [i for i in foods_carried(p) if want in i]:
            say("Your invocations forbid that.", "byellow")
            return None
    ambrosia = p.count("ambrosia")
    r = inner(p, arg)
    if p.count("ambrosia") < ambrosia:
        p.prayer_points, p.poison = p.prayer_max(), 0
        say("The ambrosia clears your head. Prayer is full again.", "bmagenta")
    return r


@cmd_drink.around
def _drink_in_raid(inner: Callable[..., Any], p: Player, arg: str) -> Any:
    if raid(p) and chosen(p, "dehydration") and "brew" in (arg or "").lower():
        say("Your invocations forbid that.", "byellow")
        return None
    return inner(p, arg)


@spec_cost.around
def _spec_cost_in_raid(inner: Callable[..., Any], p: Player, sp: dict[str, Any]) -> int:
    return 100 if chosen(p, "overly draining") else inner(p, sp)

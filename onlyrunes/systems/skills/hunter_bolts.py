"""Bolts from kebbit spikes and antelope antlers, and the crossbow that fires the best of them."""

from __future__ import annotations

from collections.abc import Callable, Iterator

from onlyrunes.core.player import Player
from onlyrunes.core.term import say
from onlyrunes.systems.records.recipes import Recipe, recipe_source
from onlyrunes.systems.skills.fletching import cmd_fletch

#: what it makes -> (how many, Fletching level, XP, materials)
HUNTER_FLETCHING: dict[str, tuple[int, int, float, dict[str, int]]] = {
    "kebbit bolts": (12, 32, 5.8, {"kebbit spike": 1}),
    "sunlight antler bolts": (12, 62, 10, {"sunlight antelope antler": 1}),
    "moonlight antler bolts": (12, 72, 12.1, {"moonlight antelope antler": 1}),
    "hunters' sunlight crossbow": (
        1,
        74,
        100,
        {"hunters' crossbow": 1, "sunlight antelope antler": 1},
    ),
}


@cmd_fletch.around
def _fletch_for_hunters(
    inner: Callable[[Player, str], bool | None], p: Player, arg: str
) -> bool | None:
    want = arg.strip().lower()
    name = next((n for n in HUNTER_FLETCHING if want and want in n and len(want) > 5), None)
    if not p.members or not name:
        return inner(p, arg)
    made, level, xp, mats = HUNTER_FLETCHING[name]
    if p.lvl("fletching") < level:
        say(f"You need Fletching level {level} to make {name}.", "byellow")
        return None
    if not p.find_tool("chisel") and not p.has("chisel"):
        say("You need a chisel.", "byellow")
        return None
    short = [item for item, n in mats.items() if not p.has(item, n)]
    if short:
        say(f"For {name} you still need: {', '.join(short)}.", "byellow")
        return None
    for item, n in mats.items():
        p.take(item, n)
    p.add(name, made)
    say(f"You make {made} {name}." if made > 1 else f"You make the {name}.", "bcyan")
    p.gain_xp("fletching", xp)
    return True


@recipe_source
def _hunter_recipes() -> Iterator[Recipe]:
    for name, (made, level, _xp, mats) in HUNTER_FLETCHING.items():
        yield (f"fletch {name}", name, made, mats, f"fletching {level}", "a chisel")

"""'look': the room you are in, what you can do there, and the map."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, Room, command
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.skills.farming import patch_state
from onlyrunes.systems.world.maps import show_automap

_FACILITIES = {
    "bank": "bank",
    "range": "cooking range",
    "furnace": "furnace",
    "anvil": "anvil",
    "ge": "Grand Exchange",
    "spinning_wheel": "spinning wheel",
    "tanner": "tanner",
    "shop": "shop",
}


def _facilities(r: Room) -> list[str]:
    """What the room offers to everyone."""
    here = [paint(label, "bmagenta") for flag, label in _FACILITIES.items() if r.get(flag)]
    if r.get("trees"):
        here.append(paint("trees: " + ", ".join(r["trees"]), "bgreen"))
    if r.get("rocks"):
        here.append(paint("rocks: " + ", ".join(r["rocks"]), "brown"))
    if r.get("fish_tools"):
        here.append(paint("fishing spot", "bblue"))
    if r.get("stalls"):
        here.append(paint("stalls to 'steal' from: " + ", ".join(r["stalls"]), "purple"))
    if r.get("pick"):
        here.append(paint("'pick': " + ", ".join(r["pick"]), "lime"))
    return here


def _patch_line(p: Player, ptype: str) -> str:
    crop = p.farm.get(f"{p.location}:{ptype}")
    if not crop:
        return paint(f"{ptype} patch: empty — 'farm <seed>'", "green")
    ready, left = patch_state(p, crop)
    state = " — READY ('harvest')" if ready else f" (~{left} actions; 'farm {ptype}' waters it)"
    return paint(f"{ptype} patch: {crop['seed'].replace(' seed', '')}{state}", "green")


def counts_here(p: Player, r: Room) -> list[str]:
    """What the player has built or counted here."""
    here = []
    if p.location == "your_house":
        here.append("Furniture: " + (", ".join(p.house) if p.house else "none yet. 'build'"))
    if r.get("gwd"):
        counts = ", ".join(f"{god} {n}" for god, n in sorted(p.gwd_kc.items()) if n)
        here.append("Kill count: " + (counts or "none. 10 followers open a god's door"))
    return here


@extensible
def describe_room(p: Player) -> None:
    """The room itself. The page has its own way to tell it (web/room.py)."""
    r = ROOMS[p.location]
    banner(r["name"], color="bcyan")
    say(r["desc"], "white")
    here = _facilities(r) + counts_here(p, r) + [_patch_line(p, k) for k in r.get("patches", [])]
    mons = room_monsters(p)
    if mons:
        here.append(paint("monsters: " + ", ".join(mons), "bred"))
    if r.get("npc"):
        here.append(paint("someone to 'talk' to", "byellow"))
    if here:
        print(paint("\n  Here: ", "grey") + "; ".join(here))
    print(paint("  Exits: ", "grey") + paint(", ".join(r["exits"].keys()), "bcyan"))
    show_automap(p)


@command("look", "l", "exits")
@extensible
def cmd_look(p: Player, _a: str) -> None:
    describe_room(p)

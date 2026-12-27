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


def _own_things(p: Player, r: Room) -> list[str]:
    """What the player has built, counted or planted here."""
    here = []
    if p.location == "your_house":
        built = ", ".join(p.house) if p.house else "none yet — 'build'"
        here.append(paint(f"furniture: {built}", "brown"))
    if r.get("gwd"):
        counts = ", ".join(f"{god} {n}" for god, n in sorted(p.gwd_kc.items()) if n)
        counts = counts or "none — slay followers (10 opens a god's door)"
        here.append(paint(f"kill count: {counts}", "bmagenta"))
    return here + [_patch_line(p, ptype) for ptype in r.get("patches", [])]


@command("look", "l", "exits")
@extensible
def cmd_look(p: Player, _a: str) -> None:
    r = ROOMS[p.location]
    banner(r["name"], color="bcyan", line_color="teal")
    say(r["desc"], "white")
    here = _facilities(r) + _own_things(p, r)
    mons = room_monsters(p)
    if mons:
        here.append(paint("monsters: " + ", ".join(mons), "bred"))
    if r.get("npc"):
        here.append(paint("someone to 'talk' to", "byellow"))
    if here:
        print(paint("\n  Here: ", "grey") + "; ".join(here))
    print(paint("  Exits: ", "grey") + paint(", ".join(r["exits"].keys()), "bcyan"))
    show_automap(p)

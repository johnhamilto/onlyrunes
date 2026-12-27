"""Maps: the world map, the compass of exits shown on each move, and teleport destinations."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import REGIONS, ROOMS, SPELLS, command
from onlyrunes.core.term import banner, paint, print_drawing, say

REGION_MAP = r"""
                   [Wilderness]  [Grand Exch]
                        |              |
    [Edgeville]----[Barbarian]----[Varrock]
         |              |              |
    [Falador]----------/          [Lumbridge]----[AlKharid]
         |                          /       \
    [Rimmington]               [Draynor]   (desert)
         |
    [PortSarim]----[Karamja]
"""
# token in REGION_MAP for each region (for highlighting current location)
_REGION_TOKEN = {
    "Wilderness": "[Wilderness]",
    "Edgeville": "[Edgeville]",
    "Barbarian": "[Barbarian]",
    "Varrock": "[Varrock]",
    "Falador": "[Falador]",
    "Lumbridge": "[Lumbridge]",
    "AlKharid": "[AlKharid]",
    "Rimmington": "[Rimmington]",
    "Draynor": "[Draynor]",
    "PortSarim": "[PortSarim]",
    "Karamja": "[Karamja]",
    "Grand Exchange": "[Grand Exch]",
}


def render_region_map(current_region: str) -> str:
    m = REGION_MAP
    tok = _REGION_TOKEN.get(current_region)
    if tok and tok in m:
        m = m.replace(tok, paint(tok, "byellow", "bold"), 1)
    return m


def local_compass(p: Player) -> str:
    """A compact compass of the immediate exits — the always-on mini-map."""
    ex = ROOMS[p.location]["exits"]

    def nm(d: str) -> str:
        name: str = ROOMS[ex[d]]["name"]
        return name

    out = []
    if "north" in ex:
        out.append("          " + paint("N ↑ ", "bcyan") + nm("north"))
    left = (paint("W ← ", "bcyan") + nm("west") + "   ") if "west" in ex else ""
    here = paint(f"[ {ROOMS[p.location]['name']} ]", "byellow", "bold")
    right = ("   " + paint("→ E ", "bcyan") + nm("east")) if "east" in ex else ""
    out.append("  " + left + here + right)
    if "south" in ex:
        out.append("          " + paint("S ↓ ", "bcyan") + nm("south"))
    others = [d for d in ex if d not in ("north", "south", "east", "west")]
    if others:
        out.append("  " + paint("also: ", "grey") + paint(", ".join(others), "bcyan"))
    return "\n".join(out)


#: regions whose name is written as one word in the tables
_REGION_NAMES = {"AlKharid": "Al Kharid", "ApeAtoll": "Ape Atoll", "PortSarim": "Port Sarim"}


def region_name(room: str) -> str:
    region = REGIONS.get(room, "")
    return _REGION_NAMES.get(region, region)


@extensible
def show_compass(p: Player) -> None:
    """The mini-map. The page draws its own (web/room.py)."""
    print_drawing(local_compass(p))


def show_automap(p: Player) -> None:
    mode = p.automap
    if mode == "compass":
        show_compass(p)
    elif mode == "full":
        print_drawing(render_region_map(REGIONS.get(p.location, "")))
        show_compass(p)


@command("map")
def cmd_map(p: Player, arg: str) -> None:
    arg = arg.strip().lower()
    if arg in ("off", "compass", "full", "local", "on"):
        p.automap = {"on": "compass", "local": "compass"}.get(arg, arg)
        say(f"Auto-map is now: {p.automap}", "bgreen")
        return
    region = REGIONS.get(p.location, "")
    banner("World Map of Gielinor", color="bcyan")
    print_drawing(render_region_map(region))
    print(
        "  "
        + paint("You are in: ", "grey")
        + paint(region or "the unknown", "byellow", "bold")
        + paint(f"  ·  {ROOMS[p.location]['name']}", "white")
    )
    print()
    show_compass(p)
    say("\n  The mini-map shown on each move: 'map off', 'map compass' or 'map full'.", "grey")


@command("automap")
def cmd_automap(p: Player, arg: str) -> None:
    if not arg.strip():
        say(f"Mini-map mode: {p.automap}  (use 'automap off|compass|full')", "grey")
        return
    cmd_map(p, arg)


TRAVEL_NAMES = [
    "Lumbridge",
    "Varrock",
    "Falador",
    "Al Kharid",
    "Draynor",
    "Edgeville",
    "Barbarian Village",
    "Port Sarim",
    "Rimmington",
    "Karamja",
]


def teleport_for(dest_room: str) -> str | None:
    for name, s in SPELLS.items():
        if s.get("type") == "tele" and s.get("dest") == dest_room:
            return name
    return None

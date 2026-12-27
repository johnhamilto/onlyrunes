"""Walking: 'go' takes one exit, 'goto' walks to any place you have found."""

from __future__ import annotations

import difflib
from collections.abc import Callable, Iterable

from onlyrunes.core.hooks import extensible
from onlyrunes.core.parsing import DIRECTIONS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, TRAVEL_HUBS, command
from onlyrunes.core.term import an, say
from onlyrunes.systems.world.doors import pass_doors, pass_toll_gate
from onlyrunes.systems.world.happenings import ambient, maybe_ambush
from onlyrunes.systems.world.journeys import leave_runs, start_journey
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.travel import cmd_travel


@command("go")
@extensible
def cmd_go(p: Player, arg: str) -> None:
    exits = ROOMS[p.location]["exits"]
    d = arg.strip().lower()
    if d not in exits:
        d = DIRECTIONS.get(d, d)  # 'go n' means 'go north'
    if d not in exits:
        # a compass direction that simply isn't an exit stays a refusal;
        # anything else may be a place: 'go bank', 'go cow field'
        if d in DIRECTIONS.values() or not cmd_goto(p, d, quiet_fail=True):
            say("You can't go that way.")
        return
    dest = exits[d]
    if not pass_doors(p, dest):
        return
    leave_runs(p)
    if p.location == "plunder_pyramid" and p.plunder_tier:
        p.plunder_tier = 0  # outside, the pyramid starts again from its first room
    if not pass_toll_gate(p, dest):
        return
    p.location = dest
    p.seen.add(dest)
    cmd_look(p, "")
    ambient(p)
    maybe_ambush(p)


# --- goto: auto-walk anywhere you've already discovered --------------------
def bfs_path(p: Player, is_target: Callable[[str], object]) -> list[str] | None:
    """Shortest walk from here to a target, through discovered rooms only.
    Returns a list of exit directions, or None. You can only auto-walk
    roads you've walked before."""
    seen = p.seen | {p.location}
    paths: dict[str, list[str]] = {p.location: []}  # room -> the way there
    queue = [p.location]
    for room in queue:
        if is_target(room):
            return paths[room]
        for d, to in ROOMS[room]["exits"].items():
            if to in seen and to not in paths:
                paths[to] = [*paths[room], d]
                queue.append(to)
    return None


# 'goto <service>' finds the nearest discovered room offering it
GOTO_SERVICES = {
    "bank": "bank",
    "ge": "ge",
    "grand exchange": "ge",
    "anvil": "anvil",
    "furnace": "furnace",
    "range": "range",
    "kitchen": "range",
    "altar": "prayer_altar",
    "shop": "shop",
    "spinning wheel": "spinning_wheel",
    "tanner": "tanner",
}


def _goto_service(p: Player, want: str) -> None:
    flag = GOTO_SERVICES[want]
    path = bfs_path(p, lambda room: ROOMS[room].get(flag))
    if path is None:
        say(
            f"You don't know anywhere around here with {an(want)}. Explore, or 'travel' to a city.",
            "grey",
        )
    elif not path:
        say(f"There's {an(want)} right here.", "grey")
    else:
        start_journey(p, path=path)


def _place_name(room: str) -> str:
    name: str = ROOMS[room]["name"]
    return name.lower()


def _places_called(want: str, rooms: Iterable[str]) -> list[str]:
    """The rooms with this in their name or key."""
    return [k for k in rooms if want in k.replace("_", " ") or want in _place_name(k)]


def _goto_found(p: Player, targets: set[str]) -> None:
    """Walk to the nearest of these rooms, all of which the player has found before."""
    if targets == {p.location}:
        say("You're already there.", "grey")
        return
    targets.discard(p.location)
    path = bfs_path(p, lambda room: room in targets)
    if path is not None:
        start_journey(p, path=path)
        return
    hub = next((city for city, room in TRAVEL_HUBS.items() if room in targets), None)
    if hub:  # found, but across the sea
        say("No walking route that you know — you take the road.", "grey")
        cmd_travel(p, hub)
    else:
        say(
            "No walking route that you know — 'travel' to a nearby city and walk from there.",
            "grey",
        )


def _goto_unknown(p: Player, arg: str, seen: set[str], quiet_fail: bool) -> bool:
    """A place the player has not found: travel if it is a city, else say so."""
    want = arg.strip().lower().replace("_", " ")
    hub = want if want in TRAVEL_HUBS else next((c for c in TRAVEL_HUBS if want in c), None)
    if hub:
        say(f"You don't know the streets yet — you take the road to {hub.title()} instead.", "grey")
        cmd_travel(p, hub)
        return True
    anywhere = _places_called(want, ROOMS)
    if anywhere:
        say(
            f"You haven't found the way to {ROOMS[anywhere[0]]['name']} "
            "yet — explore, or 'travel' to a city and walk from there.",
            "grey",
        )
        return True
    if quiet_fail:
        return False
    close = difflib.get_close_matches(want, [_place_name(k) for k in seen], 1, 0.6)
    hint = f" Did you mean '{close[0]}'?" if close else ""
    say(f"You don't know a place called '{arg.strip()}'.{hint}", "grey")
    return True


@command("goto", "walk")
def cmd_goto(p: Player, arg: str, quiet_fail: bool = False) -> bool:
    """Auto-walk to any place you've discovered: 'goto draynor village',
    'goto bank'. Stops at locked doors and ambushes.

    With `quiet_fail`, a place that does not exist is only reported, by returning False."""
    want = arg.strip().lower().replace("_", " ")
    if p.combat is not None:
        say("Not while something is trying to kill you!", "bred")
        return True
    if not want:
        say(
            "Go where? 'goto <place>' walks you anywhere you've explored — "
            "try 'goto bank' or 'goto cow field'.",
            "grey",
        )
        return True
    if want in GOTO_SERVICES:
        _goto_service(p, want)
        return True
    seen = p.seen | {p.location}
    found = [k for k in seen if want in (k.replace("_", " "), _place_name(k))]
    found = found or _places_called(want, seen)
    if not found:
        return _goto_unknown(p, arg, seen, quiet_fail)
    _goto_found(p, set(found))
    return True

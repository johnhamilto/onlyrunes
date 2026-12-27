"""Journeys: walking takes time, and agility is what shortens it."""

from __future__ import annotations

import contextlib
import io
import sys
from typing import Any

from onlyrunes.core.player import Player
from onlyrunes.core.tables import HANDLERS, ROOMS, SPELLS
from onlyrunes.core.term import paint, say, session
from onlyrunes.systems.commands.runs import REPEAT_SECONDS, RUNS, RunKind, play_run
from onlyrunes.systems.world.energy import can_run, graceful, step_energy
from onlyrunes.systems.world.happenings import ambient, maybe_ambush
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.maps import teleport_for

# 'goto' and 'travel' move one room per beat. Running is quick but uses run
# energy; without energy you walk. Agility lowers what each room costs and
# speeds up recovery, so at 99 you never have to walk. Teleports are instant.
RUN_SECONDS = 0.25
WALK_SECONDS = 1.0
REST_PER_BEAT = 10

Run = dict[str, Any]  # what p.auto holds: a journey ("path" or "hub", "left"...) or a rest


def _road_length(start: str, end: str) -> int:
    """Rooms between two places by the shortest road, locked or not."""
    dist, todo = {start: 0}, [start]
    for room in todo:
        for to in ROOMS[room]["exits"].values():
            if to in ROOMS and to not in dist:
                dist[to] = dist[room] + 1
                todo.append(to)
    return dist.get(end, 12)


def leave_runs(p: Player) -> None:
    """Walking away from a wave fight abandons it."""
    if p.location == "fight_caves" and p.cave_wave:
        p.cave_wave = 0
        say("You leave the Fight Caves — your run is abandoned.", "byellow")
    if ROOMS[p.location].get("inferno") and p.inferno_wave:
        p.inferno_wave = 0
        say("You leave the Inferno — your run is abandoned.", "byellow")


def arrive(p: Player, room: str) -> None:
    p.location = room
    cmd_look(p, "")
    ambient(p)
    maybe_ambush(p)


def steady_run(p: Player, job: Run) -> None:
    """Start something that goes at its own pace: Enter does not hurry it."""
    p.auto = dict(job, steady=True)
    play_run(p)


def start_journey(p: Player, path: list[str] | None = None, hub: str | None = None) -> None:
    """Set off along these exits, or to this city by road."""
    end = hub or p.location
    for d in path or []:
        end = ROOMS[end]["exits"][d]
    left = len(path) if path else _road_length(p.location, end)
    if left > 1:
        runs = can_run(p)
        say(
            f"You set off for {ROOMS[end]['name']}, {left} rooms away"
            + ("." if runs else ", on foot: you are out of breath."),
            "bgreen",
        )
        tele = teleport_for(end)
        if tele and path and p.lvl("magic") >= SPELLS[tele]["lvl"]:
            say(f"  ('cast {tele}' is instant)", "grey")
    steady_run(
        p, {"journey": True, "path": list(path or []), "hub": hub, "left": left, "crumbs": []}
    )


def _journey_step(p: Player, a: Run) -> None:
    ran = can_run(p)
    if ran:
        p.run_energy = max(0, p.run_energy - step_energy(p))
    a["left"] -= 1
    if not a["hub"]:
        _walk_one_room(p, a, ran)
    elif a["left"] > 0:
        _journey_line(p, a, ran, "")
    else:
        p.auto = None
        leave_runs(p)
        arrive(p, a["hub"])


def _walk_one_room(p: Player, a: Run, ran: bool) -> None:
    """Take the next exit. What it prints is only shown if something came of it."""
    d = a["path"].pop(0)
    before, coins = p.location, p.count("coins")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        HANDLERS["go"](p, d)
    if p.location == before:  # a locked or tolled door said no
        p.auto = None
        if a["crumbs"]:
            say("You walk: " + " → ".join(a["crumbs"]) + " …and stop short.", "bcyan")
        print(buf.getvalue(), end="")
        return
    a["crumbs"].append(d)
    fight = p.combat is not None
    if fight or p.count("coins") < coins:  # an ambush, or a door that took coins
        print(buf.getvalue(), end="")
    if fight:
        p.auto = None
    elif a["left"] > 0:
        _journey_line(p, a, ran, ROOMS[p.location]["name"])
    else:
        p.auto = None
        say("You walk: " + " → ".join(a["crumbs"]) + ".", "bcyan")
        cmd_look(p, "")


def _journey_line(p: Player, a: Run, ran: bool, where: str) -> None:
    if session.web or sys.stdout.isatty():
        print(
            "  "
            + paint(
                f"{'run' if ran else 'walk'}: {where + ', ' if where else ''}{a['left']} to go",
                "grey" if ran else "byellow",
            )
            + paint(f"  ({int(p.run_energy)} energy)", "grey")
        )


def _rest_step(p: Player) -> None:
    p.run_energy = min(100, p.run_energy + REST_PER_BEAT * (1 + graceful(p)))
    if p.run_energy >= 100:
        p.auto = None
        say("You are rested: run energy is back to 100.", "bgreen")


def _steady_step(p: Player) -> None:
    a = p.auto or {}
    if a.get("journey"):
        _journey_step(p, a)
    else:
        _rest_step(p)


def _steady_stop(p: Player) -> None:
    a, p.auto = p.auto or {}, None
    if a.get("journey") and a["hub"]:
        say(f"You turn back. You are still in {ROOMS[p.location]['name']}.", "byellow")
    elif a.get("journey"):
        say(f"You stop in {ROOMS[p.location]['name']}.", "byellow")
    else:
        say(f"You get up. Run energy: {int(p.run_energy)}/100.", "byellow")


def _steady_beat(p: Player) -> float:
    if not (p.auto or {}).get("journey"):
        return REPEAT_SECONDS
    return RUN_SECONDS if can_run(p) else WALK_SECONDS


RUNS["steady"] = RunKind(_steady_step, _steady_stop, _steady_beat, hurried=False)

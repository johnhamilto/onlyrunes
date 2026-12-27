"""Suggestions for several commands in one line: 'go north; chop oak'."""

from __future__ import annotations

import copy
from typing import Any

from onlyrunes.core.parsing import DIRECTIONS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, TRAVEL_HUBS
from onlyrunes.systems.world.walking import GOTO_SERVICES, bfs_path
from onlyrunes.web.suggest import suggest
from onlyrunes.web.verbs import READ_ONLY, canonical_verb


def _destination(p: Player, verb: str, arg: str, base: str) -> str | None:
    """The room that a movement command leads to, if it can be told in advance."""
    exits = ROOMS[p.location]["exits"]
    if verb in DIRECTIONS or verb in exits:
        room: str | None = exits.get(DIRECTIONS.get(verb, verb))
        return room
    if base == "travel":
        return TRAVEL_HUBS.get(arg)
    if base == "go" and exits.get(DIRECTIONS.get(arg, arg)):
        room = exits[DIRECTIONS.get(arg, arg)]
        return room
    service = GOTO_SERVICES.get(arg)
    if service:
        path = bfs_path(p, lambda room: ROOMS[room].get(service))
        if path is None:
            return None
        return path[-1] if path else p.location
    named = (k for k in ROOMS if arg in (ROOMS[k]["name"].lower(), k.replace("_", " ")))
    return next(named, TRAVEL_HUBS.get(arg))


def _after_step(p: Player, line: str) -> tuple[Player, bool]:
    """(a stand-in player placed where a movement command would lead, True),
    or (p, False) for any other command. Only for reading, never for saving."""
    words = line.lower().split()
    if not words:
        return p, True
    exits = ROOMS[p.location]["exits"]
    verb, arg = words[0], " ".join(words[1:])
    if " ".join(words) in exits:
        verb, arg = " ".join(words), ""
    base = canonical_verb(verb)
    if verb not in DIRECTIONS and verb not in exits and base not in ("travel", "go", "goto"):
        return p, base in READ_ONLY
    to = _destination(p, verb, arg, base)
    if to not in ROOMS:
        return p, True
    ghost = copy.copy(p)
    ghost.location = to
    return ghost, True


def suggest_chain(p: Player, text: str) -> dict[str, Any]:
    """Like suggest(), for 'one command; then another'. Each command is read
    where the ones before it would leave you."""
    parts = text.split(";")
    if len(parts) == 1:
        return suggest(p, text)
    spans: list[list[str]] = []
    sure, done = True, ""
    for i, part in enumerate(parts):
        r = suggest(p, part)
        here = r["spans"] or ([[part, ""]] if part else [])
        if not sure:  # an earlier step changes things we cannot foresee
            verb_at = next((j for j, (t, _k) in enumerate(here) if t.strip()), 0)
            here = [
                [t, "part" if k in ("bad", "warn") and j > verb_at else k]
                for j, (t, k) in enumerate(here)
            ]
        spans += here
        if i < len(parts) - 1:
            spans.append([";", "sep"])
            done += part + ";"
            p, moved = _after_step(p, part)
            sure = sure and moved
    if not parts[-1].strip():
        r = {"suggest": [], "hint": "Add another command", "ghost": ""}
    return {
        "spans": spans,
        "hint": r["hint"],
        "ghost": r["ghost"],
        "suggest": [
            [done + (" " if not s[0].startswith(" ") else "") + s[0], s[1], s[2]]
            for s in r["suggest"]
        ],
    }

"""Which monsters a player finds in a room."""

from __future__ import annotations

from onlyrunes.core.player import Player, has_upgrade
from onlyrunes.core.tables import QUEST_SPAWNS, ROOMS


def room_monsters(p: Player, room: str | None = None) -> list[str]:
    """The monsters THIS player finds in a room: the room's own list plus
    any quest-story spawns their journal conjures. Always read monsters
    through here — never ROOMS[...]["monsters"] directly."""
    room = room or p.location
    base: list[str] = ROOMS[room].get("monsters", [])
    extra = [m for rm, m, alive in QUEST_SPAWNS if rm == room and m not in base and alive(p)]
    if room == "your_house" and has_upgrade(p, "dungeon"):
        extra = extra + p.home["monsters"]
    return base + extra if extra else base

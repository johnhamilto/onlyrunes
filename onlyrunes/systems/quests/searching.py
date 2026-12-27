"""What 'search' finds: each quest adds its own finds to the rooms they are in."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.player import Player

Search = Callable[[Player], bool]
SEARCHES: dict[str, list[Search]] = {}  # room -> finds, asked in the order they were added


def searches(room: str) -> Callable[[Search], Search]:
    """Register a find in this room. It returns False when there is nothing for this player."""

    def add(find: Search) -> Search:
        SEARCHES.setdefault(room, []).append(find)
        return find

    return add


def search_room(p: Player) -> bool:
    """Let the first find that applies here speak. False if none does."""
    return any(find(p) for find in SEARCHES.get(p.location, []))

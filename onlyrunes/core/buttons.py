"""What you can do where you are: each part of the game adds its own.

A module that adds a place or a machine can register what it offers here, next to the
commands themselves. The page links the name to the words in the room's description, and
lists the commands above the command line."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from onlyrunes.core.player import Player

#: a command, or what to call it on the page and the command
Button = str | tuple[str, str]


@dataclass
class Group:
    """One thing here, and what you can do with it, the likeliest first."""

    name: str
    kind: str  # npc (somebody, or something alive) or thing: this sets its colour
    buttons: list[Button] = field(default_factory=list)
    note: str = ""  # how it is now, such as "ready"
    words: tuple[str, ...] = ()  # what a room's description may call it instead

    def as_dict(self) -> dict[str, object]:
        pairs = [(b, b) if isinstance(b, str) else b for b in self.buttons]
        return {
            "name": self.name,
            "kind": self.kind,
            "note": self.note,
            "actions": [{"text": text, "cmd": command} for text, command in pairs],
        }


Source = Callable[[Player], Iterable[Group]]
_SOURCES: list[tuple[int, Source]] = []


def room_buttons(order: int) -> Callable[[Source], Source]:
    """Register a function that lists groups for the player's room; a lower order comes first."""

    def register(fn: Source) -> Source:
        _SOURCES.append((order, fn))
        _SOURCES.sort(key=lambda pair: pair[0])
        return fn

    return register


def buttons_here(p: Player) -> list[Group]:
    return [group for _order, source in _SOURCES for group in source(p)]

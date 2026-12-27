"""The page's buttons for where you are: each part of the game adds its own.

A module that adds a place or a machine can register its buttons here, next to the
commands that they run."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from onlyrunes.core.player import Player

Button = tuple[str, str]  # the label, and the command it runs


@dataclass
class Group:
    """One thing here, and what you can do with it. `kind` sets its colour on the page."""

    name: str
    kind: str  # monster, npc, tree, rock, fish, gather or service
    buttons: list[Button] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "kind": self.kind,
            "actions": [{"label": label, "cmd": command} for label, command in self.buttons],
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

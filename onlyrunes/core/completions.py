"""What can follow a command: the lists behind the box's suggestions.

A module that adds a command can say here what it takes, next to the command itself."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.player import Player

Offer = tuple[str, str, bool]  # what to type, a note about it, can you do it now?
Completer = Callable[[Player, str], list[Offer] | None]

COMPLETIONS: dict[str, Completer] = {}


def completes(*verbs: str) -> Callable[[Completer], Completer]:
    """Register a function (player, verb) that lists what can follow the verbs."""

    def register(fn: Completer) -> Completer:
        for verb in verbs:
            COMPLETIONS[verb] = fn
        return fn

    return register


def completions(p: Player, verb: str) -> list[Offer] | None:
    """What can follow this verb, or None if it takes nothing."""
    return COMPLETIONS[verb](p, verb) if verb in COMPLETIONS else None

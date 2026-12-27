"""How each skill is trained, for the page's Look Up panel.

A module that adds a skill can say here how to train it, next to the skill itself."""

from __future__ import annotations

from collections.abc import Callable

Row = tuple[int, str, float, str]  # level, command, xp for one action, details
Guide = tuple[list[str], list[Row]]  # notes, and the ways to train

MEMBERS = "Members skill. Membership is free: type membership."

TRAINING: dict[str, Callable[[], Guide]] = {}


def trains(skill: str) -> Callable[[Callable[[], Guide]], Callable[[], Guide]]:
    """Register the function that explains how to train a skill."""

    def register(fn: Callable[[], Guide]) -> Callable[[], Guide]:
        TRAINING[skill] = fn
        return fn

    return register

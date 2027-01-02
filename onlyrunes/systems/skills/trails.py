"""Following signs: each one is described, and you work out which of three things is meant.

Herbiboar tracks and the maze of the Rogues' Den both work like this."""

from __future__ import annotations

import random
from dataclasses import dataclass

from onlyrunes.core.player import Player
from onlyrunes.core.term import say

CHOICES = 3


@dataclass(frozen=True)
class Trail:
    key: str
    command: str  # what you type before your answer
    signs: dict[str, tuple[str, ...]]  # answer -> ways in which it is described
    steps: int


def on_trail(p: Player, trail: Trail) -> bool:
    return bool(p.trail and p.trail["key"] == trail.key and p.trail["room"] == p.location)


def choices(p: Player) -> list[str]:
    return list(p.trail["choices"]) if p.trail else []


def begin(p: Player, trail: Trail) -> None:
    p.trail = {"key": trail.key, "room": p.location, "step": 0, "choices": [], "answer": ""}
    next_sign(p, trail)


def next_sign(p: Player, trail: Trail) -> None:
    """Show the next sign. Never the same answer twice in a row, so Enter alone does not pass."""
    assert p.trail
    here = p.trail
    answer = random.choice([a for a in trail.signs if a != here["answer"]])
    others = random.sample([a for a in trail.signs if a != answer], CHOICES - 1)
    options = [answer, *others]
    random.shuffle(options)
    here.update(step=here["step"] + 1, answer=answer, choices=options)
    say(f"({here['step']} of {trail.steps}) {random.choice(trail.signs[answer])}", "white")
    say(" or ".join(f"'{trail.command} {option}'" for option in options) + "?", "grey")


def follow(p: Player, trail: Trail, arg: str) -> str | None:
    """Your answer: 'lost', 'on', 'done', or None when it names nothing here."""
    assert p.trail
    words = arg.strip().lower()
    pick = next((option for option in choices(p) if words and words in option), None)
    if not pick:
        say("Which? " + ", ".join(choices(p)) + ".", "bcyan")
        return None
    if pick != p.trail["answer"]:
        p.trail = None
        return "lost"
    if p.trail["step"] >= trail.steps:
        p.trail = None
        return "done"
    return "on"

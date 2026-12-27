"""Runs: anything that goes on by itself until it is done or you stop it."""

from __future__ import annotations

import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from onlyrunes.core.player import Player
from onlyrunes.core.term import session
from onlyrunes.systems.world.clock import pass_time

REPEAT_SECONDS = 0.4


@dataclass(frozen=True)
class RunKind:
    """How one kind of run goes. `p.auto` holds the run itself."""

    step: Callable[[Player], None]
    stop: Callable[[Player], None]  # you broke it off
    beat: Callable[[Player], float]  # seconds until the next step
    hurried: bool = True  # does Enter take the next step at once?


RUNS: dict[str, RunKind] = {}  # "steady", "repeat" or "fight"


def current_run(p: Player) -> dict[str, Any]:
    """The run in progress, for code that only a run calls."""
    if p.auto is None:
        raise RuntimeError("no run is in progress")
    return p.auto


def run_kind(p: Player) -> RunKind:
    a = p.auto or {}
    return RUNS["steady" if a.get("steady") else "repeat" if a.get("repeat") else "fight"]


def auto_step(p: Player) -> None:
    """One kill, room or repeated action. Clears p.auto when the run ends."""
    if p.auto:
        run_kind(p).step(p)


def run_beat(p: Player) -> float:
    return run_kind(p).beat(p)


def play_run(p: Player, crowded: Callable[[Player], None] | None = None) -> None:
    """Go on with a new run. The page paces its own steps; a terminal waits here.

    `crowded` ends a run that has no limit when nobody is there to stop it."""
    if session.web:
        auto_step(p)
        return
    live = sys.stdout.isatty()
    steps = 0
    try:
        while p.auto:
            auto_step(p)
            steps += 1
            if not p.auto:
                break
            pass_time(p)
            if live:
                time.sleep(run_beat(p))
            elif crowded and steps >= 1000:
                crowded(p)
    except KeyboardInterrupt:
        run_kind(p).stop(p)

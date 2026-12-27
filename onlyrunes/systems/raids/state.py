"""What a raid is, the run in progress, and what each player has done in each raid.

A run goes through stages. A stage is a list of steps that are open together, and how many
of them must be finished before the next stage opens. That covers every layout so far:

    all in any order    [(["crondis", "het", "scabaras", "apmeken"], 4), (["wardens"], 1)]
    one after another   [(["maiden"], 1), (["bloat"], 1), ...]
    made at random      `plan` returns a different list for every run
    a choice of doors   [(["left", "right"], 1), ...]

A step is a room with a boss, or without one: then the raid calls `finish_step` itself."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster

Run = dict[str, Any]
Stage = tuple[list[str], int]
#: a choice for a run: (how much it adds to the raid level, group, what it does).
#: Only one of a group can be on.
Option = tuple[int, str, str]


@dataclass(frozen=True)
class Step:
    room: str
    boss: str | None = None
    points: int = 1000


@dataclass(frozen=True)
class Chest:
    """What waits at the end: a unique by its weight, or three lots of common loot."""

    source: str  # the monster it counts for, in the collection log
    page: str  # its page there
    uniques: Mapping[str, float] = field(default_factory=dict)
    common: tuple[tuple[str, int, int], ...] = ()
    usual_chance: float = 0.1  # of any unique, for the log
    art: tuple[str, str] | None = None  # shut, open


class Raid:
    """One raid. A subclass fills in the facts, and changes the rules that differ."""

    key = ""
    name = ""
    lobby = ""  # where runs start, and where they put you out
    first = ""  # where a run begins
    vault = ""  # where the chest is
    hub = ""  # where a finished step takes you; "" leaves you in its room
    steps: Mapping[str, Step] = {}
    options: Mapping[str, Option] = {}
    chest: Chest
    pack: int | None = None  # pieces of food and potion you may bring
    auto_clears = 10  # finished runs before its bosses can be auto-fought
    full_points = 9000  # what a run without deaths is worth
    death_cost = 0.2  # share of the points
    magic_times = 3  # what Tumeken's shadow multiplies by

    # --- the run ---
    def plan(self, options: list[str]) -> list[Stage]:
        """The stages of a new run."""
        raise NotImplementedError

    def extras(self) -> Run:
        """What this raid keeps in a run besides what all of them do."""
        return {}

    def refusal(self, p: Player, options: list[str]) -> str:
        """Why this player cannot start, or ''."""
        return ""

    def ready(self, p: Player, run: Run, step: str) -> bool:
        """Is the boss of an open step there yet? (a puzzle may come first)"""
        return True

    def sealed(self, step: str) -> str:
        return "That door is sealed. Finish what is here first."

    # --- what it says and gives ---
    def on_start(self, p: Player, run: Run) -> None:
        """Said when a run begins."""

    def on_step(self, p: Player, run: Run, step: str) -> None:
        """After a step: words, healing, supplies."""

    def on_win(self, p: Player, run: Run) -> None:
        """After the last step, in the vault."""

    def on_end(self, p: Player) -> None:
        """The run is over, one way or another: take back what belongs to the raid."""

    def progress(self, p: Player, run: Run) -> None:
        """More for 'raid' to say during a run."""

    # --- its difficulty ---
    def scale(self, p: Player, m: Monster) -> None:
        """Make a boss fit the run."""

    def big_hit_scale(self, p: Player) -> float:
        return 1.0

    def prayer_lets_through(self, p: Player) -> float:
        """The share of a hit that a protection prayer does not stop."""
        return 0.5

    def after_turn(self, p: Player, lost: int) -> None:
        """After each turn of a boss, with the hitpoints it cost."""

    def death_limit(self, run: Run) -> int | None:
        """How many deaths end the run; None for no limit."""
        return None

    def death_room(self, p: Player, run: Run) -> str:
        """Where you wake up after a death that does not end the run."""
        return self.hub or p.location

    def unique_chance(self, run: Run) -> float:
        return self.chest.usual_chance * min(1, float(run["points"]) / self.full_points)

    def loot_size(self, run: Run) -> float:
        return 0.5 + min(1, float(run["points"]) / self.full_points) / 2

    def words(self, run: Run) -> str:
        """The difficulty of a run, in words."""
        return f"Raid level {run['level']}"

    # --- worked out from the above ---
    @property
    def rooms(self) -> tuple[str, ...]:
        """Being anywhere else ends the run."""
        inside = dict.fromkeys([self.first, self.hub, *(s.room for s in self.steps.values())])
        return tuple(room for room in [*inside, self.vault] if room)

    def level_of(self, options: list[str]) -> int:
        return sum(self.options[name][0] for name in options)


RAIDS: dict[str, Raid] = {}
_OLDEST = "toa"  # the raid of a run saved before runs said which one they are


def record(p: Player, key: str) -> dict[str, Any]:
    """What the player has done in a raid: runs finished, best level beaten, last options."""
    return p.raids.setdefault(key, {"clears": 0, "best": -1, "inv": []})


def raid_of(p: Player) -> Raid | None:
    """The raid that the player is in, if any."""
    return RAIDS[p.raid.get("raid", _OLDEST)] if p.raid else None


def raid(p: Player) -> Run | None:
    """The run in progress. Being anywhere else ends it."""
    kind = raid_of(p)
    if kind and p.location not in kind.rooms:
        end_raid(p)
    return p.raid


def current_raid(p: Player) -> Run:
    """The run in progress, where there must be one."""
    assert p.raid, "only called inside a raid"
    return p.raid


def end_raid(p: Player) -> None:
    kind = raid_of(p)
    p.raid = None
    if kind:
        kind.on_end(p)


def chosen(p: Player, option: str) -> bool:
    """Is this option on in the run in progress?"""
    return p.raid is not None and option in p.raid["inv"]


def raid_level(p: Player) -> int:
    return p.raid["level"] if p.raid else 0


def stages(kind: Raid, run: Run) -> list[Stage]:
    if "stages" not in run:  # saved before runs kept them
        run["stages"] = kind.plan(run["inv"])
    found: list[Stage] = run["stages"]
    return found


def open_steps(kind: Raid, run: Run) -> list[str]:
    """What can be done now: the first stage that is not finished, less what is done."""
    for steps, needed in stages(kind, run):
        left = [step for step in steps if step not in run["done"]]
        if len(steps) - len(left) < needed:
            return left
    return []


def step_in(kind: Raid, room: str) -> str | None:
    return next((name for name, step in kind.steps.items() if step.room == room), None)

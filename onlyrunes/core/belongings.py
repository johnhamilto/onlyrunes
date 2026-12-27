"""The parts of a player that have fields of their own, and how each is saved."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, fields
from typing import Any, Self


@dataclass
class Belonging:
    """A part of a player. A save holds it as an object with one key for each field."""

    def to_save(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_save(cls, saved: Mapping[str, Any]) -> Self:
        """Fields missing from the save keep their defaults."""
        return cls(**{f.name: saved[f.name] for f in fields(cls) if f.name in saved})


@dataclass
class Home(Belonging):
    """What the house upgrades remember."""

    nests_at: int = 0  # `Player.actions` when the bird table was last emptied
    monsters: list[str] = field(default_factory=list)  # kept in the dungeon
    mounted: list[str] = field(default_factory=list)  # bosses in the trophy hall
    fused: list[str] = field(default_factory=list)  # the two rings in the fused ring
    capes: list[str] | None = None  # skills whose cape hangs on the rack; None: never used

    def to_save(self) -> dict[str, Any]:
        saved = super().to_save()
        if self.capes is None:
            del saved["capes"]
        return saved


@dataclass
class CarpentryJob(Belonging):
    """A repair job from a carpentry contract."""

    tier: str
    town: str  # the room it is in
    planks: int
    bars: int  # steel bars: 0 or 1
    client: str


@dataclass
class Carpentry(Belonging):
    """The current contract, and what the finished ones earned."""

    job: CarpentryJob | None = None
    points: int = 0
    done: int = 0
    outfit: bool = False  # owns the carpenter's outfit

    @classmethod
    def from_save(cls, saved: Mapping[str, Any]) -> Self:
        job = saved.get("job")
        return super().from_save({**saved, "job": CarpentryJob.from_save(job) if job else None})


@dataclass
class SlayerTask(Belonging):
    monster: str
    amount: int
    remaining: int


@dataclass
class Kingdom(Belonging):
    """Miscellania, once you rule it."""

    coffers: int = 0
    focus: str = "wood"  # what the workers gather
    at: int = 0  # `Player.actions` when the stores were last collected

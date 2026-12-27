"""Shared wording for completions."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.core.completions import Offer
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS
from onlyrunes.core.term import XP_RATE


def recipe(p: Player, skill: str, level: int, mats: dict[str, int], xp: float) -> tuple[str, bool]:
    """(note, usable) for something made from materials you carry."""
    if p.lvl(skill) < level:
        return f"Needs {skill} {level}", False
    short = [f"{q - p.count(i):,} more {i}" for i, q in mats.items() if p.count(i) < q]
    if short:
        return "Needs " + ", ".join(short), False
    times = min(p.count(i) // q for i, q in mats.items())
    uses = ", ".join(f"{q} {i}" for i, q in mats.items())
    return (f"Uses {uses}. You can make {times:,}. {int(xp * XP_RATE):,} XP each", True)


def have(
    p: Player, names: dict[str, Any] | list[str], note: Callable[..., Any] | None = None
) -> list[Offer]:
    return [
        (i, note(i) if note else f"You have {p.count(i):,}", True)
        for i in sorted(names)
        if p.count(i)
    ]


def monster_note(m: str) -> str:
    d = MONSTERS[m]
    weak = d.get("weakness") or d.get("weak")
    return f"Level {d.get('level', '?')}, {d['hp']} hitpoints, max hit {d['max_hit']}" + (
        f", weak to {weak}" if weak else ""
    )

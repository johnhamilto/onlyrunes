"""Finds the skill, item, amount or boss that a typed argument means."""

from __future__ import annotations

from collections.abc import Collection
from enum import Enum
from typing import Final

from onlyrunes.core.term import say
from onlyrunes.core.xp import SKILLS


def resolve_skill(name: str) -> str | None:
    """Match a (possibly abbreviated) skill name; return the skill or None."""
    name = (name or "").strip().lower()
    if name in SKILLS:
        return name
    matches = [s for s in SKILLS if s.startswith(name)]
    return matches[0] if len(matches) == 1 else None


def parse_item_qty(arg: str) -> tuple[str, int]:
    parts = arg.strip().lower().rsplit(" ", 1)
    if len(parts) == 2 and parts[1].isdigit():
        return parts[0], int(parts[1])
    return arg.strip().lower(), 1


class Asked(Enum):
    """The answer of `resolve_named` when it has already asked "which one?"."""

    ASKED = "asked"


ASKED: Final = Asked.ASKED


def resolve_named(name: str, pool: Collection[str]) -> str | Asked | None:
    """Resolve a (possibly partial) item name against a pool of names, the
    way 'eat trout' finds cooked trout. Returns the resolved name, None
    (nothing close — the caller prints its own refusal), or ASKED (it was
    ambiguous and we listed the choices, so the caller should just stop)."""
    if not name or name in pool:
        return name if name in pool else None
    near = sorted(i for i in pool if name in i)
    if len(near) == 1:
        return near[0]
    if near:
        say("Which one? " + ", ".join(near[:8]) + (" …" if len(near) > 8 else ""), "grey")
        return ASKED
    return None


DIRECTIONS = {"n": "north", "s": "south", "e": "east", "w": "west", "u": "up", "d": "down"}


def pick_boss(want: str, pool: Collection[str]) -> str | None:
    """The first name in the pool that contains `want`; an exact match comes first."""
    return want if want in pool else next((b for b in pool if want and want in b), None)

"""What the boss modules share: animations, movesets, hits and the entry in the monster tables."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.core.animation import tint
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSSES,
    MONSTER_ART,
    MONSTER_TURNS,
    MONSTERS,
    Monster,
    add_mob,
)
from onlyrunes.core.term import paint
from onlyrunes.systems.combat.attacks import Action, Effect

Frames = Callable[..., list[str]]
Drop = tuple[str, int, int, float]


# --- animations ------------------------------------------------------------------
def fx(*pairs: Any) -> list[str]:
    """Build an animation from (art, styles...) tuples."""
    return [tint(art, *styles) for art, *styles in pairs]


def frames(*pairs: Any) -> Frames:
    """A function that builds this animation, for intros, deaths and attacks."""

    def build(_name: str = "") -> list[str]:
        return fx(*pairs)

    return build


# --- the tables ------------------------------------------------------------------
def add_boss(
    name: str,
    stats: dict[str, Any],
    drops: list[Drop],
    turn: Action | None = None,
    *,
    intro: Frames | None = None,
    death: Frames | None = None,
    art: str | None = None,
    members: bool = True,
    **marks: Any,
) -> None:
    """Add a monster that is a boss. Without a `turn` it hits like any other monster. `marks` are its special rules, such as flying=True."""
    add_mob(name, stats, drops, members=members, rank="boss")
    MONSTERS[name].update(boss=True, **marks)
    BOSSES.add(name)
    if turn:
        MONSTER_TURNS[name] = turn
    if intro:
        BOSS_INTRO[name] = intro
    if death:
        BOSS_DEATH[name] = death
    if art:
        MONSTER_ART[name] = art


# --- effects of an attack that hit -----------------------------------------------
def drains(skill: str, levels: int, text: str, *styles: str) -> Effect:
    """Every hit lowers a skill."""

    def effect(p: Player, m: Monster, dmg: int) -> None:
        p.drain_stats(levels, skill)
        print("  " + paint(text, *styles))

    return effect


def poisons(chance: float, turns: int, text: str, *, over: int = 1) -> Effect:
    """A damaging hit may poison, unless `over` or more turns of poison are left."""

    def effect(p: Player, m: Monster, dmg: int) -> None:
        if dmg > 0 and p.poison < over and random.random() < chance:
            p.poison = turns
            print("  " + paint(text, "green"))

    return effect


def freezes(chance: float, text: str, *styles: str) -> Effect:
    """A damaging hit may freeze, so that the player's next action fails."""

    def effect(p: Player, m: Monster, dmg: int) -> None:
        if dmg > 0 and not p.frozen and random.random() < chance:
            p.frozen = True
            print("  " + paint(text, *styles))

    return effect


def tires(chance: float, energy: int, text: str, *styles: str) -> Effect:
    """A damaging hit may cost run energy."""

    def effect(p: Player, m: Monster, dmg: int) -> None:
        if dmg > 0 and random.random() < chance:
            p.run_energy = max(0, p.run_energy - energy)
            print("  " + paint(text, *styles))

    return effect


def bursts(chance: float, least: int, most: int, text: str, *styles: str) -> Effect:
    """A damaging hit may do a little more, but never kills. `text` holds {} for how much."""

    def effect(p: Player, m: Monster, dmg: int) -> None:
        if dmg > 0 and random.random() < chance:
            extra = min(random.randint(least, most), max(0, p.hp - 1))
            if extra:
                p.hp -= extra
                print("  " + paint(text.format(extra), *styles))

    return effect

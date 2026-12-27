"""The art and animations at the start and end of a fight."""

from __future__ import annotations

from onlyrunes.core.animation import animate, tint
from onlyrunes.core.banners import ART_SWORDS
from onlyrunes.core.tables import BOSS_DEATH, BOSS_INTRO, FAMILY_ART, MONSTER_ART
from onlyrunes.core.term import say, show_art

# Fallback for any boss without bespoke art.
GEN_ROAR = r"""
       \  |  /        R O A R !
     --=[ >< ]=--
       /  |  \
"""


def _generic_boss_intro(name: str) -> list[str]:
    # a boss with a portrait gets its own art flashed; GEN_ROAR otherwise
    art = MONSTER_ART.get(name, GEN_ROAR)
    return [
        tint(art, "grey"),
        tint(art, "bred", "bold"),
        tint(art, "byellow", "bold"),
        tint(art, "bred", "bold"),
    ]


def _generic_boss_death(name: str) -> list[str]:
    art = MONSTER_ART.get(name, GEN_ROAR)
    return [tint(art, "bred"), tint(art, "grey", "dim")]


def play_boss_intro(name: str) -> None:
    """Dramatic entrance animation when a boss fight begins."""
    say("The ground shudders — something ancient stirs.", "grey", "italic")
    builder = BOSS_INTRO.get(name, _generic_boss_intro)
    animate(builder(name), delay=0.16, center=True)


def play_boss_death(name: str) -> None:
    """Death throes animation."""
    builder = BOSS_DEATH.get(name, _generic_boss_death)
    animate(builder(name), delay=0.18, center=True)


def fallback_art(name: str) -> str | None:
    """Family silhouette for a monster with no portrait of its own."""
    for keys, art in FAMILY_ART:
        if any(k in name for k in keys):
            return art
    return None


RANK_COLOR = {
    "easy": "bgreen",
    "medium": "byellow",
    "hard": "orange",
    "elite": "bred",
    "boss": "bmagenta",
}


def show_portrait(name: str) -> None:
    """A monster's picture, for the first time that you fight it."""
    art = MONSTER_ART.get(name) or fallback_art(name)
    show_art(art or ART_SWORDS, "bred" if art else "grey")

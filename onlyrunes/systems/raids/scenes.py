"""Moving pictures that raids share: layered frames, and something rolling down lanes."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.animation import animate, tint


def layer_frames(*pairs: Any, delay: float = 0.14, still: str | None = None) -> None:
    animate([tint(art, *styles) for art, *styles in pairs], delay=delay, center=True, still=still)


LANE_THINGS = {
    "boulder": ("(####)", "brown"),
    "wave": ("~^~^~^", "bblue"),
    "bolt": (" \\/\\/ ", "bred"),
    "acid": (" oOoO ", "bgreen"),
    "web": ("#%#%#%", "bwhite"),
}


def lane_frames(lanes: int, open_lane: int, thing: str) -> list[str]:
    """Something rolling down every lane but one. The last frame still shows it."""
    solid, gap = LANE_THINGS[thing][0], "      "
    row = "|" + "|".join(f" {gap if n == open_lane else solid} " for n in range(1, lanes + 1)) + "|"
    blank = "|" + "|".join([" " * 8] * lanes) + "|"
    feet = "|" + "|".join(f"   {n}    " for n in range(1, lanes + 1)) + "|"
    return ["\n".join([row if y == at else blank for y in range(4)] + [feet]) for at in range(3)]

"""Moving pictures for the Tombs of Amascut: layered frames, Akkha's floor, lanes."""

from __future__ import annotations

from typing import Any

from onlyrunes.content.bosses.common import fx
from onlyrunes.core.animation import animate


def layer_frames(*pairs: Any, delay: float = 0.14, still: str | None = None) -> None:
    animate(fx(*pairs), delay=delay, center=True, still=still)


SECTIONS = ("hawk", "eye", "asp", "lotus")


def section_frame(lit: str | None = None) -> str:
    """Akkha's floor: four sections, one of them alight."""

    def cell(name: str) -> list[str]:
        on = name == lit
        fill = "#" * 14 if on else " " * 14
        word = f" {name.upper()} ".center(14, "#" if on else " ")
        return [fill, word, fill]

    rows = []
    for left, right in (SECTIONS[:2], SECTIONS[2:]):
        rows.append("+" + "-" * 14 + "+" + "-" * 14 + "+")
        rows += [f"|{a}|{b}|" for a, b in zip(cell(left), cell(right), strict=True)]
    return "\n".join([*rows, rows[0]])


def lane_frames(lanes: int, open_lane: int, thing: str) -> list[str]:
    """Something rolling down every lane but one. The last frame still shows it."""
    solid, gap = {
        "boulder": ("(####)", "      "),
        "wave": ("~^~^~^", "      "),
        "bolt": (" \\/\\/ ", "      "),
    }[thing]
    row = "|" + "|".join(f" {gap if n == open_lane else solid} " for n in range(1, lanes + 1)) + "|"
    blank = "|" + "|".join([" " * 8] * lanes) + "|"
    feet = "|" + "|".join(f"   {n}    " for n in range(1, lanes + 1)) + "|"
    return ["\n".join([row if y == at else blank for y in range(4)] + [feet]) for at in range(3)]

"""The floor of Akkha's room, for his memory test."""

from __future__ import annotations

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

"""Which items the Grand Exchange sells: only those you have had before."""

from __future__ import annotations

from onlyrunes.core.tables import ITEMS


# Herbs, potions, seeds and ore can be bought again once you have had one. Unique
# rewards and quest items still cannot.
def _open_trade() -> None:
    for i, d in ITEMS.items():
        if (
            d.get("no_ge")
            and d["value"] > 1
            and i
            not in (
                "dragon defender",
                "ava's attractor",
                "ava's accumulator",
                "ava's assembler",
                "vorkath's head",
                "imbued god cape",
            )
        ):
            del d["no_ge"]


_open_trade()

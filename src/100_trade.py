
# ===========================================================================
#  TRADE: the Grand Exchange sells you only what you have had before
# ===========================================================================
# Herbs, potions, seeds and ore can be bought again once you have had one. Unique
# rewards and quest items still cannot.
def _open_trade():
    for i, d in ITEMS.items():
        if d.get("no_ge") and d["value"] > 1 and i not in (
                "dragon defender", "ava's attractor", "ava's accumulator",
                "ava's assembler", "vorkath's head"):
            del d["no_ge"]


_open_trade()

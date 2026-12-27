"""The defenders of the Warriors' Guild: off-hand weapons, earned in order of tier."""

from __future__ import annotations

# (metal, attack and defence bonus, strength bonus, value)
DEFENDER_TIERS = [
    ("bronze", 3, 1, 300),
    ("iron", 5, 2, 700),
    ("steel", 8, 3, 1500),
    ("black", 11, 4, 3000),
    ("mithril", 14, 5, 6000),
    ("adamant", 17, 5, 12000),
    ("rune", 20, 6, 35000),
]
DEFENDER_ORDER = [f"{n} defender" for n, _a, _s, _v in DEFENDER_TIERS]
DRAGON_DEFENDER_CHANCE = 0.01

"""Troll country  (burthorpe, the warriors' guild, and the troll stronghold)."""

from __future__ import annotations

# Burthorpe sits north of Taverley. The Warriors' Guild weighs your arm at
# the door (attack + strength 130) and its cyclopes yield DEFENDERS tier by
# tier; Death Plateau climbs to the Troll Stronghold and the peak of
# Trollheim — where a crack in the mountain drops into the God Wars.

# --- defenders: off-hand weapons, earned in order ---------------------------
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

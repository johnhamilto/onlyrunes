"""Notes on what each skill cape does, and the cape rack for your house."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, HOUSE_UPGRADES
from onlyrunes.systems.house.cape_rack import CAPE_PERKS

for _s, _perk in CAPE_PERKS.items():
    EFFECT_NOTES[f"{_s} cape"] = _perk + ", while worn or on your cape rack"
HOUSE_UPGRADES["cape rack"] = (
    78,
    {"any": 1},
    {"mahogany plank": 25, "gold bar": 10, "coins": 250000},
    3500,
    "skill capes on it work everywhere, all at once ('rack')",
)

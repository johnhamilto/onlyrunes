"""Higher seeds, more farming patches, and what bird's nests and monsters add to them."""

from __future__ import annotations

from onlyrunes.core.tables import MONSTERS, ROOMS, add_item
from onlyrunes.systems.skills.farming import NEW_SEEDS, SEEDS
from onlyrunes.systems.skills.nests import NEST_LOOT

for _s, (_row, _v) in NEW_SEEDS.items():
    SEEDS[_s] = _row
    add_item(_s, _v, members=True, no_ge=True)
for _rm in (
    "lumbridge_farm",
    "varrock_square",
    "falador_park",
    "taverley",
    "tree_gnome_stronghold",
):
    ROOMS[_rm].setdefault("patches", [])
    ROOMS[_rm]["patches"] = ROOMS[_rm]["patches"] + ["tree"]
    ROOMS[_rm]["desc"] += " There is room to grow a tree here."
NEST_LOOT += [
    ("acorn", 10),
    ("willow seed", 6),
    ("maple seed", 3),
    ("harralander seed", 5),
    ("toadflax seed", 3),
    ("avantoe seed", 2),
    ("snapdragon seed", 1),
    ("lantadyme seed", 1),
    ("dwarf weed seed", 1),
    ("torstol seed", 0.5),
    ("irit seed", 3),
    ("kwuarm seed", 2),
    ("cadantine seed", 1),
    ("yew seed", 1),
    ("magic seed", 0.5),
]
for _mob, _seed, _ch in (
    ("chaos druid", "irit seed", 0.05),
    ("aberrant spectre", "irit seed", 0.08),
    ("aberrant spectre", "kwuarm seed", 0.06),
    ("aberrant spectre", "cadantine seed", 0.04),
):
    MONSTERS[_mob]["drops"].append((_seed, 1, 1, _ch))

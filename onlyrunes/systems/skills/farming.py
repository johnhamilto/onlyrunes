"""Farming: seeds, how long crops take, and the list of your patches."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, command
from onlyrunes.core.term import banner, col, paint, say

# 'plant <seed>' at a patch, adventure elsewhere, come back and 'harvest'.
# 'farm' shows every patch you own, anywhere in the world.

Crop = dict[str, Any]  # {"seed": seed, "at": the action it was planted on}

# seed -> (patch type, level, actions to grow, product, min, max, xp/harvest)
Seed = tuple[str, int, int, str, int, int, float]
SEEDS: dict[str, Seed] = {
    "potato seed": ("allotment", 1, 30, "potato", 3, 6, 9),
    "onion seed": ("allotment", 5, 35, "onion", 3, 6, 11),
    "cabbage seed": ("allotment", 7, 40, "cabbage", 3, 6, 12),
    "sweetcorn seed": ("allotment", 20, 50, "sweetcorn", 3, 6, 19),
    "watermelon seed": ("allotment", 47, 70, "watermelon", 3, 5, 49),
    "guam seed": ("herb", 9, 45, "grimy guam", 3, 5, 13),
    "marrentill seed": ("herb", 14, 50, "grimy marrentill", 3, 5, 15),
    "tarromin seed": ("herb", 19, 55, "grimy tarromin", 3, 5, 18),
    "ranarr seed": ("herb", 32, 65, "grimy ranarr", 3, 5, 31),
}


def patch_state(p: Player, crop: Crop) -> tuple[bool, int]:
    """(ready?, actions left) for a planted crop."""
    grow = SEEDS[crop["seed"]][2]
    elapsed = p.actions - crop["at"]
    return elapsed >= grow, max(0, grow - elapsed)


def farm_gate(p: Player) -> bool:
    """May this player farm? Says why not."""
    if not p.members:
        say("Farming is a members skill. Type 'membership' to unlock it.", "bmagenta")
        return False
    return True


@command("farm", "patches", repeats=("farm",))
@extensible
def cmd_farm(p: Player, arg: str) -> bool | None:
    if not farm_gate(p):
        return None
    banner("Your Patches", color="green")
    farm = p.farm
    if not farm:
        say(
            "  Nothing planted anywhere. Patches: Lumbridge farm, Falador "
            "Park, Catherby, Ardougne, Canifis; trees also in Varrock, "
            "Taverley and the Gnome Stronghold. Stand at one and 'farm <seed>'. "
            "Get seeds from the Draynor "
            "seed stall, the Falador Park shop, or drops.",
            "grey",
        )
        return None
    for pid, crop in sorted(farm.items()):
        room, ptype = pid.split(":")
        ready, left = patch_state(p, crop)
        name = crop["seed"].replace(" seed", "")
        state = (
            paint("READY — 'farm' it!", "bgreen", "bold")
            if ready
            else paint(f"~{left} actions to go", "byellow")
        )
        print(
            "  "
            + paint(f"{col(ROOMS[room]['name'], 22)}", "white")
            + paint(f"{col(ptype, 10)}", "grey")
            + paint(f"{col(name, 12)}", "green")
            + state
        )
    say(f"  Lifetime crops harvested: {p.crops}", "grey")
    return None


# seed -> (its row in SEEDS, value). Nobody sells these. A tree's last number is the XP for the whole tree, where
# a crop's is per item picked. Levels and XP are Old School's.
NEW_SEEDS: dict[str, tuple[Seed, int]] = {
    "irit seed": (("herb", 44, 65, "grimy irit", 3, 5, 48.5), 60),
    "kwuarm seed": (("herb", 56, 65, "grimy kwuarm", 3, 5, 78), 200),
    "cadantine seed": (("herb", 67, 70, "grimy cadantine", 3, 5, 120), 300),
    "harralander seed": (("herb", 26, 60, "grimy harralander", 3, 5, 24), 20),
    "toadflax seed": (("herb", 38, 65, "grimy toadflax", 3, 5, 38.5), 60),
    "avantoe seed": (("herb", 50, 65, "grimy avantoe", 3, 5, 61.5), 90),
    "snapdragon seed": (("herb", 62, 70, "grimy snapdragon", 3, 5, 98.5), 500),
    "lantadyme seed": (("herb", 73, 70, "grimy lantadyme", 3, 5, 151.5), 300),
    "dwarf weed seed": (("herb", 79, 75, "grimy dwarf weed", 3, 5, 192), 300),
    "torstol seed": (("herb", 85, 75, "grimy torstol", 3, 5, 224.5), 800),
    "acorn": (("tree", 15, 240, "oak logs", 10, 20, 467.3), 50),
    "willow seed": (("tree", 30, 360, "willow logs", 10, 20, 1456.5), 200),
    "maple seed": (("tree", 45, 480, "maple logs", 10, 20, 3403.4), 1000),
    "yew seed": (("tree", 60, 600, "yew logs", 10, 20, 7069.9), 8000),
    "magic seed": (("tree", 75, 720, "magic logs", 10, 20, 13768.3), 25000),
}
_SEED_ALIAS = {"oak": "acorn", "oak seed": "acorn", "oak tree": "acorn"}
WATER_XP = 0.5  # of the crop's XP per item, for each watering


def crop_name(seed: str) -> str:
    return "oak" if seed == "acorn" else seed.replace(" seed", "")


def plant_xp(seed: str) -> float:
    xp = SEEDS[seed][6]
    return xp / 100 if SEEDS[seed][0] == "tree" else max(4, xp // 2)


def crop_xp(seed: str, qty: float) -> float:
    return SEEDS[seed][6] * (1 if SEEDS[seed][0] == "tree" else qty)


def seeds_for(p: Player, ptype: str, store: dict[str, int]) -> list[str]:
    """The seeds in a store that the player can plant in this kind of patch, best first."""
    own = [
        s
        for s in SEEDS
        if store.get(s, 0) > 0 and SEEDS[s][0] == ptype and p.lvl("farming") >= SEEDS[s][1]
    ]
    return sorted(own, key=lambda s: -SEEDS[s][1])


def best_seed(p: Player, ptype: str, store: dict[str, int]) -> str | None:
    """The highest-level seed of this kind in a store that the player can plant."""
    return next(iter(seeds_for(p, ptype, store)), None)


def patch_seed(p: Player, ptype: str) -> str | None:
    """What 'farm <patch>' would sow: the crop in it again, or the best held."""
    crop = p.farm.get(f"{p.location}:{ptype}")
    if crop and p.has(crop["seed"]):
        seed: str = crop["seed"]
        return seed
    return best_seed(p, ptype, p.inventory)


def find_seed(p: Player, want: str, patches: list[str]) -> str | None:
    want = _SEED_ALIAS.get(want, want)
    if want in SEEDS:
        return want
    hits = [s for s in SEEDS if want in s]
    return min(
        hits,
        key=lambda s: (SEEDS[s][0] not in patches, not p.has(s), not s.startswith(want)),
        default=None,
    )

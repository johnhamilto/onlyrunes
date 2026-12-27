"""Axe and pickaxe shops and speeds, rooftop courses, runite, and the higher rune altars."""

from __future__ import annotations

from onlyrunes.core.tables import (
    EFFECT_NOTES,
    ITEMS,
    REGIONS,
    ROCKS,
    ROOMS,
    RUNECRAFT,
    SHOPS,
    SMELT,
    SMITH_METAL_LVL,
    add_item,
)
from onlyrunes.systems.skills.tools import (
    ROOFTOPS,
    TOOL_LEVEL,
    TOOL_PRICES,
    TOOL_SECONDS,
    TOOL_SKILL,
)

for _kind, _prices in TOOL_PRICES.items():
    SHOPS[_kind + "s"] = {
        f"{_m} {_kind}": _c
        for _m, _c in zip(
            ("bronze", "iron", "steel", "mithril", "adamant", "rune"), _prices, strict=True
        )
    }
    for _n, _c in SHOPS[_kind + "s"].items():
        ITEMS[_n]["value"] = _c
ROOMS["axe_shop"] = dict(
    name="Lumbridge Axe Shop",
    desc="Axes of every metal hang in rows, from plain bronze to blue-green "
    "rune. The smith sharpens one at the back and nods at the price list. "
    "('shop')",
    exits={"out": "lumbridge_castle"},
    shop="axes",
)
REGIONS["axe_shop"] = "Lumbridge"
ROOMS["lumbridge_castle"]["exits"]["axes"] = "axe_shop"
ROOMS["lumbridge_castle"]["desc"] += " An axe shop stands by the south wall ('axes')."
ROOMS["dwarven_mine"]["shop"] = "pickaxes"
ROOMS["dwarven_mine"]["desc"] += " A dwarf sells pickaxes from a stall by the shaft ('shop')."
# --- axes and pickaxes say how fast they are ------------------------------------
for _n, _i in ITEMS.items():
    if _i.get("tool") in TOOL_SKILL:
        _t = _i["tier"]
        EFFECT_NOTES[_n] = (
            f"{TOOL_SECONDS[_t]:g}s an action in repeated runs, from "
            f"{TOOL_SKILL[_i['tool']]} level {TOOL_LEVEL[_t]}"
            + ("; " + EFFECT_NOTES[_n] if _n in EFFECT_NOTES else "")
        )
for _rm, (_lvl, _lap, _steps, _dmg) in ROOFTOPS.items():
    ROOMS[_rm]["agility_course"] = (_lvl, _lap / _steps, _dmg, _steps)
    ROOMS[_rm]["desc"] += " A rooftop course starts at a wall here ('agility')."
add_item("runite ore", 700, members=True, no_ge=True)
ROCKS["runite"] = ("runite ore", 85, 125)
SMELT["rune bar"] = ({"runite ore": 1, "coal": 8}, 85, 50)
SMITH_METAL_LVL["rune"] = 85
for _rm in ("mining_guild", "deep_wilderness"):
    ROOMS[_rm]["rocks"] = ROOMS[_rm].get("rocks", []) + ["runite"]
    ROOMS[_rm]["desc"] += " A vein of blue-green runite shows in the rock."
# --- blood runes ----------------------------------------------------------------
# Old School's Kourend altar gives 23.8 XP an essence; its Meiyerditch one 10.5.
RUNECRAFT["blood rune"] = (77, 23.8)
ROOMS["blood_altar"] = dict(
    name="Blood Altar",
    desc="A drained cistern below Slepe. The altar in the middle is wet, though "
    "nothing drips on it. ('craftrune' with rune essence)",
    exits={"up": "slepe"},
    altar="blood",
    members=True,
)
ROOMS["slepe"]["exits"]["cistern"] = "blood_altar"
ROOMS["slepe"]["desc"] += " Red-stained steps go down to a cistern ('cistern')."
REGIONS["blood_altar"] = "Morytania"
# --- cosmic and astral runes ------------------------------------------------------
RUNECRAFT.update({"cosmic rune": (27, 8), "astral rune": (40, 8.7)})
ROOMS["cosmic_altar"] = dict(
    name="Cosmic Altar",
    desc="A shed door in the swamp, and behind it far too much sky. An altar stands in "
    "the middle of it. ('craftrune' with rune essence)",
    exits={"out": "swamp"},
    altar="cosmic",
    members=True,
)
ROOMS["swamp"]["exits"]["shed"] = "cosmic_altar"
ROOMS["swamp"]["desc"] += " A small shed leans among the reeds ('shed')."
REGIONS["cosmic_altar"] = "Lumbridge"

# ===========================================================================
#  AXES AND PICKAXES: two shops, Old School prices, and what each tier does
# ===========================================================================
# The value is the shop price, so the Grand Exchange does not undercut them.
_TOOL_PRICES = {"axe": (16, 56, 200, 520, 1280, 12800),
                "pickaxe": (1, 140, 500, 1300, 3200, 32000)}
for _kind, _prices in _TOOL_PRICES.items():
    SHOPS[_kind + "s"] = {
        f"{_m} {_kind}": _c for _m, _c in zip(
            ("bronze", "iron", "steel", "mithril", "adamant", "rune"), _prices)}
    for _n, _c in SHOPS[_kind + "s"].items():
        ITEMS[_n]["value"] = _c

ROOMS["axe_shop"] = dict(
    name="Lumbridge Axe Shop",
    desc="Axes of every metal hang in rows, from plain bronze to blue-green "
         "rune. The smith sharpens one at the back and nods at the price list. "
         "('shop')",
    exits={"out": "lumbridge_castle"}, shop="axes")
REGIONS["axe_shop"] = "Lumbridge"
ROOMS["lumbridge_castle"]["exits"]["axes"] = "axe_shop"
ROOMS["lumbridge_castle"]["desc"] += " An axe shop stands by the south wall ('axes')."
ROOMS["dwarven_mine"]["shop"] = "pickaxes"
ROOMS["dwarven_mine"]["desc"] += (" A dwarf sells pickaxes from a stall by the "
                                  "shaft ('shop').")

# --- axes and pickaxes say how fast they are ------------------------------------
for _n, _i in ITEMS.items():
    if _i.get("tool") in TOOL_SKILL:
        _t = _i["tier"]
        EFFECT_NOTES[_n] = (
            f"{TOOL_SECONDS[_t]:g}s an action in repeated runs, from "
            f"{TOOL_SKILL[_i['tool']]} level {TOOL_LEVEL[_t]}"
            + ("; " + EFFECT_NOTES[_n] if _n in EFFECT_NOTES else ""))

# ===========================================================================
#  ROOFTOP AGILITY AND RUNITE
# ===========================================================================
# place: (level, XP a lap, obstacles, damage from a fall). One action is one
# obstacle, so a lap's XP is shared out over its obstacles. The numbers are
# Old School's, without the diary bonuses.
ROOFTOPS = {
    "draynor_village": (1, 120, 7, 2), "al_kharid_square": (20, 216, 8, 3),
    "varrock_square": (30, 270, 9, 3), "canifis": (40, 240, 8, 4),
    "falador_square": (50, 586, 13, 4), "seers_village": (60, 570, 6, 5),
    "pollnivneach": (70, 890, 9, 6), "rellekka": (80, 780, 7, 7),
    "ardougne": (90, 889, 7, 8),
}
for _rm, (_lvl, _lap, _n, _dmg) in ROOFTOPS.items():
    ROOMS[_rm]["agility_course"] = (_lvl, _lap / _n, _dmg, _n)
    ROOMS[_rm]["desc"] += " A rooftop course starts at a wall here ('agility')."

add_item("runite ore", 700, members=True, no_ge=True)
ROCKS["runite"] = ("runite ore", 85, 125)
ROCK_CHANCE = {"runite": 0.3}       # of the usual success rate: it is scarce
SMELT["rune bar"] = ({"runite ore": 1, "coal": 8}, 85, 50)
SMITH_METAL_LVL["rune"] = 85
# rune gear spreads over the last levels, as in Old School
SMITH_LEVELS = {"rune dagger": 85, "rune sword": 89, "rune scimitar": 90,
                "rune full helm": 92, "rune kiteshield": 97, "rune platelegs": 99,
                "rune platebody": 99}
for _rm in ("mining_guild", "deep_wilderness"):
    ROOMS[_rm]["rocks"] = ROOMS[_rm].get("rocks", []) + ["runite"]
    ROOMS[_rm]["desc"] += " A vein of blue-green runite shows in the rock."


def _smith_level(metal, kind):
    return SMITH_LEVELS.get(f"{metal} {kind}", SMITH_METAL_LVL[metal] + SMITH_BARS[kind])

# --- blood runes ----------------------------------------------------------------
# Old School's Kourend altar gives 23.8 XP an essence; its Meiyerditch one 10.5.
RUNECRAFT["blood rune"] = (77, 23.8)
ROOMS["blood_altar"] = dict(name="Blood Altar",
    desc="A drained cistern below Slepe. The altar in the middle is wet, though "
         "nothing drips on it. ('craftrune' with rune essence)",
    exits={"up": "slepe"}, altar="blood", members=True)
ROOMS["slepe"]["exits"]["cistern"] = "blood_altar"
ROOMS["slepe"]["desc"] += " Red-stained steps go down to a cistern ('cistern')."
REGIONS["blood_altar"] = "Morytania"

# --- cosmic and astral runes ------------------------------------------------------
RUNECRAFT.update({"cosmic rune": (27, 8), "astral rune": (40, 8.7)})
ROOMS["cosmic_altar"] = dict(name="Cosmic Altar",
    desc="A shed door in the swamp, and behind it far too much sky. An altar stands in "
         "the middle of it. ('craftrune' with rune essence)",
    exits={"out": "swamp"}, altar="cosmic", members=True)
ROOMS["swamp"]["exits"]["shed"] = "cosmic_altar"
ROOMS["swamp"]["desc"] += " A small shed leans among the reeds ('shed')."
REGIONS["cosmic_altar"] = "Lumbridge"

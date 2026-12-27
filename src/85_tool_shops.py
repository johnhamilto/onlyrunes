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

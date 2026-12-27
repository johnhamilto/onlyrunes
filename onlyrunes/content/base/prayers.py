"""The prayers of the ordinary book, and the ancient curses."""

from __future__ import annotations

from onlyrunes.core.tables import CURSES, PRAYERS

# Prayers: name -> (level, drain_per_round, {boost pct}, protect_style)
# boosts are fractional bonuses to effective combat levels while active.
PRAYERS.update(
    {
        "thick skin": (1, 0.15, {"defence": 0.05}, None),
        "burst of strength": (4, 0.15, {"strength": 0.05}, None),
        "clarity of thought": (7, 0.15, {"attack": 0.05}, None),
        "rock skin": (10, 0.30, {"defence": 0.10}, None),
        "superhuman strength": (13, 0.30, {"strength": 0.10}, None),
        "improved reflexes": (16, 0.30, {"attack": 0.10}, None),
        "steel skin": (28, 0.60, {"defence": 0.15}, None),
        "ultimate strength": (31, 0.60, {"strength": 0.15}, None),
        "incredible reflexes": (34, 0.60, {"attack": 0.15}, None),
        "protect from magic": (37, 0.60, {}, "magic"),
        "protect from missiles": (40, 0.60, {}, "ranged"),
        "protect from melee": (43, 0.60, {}, "melee"),
    }
)
# The regular prayers follow Old School. The curses, and the quest that opens
# them, come from RuneScape (The Temple at Senntisten), shortened; their levels
# are RuneScape's, their strength is set for this game.
# name: (level, drain a round, {boost}, protects against)
PRAYERS.update(
    {
        "hawk eye": (26, 0.30, {"ranged": 0.10}, None),
        "mystic lore": (27, 0.30, {"magic": 0.10, "mdmg": 0.01}, None),
        "eagle eye": (44, 0.60, {"ranged": 0.15}, None),
        "mystic might": (45, 0.60, {"magic": 0.15, "mdmg": 0.02}, None),
        "redemption": (49, 0.30, {}, None),
        "chivalry": (60, 0.60, {"attack": 0.15, "strength": 0.18, "defence": 0.20}, None),
        "piety": (70, 1.20, {"attack": 0.20, "strength": 0.23, "defence": 0.25}, None),
        "rigour": (74, 1.20, {"ranged": 0.20, "rstr": 0.23, "defence": 0.25}, None),
        "augury": (77, 1.20, {"magic": 0.25, "mdmg": 0.04, "defence": 0.25}, None),
    }
)
CURSES.update(
    {
        "sap warrior": (50, 0.30, {}, None),
        "sap ranger": (52, 0.30, {}, None),
        "sap mage": (54, 0.30, {}, None),
        "sap defence": (57, 0.30, {}, None),
        "deflect magic": (65, 0.80, {}, "magic"),
        "deflect missiles": (68, 0.80, {}, "ranged"),
        "deflect melee": (71, 0.80, {}, "melee"),
        "leech attack": (74, 0.60, {"attack": 0.05}, None),
        "leech ranged": (76, 0.60, {"ranged": 0.05}, None),
        "leech magic": (78, 0.60, {"magic": 0.05}, None),
        "leech defence": (80, 0.60, {"defence": 0.05}, None),
        "leech strength": (82, 0.60, {"strength": 0.05}, None),
        "leech energy": (84, 0.60, {}, None),
        "leech special": (86, 0.60, {}, None),
        "soul split": (92, 0.80, {}, None),
        "turmoil": (95, 1.40, {"attack": 0.22, "strength": 0.26, "defence": 0.20}, None),
        "anguish": (95, 1.40, {"ranged": 0.22, "rstr": 0.26, "defence": 0.20}, None),
        "torment": (95, 1.40, {"magic": 0.28, "mdmg": 0.06, "defence": 0.20}, None),
    }
)
_regular = {n: PRAYERS[n] for n in sorted(PRAYERS, key=lambda n: PRAYERS[n][0])}
PRAYERS.clear()  # listed by level, then the curses
PRAYERS.update(_regular, **CURSES)

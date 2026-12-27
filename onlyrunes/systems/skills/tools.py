"""Tools and skilling numbers: speeds, prices, rooftop courses and smithing levels."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, SMITH_BARS, SMITH_METAL_LVL
from onlyrunes.core.term import clamp


def gather_chance(level: int, req: int) -> float:
    return clamp(0.45 + (level - req) * 0.03, 0.45, 0.95)


# Seconds per action by tool tier: bronze, iron, steel, (black), mithril,
# adamant, rune, dragon; and the level that lets you use the tool's full speed.
TOOL_SECONDS = (0.6, 0.55, 0.5, 0.5, 0.45, 0.4, 0.35, 0.3)
TOOL_LEVEL = (1, 1, 6, 11, 21, 31, 41, 61)
TOOL_SKILL = {"axe": "woodcutting", "pickaxe": "mining"}


def best_tool(p: Player, kind: str) -> str | None:
    """The fastest axe or pickaxe you carry or wield and have the level for."""
    own = [
        i
        for i in [*p.inventory, p.equipment.get("weapon")]
        if i
        and ITEMS.get(i, {}).get("tool") == kind
        and p.lvl(TOOL_SKILL[kind]) >= TOOL_LEVEL[ITEMS[i]["tier"]]
    ]
    return max(own, key=lambda i: ITEMS[i]["tier"], default=None)


# The value is the shop price, so the Grand Exchange does not undercut them.
TOOL_PRICES = {"axe": (16, 56, 200, 520, 1280, 12800), "pickaxe": (1, 140, 500, 1300, 3200, 32000)}
# place: (level, XP a lap, obstacles, damage from a fall). One action is one
# obstacle, so a lap's XP is shared out over its obstacles. The numbers are
# Old School's, without the diary bonuses.
ROOFTOPS = {
    "draynor_village": (1, 120, 7, 2),
    "al_kharid_square": (20, 216, 8, 3),
    "varrock_square": (30, 270, 9, 3),
    "canifis": (40, 240, 8, 4),
    "falador_square": (50, 586, 13, 4),
    "seers_village": (60, 570, 6, 5),
    "pollnivneach": (70, 890, 9, 6),
    "rellekka": (80, 780, 7, 7),
    "ardougne": (90, 889, 7, 8),
}
ROCK_CHANCE = {"runite": 0.3}  # of the usual success rate: it is scarce
# rune gear spreads over the last levels, as in Old School
SMITH_LEVELS = {
    "rune dagger": 85,
    "rune sword": 89,
    "rune scimitar": 90,
    "rune full helm": 92,
    "rune kiteshield": 97,
    "rune platelegs": 99,
    "rune platebody": 99,
}


def smith_level(metal: str, kind: str) -> int:
    return SMITH_LEVELS.get(f"{metal} {kind}", SMITH_METAL_LVL[metal] + SMITH_BARS[kind])

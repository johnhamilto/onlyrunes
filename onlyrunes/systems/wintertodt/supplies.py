"""What is in a supply crate: things for the skills you have, and now and then a rare one."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.term import say
from onlyrunes.systems.records.collection_log import MINIGAME_UNIQUES, log_loot

SOURCE = "wintertodt"
#: chance for each crate. Old School's are far lower, for far longer play.
UNIQUES: dict[str, float] = {
    "pyromancer hood": 1 / 50,
    "pyromancer garb": 1 / 50,
    "pyromancer robe": 1 / 50,
    "pyromancer boots": 1 / 50,
    "warm gloves": 1 / 50,
    "bruma torch": 1 / 50,
    "tome of fire": 1 / 150,
    "dragon axe": 1 / 300,
    "phoenix": 1 / 500,
}
MINIGAME_UNIQUES["wintertodt"] = (SOURCE, UNIQUES)
ONE_IS_ENOUGH = set(UNIQUES) - {"dragon axe"}
#: skill -> [(level, item, fewest, most)]: one of the best three you have the level for
SUPPLIES: dict[str, list[tuple[int, str, int, int]]] = {
    "woodcutting": [
        (1, "oak logs", 15, 30),
        (30, "willow logs", 15, 30),
        (35, "teak logs", 12, 24),
        (45, "maple logs", 12, 24),
        (50, "mahogany logs", 10, 20),
        (60, "yew logs", 10, 20),
        (75, "magic logs", 6, 14),
        (90, "redwood logs", 6, 12),
    ],
    "herblore": [
        (1, "grimy guam", 4, 8),
        (5, "grimy marrentill", 4, 8),
        (25, "grimy ranarr", 2, 5),
        (40, "grimy irit", 3, 6),
        (48, "grimy avantoe", 3, 6),
        (54, "grimy kwuarm", 3, 6),
        (65, "grimy cadantine", 3, 6),
        (67, "grimy lantadyme", 3, 6),
        (75, "grimy torstol", 2, 4),
    ],
    "mining": [
        (1, "iron ore", 12, 24),
        (20, "silver ore", 10, 20),
        (30, "coal", 15, 30),
        (40, "gold ore", 10, 20),
        (55, "mithril ore", 8, 16),
        (70, "adamantite ore", 6, 12),
        (85, "runite ore", 2, 5),
    ],
    "fishing": [
        (1, "raw anchovies", 10, 20),
        (30, "raw salmon", 8, 16),
        (35, "raw tuna", 8, 16),
        (40, "raw lobster", 8, 16),
        (50, "raw swordfish", 8, 16),
        (62, "raw monkfish", 6, 12),
        (76, "raw shark", 5, 10),
    ],
    "crafting": [
        (1, "uncut sapphire", 3, 6),
        (27, "uncut emerald", 2, 5),
        (34, "uncut ruby", 2, 4),
        (43, "uncut diamond", 1, 3),
    ],
    "farming": [
        (1, "guam seed", 2, 5),
        (15, "acorn", 1, 2),
        (30, "willow seed", 1, 2),
        (32, "ranarr seed", 1, 3),
        (45, "maple seed", 1, 2),
        (60, "yew seed", 1, 1),
        (62, "snapdragon seed", 1, 2),
        (75, "magic seed", 1, 1),
        (85, "torstol seed", 1, 2),
    ],
}


def crates_for(points: int) -> int:
    """None below 500 points. Then two, one more for each 500, and a chance for the rest."""
    if points < 500:
        return 0
    whole, rest = divmod(points, 500)
    return 1 + whole + (random.random() < rest / 500)


def _rare(p: Player) -> str | None:
    roll = random.random()
    for item, chance in UNIQUES.items():
        if roll < chance:
            have_one = item in ONE_IS_ENOUGH and item in p.owned
            return None if have_one else item
        roll -= chance
    return None


def open_crate(p: Player) -> tuple[str, int]:
    rare = _rare(p)
    if rare:
        p.add(rare)
        log_loot(p, rare, 1, SOURCE)
        say(f"  In the crate lies something rare: {rare.upper()}!", "gold", "bold")
        return rare, 1
    skill = random.choice(list(SUPPLIES))
    item, low, high = random.choice(
        [row[1:] for row in SUPPLIES[skill] if p.base_lvl(skill) >= row[0]][-3:]
    )
    n = random.randint(low, high)
    p.add(item, n)
    log_loot(p, item, n, SOURCE)
    return item, n

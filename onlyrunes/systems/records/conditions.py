"""Yes-or-no questions about a player's record, shared by the achievements and the goals."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.quests.journal import quest_stage

Condition = Callable[[Player], bool]

GOD_WARS_GENERALS = ("general graardor", "kree'arra", "k'ril tsutsaroth", "commander zilyana")
DAGANNOTH_KINGS = ("dagannoth rex", "dagannoth prime", "dagannoth supreme")
WILDERNESS_WARLORDS = ("callisto", "venenatis", "vet'ion", "corporeal beast")
SLAYER_BOSSES = (
    "kraken",
    "cerberus",
    "abyssal sire",
    "grotesque guardians",
    "thermonuclear smoke devil",
)


def beaten(*bosses: str) -> Condition:
    """Has the player killed every one of these bosses?"""
    return lambda p: all(boss in p.bosses for boss in bosses)


def finished(quest: str) -> Condition:
    return lambda p: quest_stage(p, quest) == "complete"


def not_yet(condition: Condition) -> Condition:
    return lambda p: not condition(p)


def quests_done(p: Player) -> int:
    return sum(quest_stage(p, quest) == "complete" for quest in ALL_QUESTS)


def mastered_skills(p: Player) -> int:
    """How many skills are at level 99, potions not counted."""
    return sum(p.base_lvl(s) >= 99 for s in SKILLS)

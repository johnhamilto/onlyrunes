"""Waterfall."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    QUEST_TALK,
)
from onlyrunes.core.term import banner, say
from onlyrunes.systems.quests.journal import quest_stage


def talk_almera(p: Player) -> None:
    stage = quest_stage(p, "waterfall_quest")
    if stage == "not_started":
        banner("Quest Start: Waterfall Quest", color="purple", line_color="bmagenta")
        say(
            "Almera: \"My boy Hudon's obsessed with the treasure of "
            "BAXTORIAN, the elf-king drowned under these falls. They say "
            "only Glarial's amulet opens his halls — her grave lies "
            'somewhere by the water. Mind the currents, dear."'
        )
        p.quests["waterfall_quest"] = "started"
    elif stage == "started":
        say("Almera: \"Glarial's grave is close — 'search' by the falls.\"")
    elif stage == "amulet":
        say(
            'Almera: "The amulet! Then the way behind the water is open '
            "('cave'). Mind the giants, dear.\""
        )
    else:
        say('Almera: "Hudon still hasn\'t done the dishes, treasure or no."')


QUEST_TALK["waterfall_quest"] = talk_almera
# --- Merlin's Crystal (6 QP) -----------------------------------------------------
ALL_QUESTS["merlins_crystal"] = "Merlin's Crystal"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["merlins_crystal"] = 6
NPC_NAMES["merlins_crystal"] = "King Arthur"
NPC_NAMES["lady_lake"] = "The Lady of the Lake"
QUEST_STARTS["merlins_crystal"] = "King Arthur, Camelot (by Seers' Village)"
QUEST_HINTS["merlins_crystal"] = {
    "excalibur": "seek the Lady of the Lake in Catherby — bring bread",
    "shatter": "strike the crystal atop Camelot ('search') with Excalibur",
}

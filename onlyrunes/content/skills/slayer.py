"""The slayer masters Turael and Duradel, and notes on slayer gear."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, NPC_NAMES, QUEST_TALK, ROOMS
from onlyrunes.systems.skills.slayer import talk_duradel, talk_turael

QUEST_TALK["turael"] = talk_turael
QUEST_TALK["duradel"] = talk_duradel
NPC_NAMES["turael"] = "Turael"
NPC_NAMES["duradel"] = "Duradel"
ROOMS["taverley"]["npc"] = "turael"
ROOMS["taverley"]["desc"] += " Turael, the gentlest of slayer masters, trims his hedge."
ROOMS["brimhaven"]["npc"] = "duradel"
ROOMS["brimhaven"]["desc"] += " Duradel watches the docks, arms crossed."
EFFECT_NOTES.update(
    {
        "earmuffs": "blocks a banshee's scream (a slayer helmet also works)",
        "mirror shield": "reflects a basilisk's gaze",
        "rock hammer": "shatters dying gargoyles before their stone reforms",
    }
)
EFFECT_NOTES["slayer helmet"] = (
    "+15% accuracy and damage against your slayer task; blocks banshee screams and spectre stench"
)

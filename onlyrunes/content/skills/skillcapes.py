"""Skilling synergies  (jewellery enchanting, thieving stalls)."""

from __future__ import annotations

from onlyrunes.core.tables import NPC_NAMES, QUEST_TALK, ROOMS, SHOPS, add_item
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.skills.skillcapes import SKILLCAPE_PRICE, talk_wise_old_man

for _s in SKILLS:
    add_item(
        f"{_s} cape",
        SKILLCAPE_PRICE,
        equip={
            "dstab": 9,
            "dslash": 9,
            "dcrush": 9,
            "dmagic": 9,
            "drange": 9,
            "prayer": 1,
            "slot": "cape",
            "req": {_s: 99},
        },
    )
QUEST_TALK["skillcape"] = talk_wise_old_man
NPC_NAMES["skillcape"] = "the Wise Old Man"
ROOMS["draynor_village"]["npc"] = ["vampyre_slayer", "witch_potion", "skillcape"]
ROOMS["draynor_village"]["desc"] += " The Wise Old Man watches the street from his doorway."
# Enchanting: gem rings become magic rings with real effects (cosmic runes,
# magic xp). Stalls: Varrock's tea stall and the Ardougne market give
# thieving a proper ladder beyond pickpocketing.
SHOPS["rune"]["cosmic rune"] = 120

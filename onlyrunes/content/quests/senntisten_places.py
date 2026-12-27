"""The Temple at Senntisten: its rooms, relics, ice demon and journal entry (temple_senntisten.py has the talk)."""

from __future__ import annotations

from onlyrunes.core.tables import (
    ALL_QUESTS,
    EFFECT_NOTES,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_SPAWNS,
    QUEST_STARTS,
    REGIONS,
    ROOMS,
    add_item,
    add_mob,
)
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.records.quest_items import QUEST_GIVES, QUEST_NEEDS

for _i, _note in {
    "barrows icon": "taken from the last of the six brothers. It is cold",
    "frostenhorn": "a horn of ice that does not melt",
}.items():
    add_item(_i, 1, members=True, no_ge=True)
    EFFECT_NOTES[_i] = _note
add_mob(
    "ice demon",
    {
        "abonus": 30,
        "atktype": ["magic", "crush"],
        "att": 95,
        "cb": 98,
        "dstab": 45,
        "dslash": 45,
        "dcrush": 40,
        "dmagic": 5,
        "drange": 45,
        "def": 80,
        "hp": 120,
        "maxhit": 13,
        "str": 95,
        "weak": "magic",
    },
    [("coins", 500, 2000, 1.0)],
    members=True,
    rank="elite",
)
ROOMS.update(
    {
        "digsite": dict(
            name="The Digsite",
            desc="Ropes, trenches and careful labels, east of Varrock. DR NABANIK "
            "watches one shaft and nothing else ('talk'). It goes down to a buried "
            "temple ('temple').",
            exits={"west": "varrock_east_bank", "temple": "senntisten"},
            npc="ts_nabanik",
            members=True,
        ),
        "senntisten": dict(
            name="Temple of Senntisten",
            desc="A temple under the trenches, older than Varrock. Four seals surround "
            "an altar that casts no shadow.",
            exits={"up": "digsite"},
            prayer_altar=True,
            members=True,
        ),
        "ghorrock": dict(
            name="Ghorrock Fortress",
            desc="A fortress in the northern ice. A wall of ice fills the gatehouse.",
            exits={"south": "trollheim"},
            members=True,
        ),
    }
)
ROOMS["senntisten"]["qlock"] = (
    "temple_senntisten",
    ("relics", "thawed", "complete"),
    "Dr Nabanik steps in front of the shaft. (Quest: The "
    "Temple at Senntisten, Ali the Wise in Nardah)",
)
ROOMS["varrock_east_bank"]["exits"]["digsite"] = "digsite"
ROOMS["varrock_east_bank"]["desc"] += " A path leads to an excavation ('digsite')."
ROOMS["trollheim"]["exits"]["north"] = "ghorrock"
ROOMS["trollheim"]["desc"] += " A frozen road goes north to Ghorrock."
REGIONS.update({"digsite": "Varrock", "senntisten": "Varrock", "ghorrock": "Asgarnia"})
ROOMS["nardah"]["npc"] = "temple_senntisten"
ROOMS["nardah"]["desc"] += " ALI THE WISE reads in the northern house."
ALL_QUESTS["temple_senntisten"] = "The Temple at Senntisten"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["temple_senntisten"] = 2
QUEST_STARTS["temple_senntisten"] = "Ali the Wise, Nardah"
NPC_NAMES.update({"temple_senntisten": "Ali the Wise", "ts_nabanik": "Dr Nabanik"})
QUEST_HINTS["temple_senntisten"] = {
    "nabanik": "see Dr Nabanik at the Digsite, east of Varrock",
    "relics": "bring two relics to the temple below the Digsite: an icon from the "
    "Barrows brothers (defeat all six), and the Frostenhorn from Ghorrock, "
    "north of Trollheim. Ghorrock's ice needs a very hot fire",
}
QUEST_HINTS["temple_senntisten"]["thawed"] = (
    "take the Barrows icon (defeat all six brothers) and the Frostenhorn (the ice "
    "demon at Ghorrock has it) to the temple below the Digsite, then 'ritual'"
)
QUEST_NEEDS["temple_senntisten"] = ["barrows icon", "frostenhorn", "yew logs"]
QUEST_GIVES["temple_senntisten"] = ["barrows icon", "frostenhorn"]
QUEST_SPAWNS.append(
    (
        "ghorrock",
        "ice demon",
        lambda p: quest_stage(p, "temple_senntisten") == "thawed" and not p.has("frostenhorn"),
    )
)

"""The rooms from the Underground Pass to Prifddinas, and the journal entry of Song of the Elves."""

from __future__ import annotations

from onlyrunes.core.tables import (
    ALL_QUESTS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    REGIONS,
    ROOMS,
    TRAVEL_HUBS,
)
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- the region --------------------------------------------------------------------
ROOMS.update(
    {
        "underground_pass": dict(
            name="The Underground Pass",
            desc="A tunnel of rope bridges and old traps under the mountains, "
            "lit by guttering torches. Something skitters in the dark. "
            "Daylight glimmers far to the west.",
            exits={"east": "ardougne", "west": "isafdar"},
            monsters=["skeleton", "giant spider", "dark wizard"],
            hostile=True,
            members=True,
        ),
        "isafdar": dict(
            name="Isafdar",
            desc="An ancient elven forest, deep-shadowed and trapped. Elf "
            "warriors watch from the leaves — and ELUNED, a priestess of "
            "Seren, beckons urgently ('talk'). Crystal spires glitter "
            "north at the city gates ('gates').",
            exits={"east": "underground_pass", "gates": "prifddinas_gates"},
            monsters=["elf warrior"],
            npc="song_of_the_elves",
            hostile=True,
            members=True,
        ),
        "prifddinas_gates": dict(
            name="The Gates of Prifddinas",
            desc="Towering crystal gates, sealed for an age. The city hums "
            "behind them like a struck chord.",
            exits={"south": "isafdar", "city": "prifddinas"},
            members=True,
        ),
        "prifddinas": dict(
            name="Prifddinas",
            desc="The crystal city, singing softly. Elves work looms and "
            "forges of light between towers grown from seed. A bank "
            "shines like cut glass; below, the GAUNTLET's maw glows "
            "('gauntlet'), and Zalcano rages in her mine ('mine').",
            exits={
                "gates": "prifddinas_gates",
                "gauntlet": "the_gauntlet",
                "mine": "zalcano_chamber",
            },
            bank=True,
            ge=True,
            prayer_altar=True,
            members=True,
            qlock=(
                "song_of_the_elves",
                ["complete"],
                "The crystal gates are sealed — the Fragment of Seren bars "
                "the way. (Quest: Song of the Elves — Eluned in Isafdar)",
            ),
        ),
        "the_gauntlet": dict(
            name="The Gauntlet",
            desc="A shifting maze of crystal where the city sends its "
            "champions. At its heart, the CRYSTALLINE HUNLLEF paces — "
            "its armoury is the finest crystal in the world.",
            exits={"out": "prifddinas"},
            monsters=["crystalline hunllef"],
            members=True,
        ),
        "zalcano_chamber": dict(
            name="Zalcano's Mine",
            desc="A gutted mine glowing furnace-red. ZALCANO, a demon bound "
            "into living stone, tears ore from the walls and hurls it "
            "molten. Steel means nothing here — bring a pickaxe.",
            exits={"out": "prifddinas"},
            monsters=["zalcano"],
            members=True,
        ),
    }
)
ROOMS["ardougne"]["exits"]["pass"] = "underground_pass"
ROOMS["ardougne"]["desc"] += (
    " West of the city, a dark tunnel mouth opens under the mountains ('pass')."
)
REGIONS.update(
    {
        "underground_pass": "Kandarin",
        "isafdar": "Tirannwn",
        "prifddinas_gates": "Tirannwn",
        "prifddinas": "Tirannwn",
        "the_gauntlet": "Tirannwn",
        "zalcano_chamber": "Tirannwn",
    }
)
TRAVEL_HUBS["prifddinas"] = "prifddinas"
TRAVEL_NAMES.append("Prifddinas")
# --- Song of the Elves (5 QP) ---------------------------------------------------
ALL_QUESTS["song_of_the_elves"] = "Song of the Elves"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["song_of_the_elves"] = 5
NPC_NAMES["song_of_the_elves"] = "Eluned"
QUEST_STARTS["song_of_the_elves"] = (
    "Eluned, Isafdar (through the Underground Pass west of Ardougne)"
)
QUEST_HINTS["song_of_the_elves"] = {
    "seren": "slay the FRAGMENT OF SEREN at the gates of Prifddinas ('gates' from Isafdar)"
}

"""The nature, law and death altars, the Wilderness agility course and Vannaka's first rewards."""

from __future__ import annotations

from onlyrunes.core.tables import REGIONS, ROOMS, RUNECRAFT, add_item

# --- High runecrafting altars -------------------------------------------------
RUNECRAFT.update(
    {"chaos rune": (35, 8.5), "nature rune": (44, 9), "law rune": (54, 9.5), "death rune": (65, 10)}
)
ROOMS["chaos_temple"]["altar"] = "chaos"  # the temple earns its name
ROOMS["chaos_temple"]["desc"] += (
    " The blood-stained altar also binds essence into chaos runes ('craftrune')."
)
ROOMS.update(
    {
        "nature_altar": dict(
            name="Nature Altar",
            desc="A living shrine deep in the Karamja jungle, vines coiling "
            "over ancient stone. ('craftrune' with rune essence)",
            exits={"out": "brimhaven"},
            altar="nature",
            members=True,
        ),
        "law_altar": dict(
            name="Law Altar",
            desc="A wind-swept holy islet off Catherby's shore, humming with "
            "order. ('craftrune' with rune essence)",
            exits={"boat": "catherby"},
            altar="law",
            members=True,
        ),
        "death_altar": dict(
            name="Death Altar",
            desc="A lightless crypt beneath Paterdomus where the air itself "
            "feels thin. ('craftrune' with rune essence)",
            exits={"up": "paterdomus"},
            altar="death",
            members=True,
            qlock=(
                "priest_in_peril",
                ("complete",),
                "Drezel bars the crypt stair. (Quest: Priest in Peril)",
            ),
        ),
    }
)
ROOMS["brimhaven"]["exits"]["altar"] = "nature_altar"
ROOMS["brimhaven"]["desc"] += " A vine-choked shrine glows in the jungle ('altar')."
ROOMS["catherby"]["exits"]["islet"] = "law_altar"
ROOMS["catherby"]["desc"] += " A ferryman poles out to a holy islet ('islet')."
ROOMS["paterdomus"]["exits"]["crypt"] = "death_altar"
REGIONS.update({"nature_altar": "Karamja", "law_altar": "Kandarin", "death_altar": "Morytania"})
# --- Wilderness agility course (level 52; great xp, real teeth) ---------------
ROOMS.update(
    {
        "wilderness_course": dict(
            name="Wilderness Agility Course",
            desc="A gauntlet of rope swings and log balances strung over a "
            "ravine in the wastes. Only the sure-footed survive. "
            "('agility' to run a lap)",
            exits={"south": "deep_wilderness"},
            agility_course=(52, 48, 9),
        )
    }
)
ROOMS["deep_wilderness"]["exits"]["course"] = "wilderness_course"
ROOMS["deep_wilderness"]["desc"] += (
    " Ropes and logs of an agility course sway over a ravine ('course')."
)
REGIONS["wilderness_course"] = "Wilderness"
# --- Slayer rewards (Vannaka trades slayer points) ------------------------------
add_item(
    "slayer helmet",
    50000,
    members=True,
    equip={
        "dstab": 30,
        "dslash": 32,
        "dcrush": 27,
        "dmagic": -1,
        "drange": 30,
        "slot": "head",
        "req": {"defence": 10},
    },
)

"""Rings and amulets, the elemental altars, and yew and magic trees."""

from __future__ import annotations

from onlyrunes.core.tables import REGIONS, ROOMS, TREES, add_item
from onlyrunes.systems.skills.fletching import FLETCH_CUT, FLETCH_STRING

add_item("gold ring", 315, equip={"slot": "ring"})
add_item("sapphire ring", 900, equip={"slot": "ring"})
add_item("emerald ring", 1275, equip={"slot": "ring"})
add_item("ruby ring", 2025, equip={"slot": "ring"})
add_item("diamond ring", 3525, equip={"slot": "ring"})
add_item("gold amulet", 350, equip={"slot": "amulet"})
add_item("sapphire amulet", 900, equip={"amagic": 2, "dmagic": 2, "slot": "amulet"})
add_item("emerald amulet", 1250, equip={"arange": 3, "drange": 2, "slot": "amulet"})
add_item(
    "ruby amulet", 2000, equip={"astab": 4, "aslash": 4, "acrush": 4, "str": 2, "slot": "amulet"}
)
add_item(
    "diamond amulet",
    3500,
    equip={
        "astab": 6,
        "aslash": 6,
        "acrush": 6,
        "amagic": 3,
        "arange": 3,
        "str": 3,
        "slot": "amulet",
    },
)
# --- Runecrafting altars across the realm -----------------------------------
# (the air altar has stood alone long enough; craftrune works at each)
ROOMS.update(
    {
        "mind_altar": dict(
            name="Mind Altar",
            desc="A wind-scoured shrine on Ice Mountain's shoulder. Thoughts "
            "hum in the stones. ('craftrune' with rune essence)",
            exits={"out": "monastery"},
            altar="mind",
        ),
        "water_altar": dict(
            name="Water Altar",
            desc="A glassy pool deep in the swamp mist. The air tastes of rain. "
            "('craftrune' with rune essence)",
            exits={"out": "swamp"},
            altar="water",
        ),
        "earth_altar": dict(
            name="Earth Altar",
            desc="A ring of standing stones north-east of Varrock, thick with "
            "the smell of loam. ('craftrune' with rune essence)",
            exits={"out": "varrock_east_bank"},
            altar="earth",
        ),
        "fire_altar": dict(
            name="Fire Altar",
            desc="A scorched ruin in the dunes where the sand has turned to "
            "glass. ('craftrune' with rune essence)",
            exits={"out": "al_kharid_square"},
            altar="fire",
        ),
        "body_altar": dict(
            name="Body Altar",
            desc="A squat stone shrine below Ice Mountain, humming with a slow "
            "heartbeat. ('craftrune' with rune essence)",
            exits={"out": "barbarian_village"},
            altar="body",
        ),
    }
)
ROOMS["monastery"]["exits"]["altar"] = "mind_altar"
ROOMS["swamp"]["exits"]["altar"] = "water_altar"
ROOMS["varrock_east_bank"]["exits"]["altar"] = "earth_altar"
ROOMS["al_kharid_square"]["exits"]["altar"] = "fire_altar"
ROOMS["barbarian_village"]["exits"]["altar"] = "body_altar"
ROOMS["swamp"]["desc"] += " A still pool glimmers oddly ('altar')."
ROOMS["monastery"]["desc"] += " A path climbs toward the Mind Altar ('altar')."
ROOMS["varrock_east_bank"]["desc"] += " Standing stones rise to the north-east ('altar')."
ROOMS["al_kharid_square"]["desc"] += " Scorched ruins shimmer in the dunes ('altar')."
ROOMS["barbarian_village"]["desc"] += " A humming shrine squats by the rocks ('altar')."
REGIONS.update(
    {
        "mind_altar": "Edgeville",
        "water_altar": "Lumbridge",
        "earth_altar": "Varrock",
        "fire_altar": "AlKharid",
        "body_altar": "Barbarian",
    }
)
# --- Yew & magic trees + high-tier fletching ---------------------------------
add_item("yew logs", 160, log_fm_xp=202)
add_item("magic logs", 640, log_fm_xp=303)
TREES["yew"] = ("yew logs", 60, 175)
TREES["magic"] = ("magic logs", 75, 250)
ROOMS["lumbridge_church"]["trees"] = ["yew"]
ROOMS["lumbridge_church"]["desc"] += " Ancient yews shade the graveyard."
ROOMS["seers_village"]["trees"].append("yew")
ROOMS["catherby"]["trees"].append("magic")
ROOMS["catherby"]["desc"] += " A lone magic tree sparkles north of the bank."
for _u, _v in [
    ("yew shortbow (u)", 400),
    ("yew longbow (u)", 480),
    ("magic shortbow (u)", 800),
    ("magic longbow (u)", 1050),
]:
    add_item(_u, _v)
add_item(
    "yew shortbow", 800, members=True, equip={"arange": 47, "slot": "weapon", "req": {"ranged": 40}}
)
add_item(
    "yew longbow", 960, members=True, equip={"arange": 55, "slot": "weapon", "req": {"ranged": 40}}
)
add_item(
    "magic longbow",
    2100,
    members=True,
    equip={"arange": 71, "slot": "weapon", "req": {"ranged": 50}},
)
FLETCH_CUT["yew logs"] = [("yew shortbow (u)", 65, 67), ("yew longbow (u)", 70, 75)]
FLETCH_CUT["magic logs"] = [("magic shortbow (u)", 80, 83), ("magic longbow (u)", 85, 91)]
FLETCH_STRING.update(
    {
        "yew shortbow (u)": ("yew shortbow", 65, 67),
        "yew longbow (u)": ("yew longbow", 70, 75),
        "magic shortbow (u)": ("magic shortbow", 80, 83),
        "magic longbow (u)": ("magic longbow", 85, 91),
    }
)
add_item("ring of recoil", 900, equip={"slot": "ring"})
add_item("ring of life", 1200, equip={"slot": "ring"})
add_item("ring of forging", 2100, equip={"slot": "ring"})
add_item("ring of wealth", 3600, equip={"slot": "ring"})

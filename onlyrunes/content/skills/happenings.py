"""Bird's nests, places where monsters attack first, and regions of the outlying rooms."""

from __future__ import annotations

from onlyrunes.core.tables import REGIONS, ROOMS, add_item

# Every nest leaves its empty nest behind, whoever it came from.
add_item("bird's nest", 450, members=True, no_ge=True)
# --- hostile territory: some places attack YOU ----------------------------------
for _rm in (
    "wilderness_edge",
    "deep_wilderness",
    "chaos_temple",
    "wilderness_course",
    "varrock_sewers",
    "edgeville_dungeon",
    "stronghold_security",
    "members_dungeon",
    "taverley_dungeon",
    "melzars_maze",
    "icy_cavern",
    "draynor_manor",
    "black_knights_fortress",
    "mort_myre",
    "crandor",
    "karamja_volcano",
    "gwd_entrance",
    "bandos_stronghold",
    "armadyl_eyrie",
    "zamorak_fortress",
    "saradomin_encampment",
):
    if _rm in ROOMS:
        ROOMS[_rm]["hostile"] = True
REGIONS.update(
    {
        "giant_lair": "Edgeville",
        "mining_guild": "Falador",
        "crafting_guild": "Falador",
        "monastery": "Edgeville",
        "deep_wilderness": "Wilderness",
        "taverley": "Kandarin",
        "taverley_dungeon": "Kandarin",
        "white_wolf_mountain": "Kandarin",
        "catherby": "Kandarin",
        "seers_village": "Kandarin",
        "ardougne": "Kandarin",
        "brimhaven": "Karamja",
        "karamja_volcano": "Karamja",
        "crandor": "Crandor",
        "elvarg_lair": "Crandor",
    }
)

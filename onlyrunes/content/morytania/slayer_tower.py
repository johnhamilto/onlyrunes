"""The Slayer Tower, and residents that need earmuffs, a mirror shield or a slayer helmet."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTER_EFFECTS, MONSTERS, REGIONS, ROOMS, Monster, add_mob
from onlyrunes.core.term import paint


def _has_slayer_helm(p: Player) -> bool:
    return p.equipment.get("head") == "slayer helmet"


def _banshee_scream(p: Player, m: Monster, dmg: int) -> None:
    if _has_slayer_helm(p) or p.equipment.get("head") == "earmuffs":
        return
    for s in ("attack", "strength"):
        p.stat_drain[s] = p.stat_drain.get(s, 0) + 2
    print(
        "  "
        + paint(
            "The banshee's SCREAM splits your mind! (-2 attack & "
            "strength \u2014 earmuffs would block it)",
            "bblue",
        )
    )


def _basilisk_gaze(p: Player, m: Monster, dmg: int) -> None:
    if p.equipment.get("shield") == "mirror shield":
        return
    for s in ("attack", "defence"):
        p.stat_drain[s] = p.stat_drain.get(s, 0) + 3
    print(
        "  "
        + paint(
            "You meet the basilisk's gaze! (-3 attack & defence "
            "\u2014 a mirror shield would protect you)",
            "bblue",
        )
    )


def _spectre_stench(p: Player, m: Monster, dmg: int) -> None:
    if _has_slayer_helm(p):
        return
    for s in ("attack", "strength", "defence"):
        p.stat_drain[s] = p.stat_drain.get(s, 0) + 3
    print(
        "  "
        + paint(
            "The spectre's stench sears your lungs! (-3 combat "
            "stats \u2014 a slayer helmet would seal it out)",
            "bblue",
        )
    )


MONSTER_EFFECTS["banshee"] = _banshee_scream
MONSTER_EFFECTS["basilisk"] = _basilisk_gaze
MONSTER_EFFECTS["aberrant spectre"] = _spectre_stench
# --- the tower's residents -----------------------------------------------------
add_mob(
    "crawling hand",
    {
        "abonus": 0,
        "atktype": ["crush"],
        "att": 8,
        "cb": 8,
        "dstab": 0,
        "dslash": 0,
        "dcrush": 0,
        "dmagic": 0,
        "drange": 0,
        "def": 6,
        "hp": 16,
        "maxhit": 2,
        "str": 8,
        "weak": "crush",
    },
    [("coins", 2, 30, 0.7), ("leather gloves", 1, 1, 0.15)],
    members=True,
    rank="easy",
)
MONSTERS["crawling hand"]["slayer_req"] = 5
add_mob(
    "banshee",
    {
        "abonus": 10,
        "atktype": ["magic"],
        "att": 20,
        "cb": 23,
        "dstab": 5,
        "dslash": 5,
        "dcrush": 5,
        "dmagic": 10,
        "drange": 5,
        "def": 15,
        "hp": 22,
        "maxhit": 3,
        "str": 15,
        "weak": "crush",
    },
    [("coins", 10, 60, 0.7), ("grimy guam", 1, 2, 0.2), ("grimy marrentill", 1, 1, 0.12)],
    members=True,
    rank="medium",
)
MONSTERS["banshee"]["slayer_req"] = 15
add_mob(
    "basilisk",
    {
        "abonus": 15,
        "atktype": ["slash"],
        "att": 55,
        "cb": 61,
        "dstab": 25,
        "dslash": 25,
        "dcrush": 25,
        "dmagic": 15,
        "drange": 25,
        "def": 45,
        "hp": 75,
        "maxhit": 9,
        "str": 55,
        "weak": "crush",
    },
    [
        ("coins", 40, 200, 0.8),
        ("grimy ranarr", 1, 1, 0.05),
        ("uncut sapphire", 1, 1, 0.06),
        ("mithril bar", 1, 1, 0.1),
    ],
    members=True,
    rank="hard",
)
MONSTERS["basilisk"]["slayer_req"] = 40
add_mob(
    "aberrant spectre",
    {
        "abonus": 25,
        "atktype": ["magic"],
        "att": 70,
        "cb": 96,
        "dstab": 30,
        "dslash": 30,
        "dcrush": 30,
        "dmagic": 35,
        "drange": 30,
        "def": 55,
        "hp": 90,
        "maxhit": 11,
        "str": 70,
        "weak": "ranged",
    },
    [
        ("coins", 50, 250, 0.7),
        ("grimy ranarr", 1, 2, 0.18),
        ("grimy tarromin", 1, 2, 0.15),
        ("grimy guam", 1, 3, 0.2),
        ("ranarr seed", 1, 1, 0.04),
    ],
    members=True,
    rank="elite",
)
MONSTERS["aberrant spectre"]["slayer_req"] = 60
add_mob(
    "gargoyle",
    {
        "abonus": 20,
        "atktype": ["crush"],
        "att": 90,
        "cb": 111,
        "dstab": 55,
        "dslash": 55,
        "dcrush": 40,
        "dmagic": 40,
        "drange": 55,
        "def": 70,
        "hp": 105,
        "maxhit": 11,
        "str": 90,
        "weak": "crush",
    },
    [
        ("coins", 400, 1500, 0.9),
        ("adamant bar", 1, 2, 0.2),
        ("gold ore", 2, 5, 0.2),
        ("rune full helm", 1, 1, 0.03),
        ("granite maul", 1, 1, 0.01),
    ],
    members=True,
    rank="elite",
)
MONSTERS["gargoyle"]["slayer_req"] = 75
MONSTERS["gargoyle"]["finisher"] = "rock hammer"
add_mob(
    "abyssal demon",
    {
        "abonus": 45,
        "atktype": ["slash"],
        "att": 95,
        "cb": 124,
        "dstab": 45,
        "dslash": 45,
        "dcrush": 45,
        "dmagic": 45,
        "drange": 45,
        "def": 75,
        "hp": 150,
        "maxhit": 8,
        "str": 85,
        "weak": "slash",
    },
    [
        ("coins", 200, 1200, 0.9),
        ("abyssal whip", 1, 1, 0.02),
        ("grimy ranarr", 1, 1, 0.08),
        ("chaos rune", 5, 20, 0.3),
    ],
    members=True,
    rank="elite",
)
MONSTERS["abyssal demon"]["slayer_req"] = 85
# --- the tower ------------------------------------------------------------------
ROOMS.update(
    {
        "slayer_tower_1": dict(
            name="Slayer Tower \u2014 Ground Floor",
            desc="A crumbling gothic tower over Canifis. Severed hands drag "
            "themselves across the flagstones, and something upstairs is "
            "screaming.",
            exits={"out": "canifis", "up": "slayer_tower_2"},
            monsters=["crawling hand", "banshee"],
            hostile=True,
            members=True,
        ),
        "slayer_tower_2": dict(
            name="Slayer Tower \u2014 First Floor",
            desc="Scaled things slither between the pillars, and the fleshy "
            "walls pulse. Don't meet anything's eye.",
            exits={"down": "slayer_tower_1", "up": "slayer_tower_3"},
            monsters=["basilisk", "bloodveld"],
            hostile=True,
            members=True,
        ),
        "slayer_tower_3": dict(
            name="Slayer Tower \u2014 Top Floor",
            desc="Stone sentinels perch in the rafters over a floor scarred "
            "with teleport burns. The air smells of sulphur and rot.",
            exits={"down": "slayer_tower_2"},
            monsters=["aberrant spectre", "gargoyle", "abyssal demon"],
            hostile=True,
            members=True,
        ),
    }
)
ROOMS["canifis"]["exits"]["tower"] = "slayer_tower_1"
ROOMS["canifis"]["desc"] += " The Slayer Tower looms over the town ('tower')."
REGIONS.update(
    {"slayer_tower_1": "Morytania", "slayer_tower_2": "Morytania", "slayer_tower_3": "Morytania"}
)

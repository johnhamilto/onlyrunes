"""The kharidian desert  (heat, thieves, the duel arena, and the queen)."""

from __future__ import annotations

from onlyrunes.core.animation import tint
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    MONSTER_ART,
    MONSTERS,
    PICKPOCKET,
    REGIONS,
    ROOMS,
    SHOPS,
    TRAVEL_HUBS,
    add_item,
    add_mob,
)
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# South through the Shantay Pass the sun becomes a monster: carry waterskins
# or burn. Pollnivneach fences stolen goods, Nardah's fountain restores the
# faithful, gamblers stake coins at the Duel Arena — and beneath the sands,
# the Kalphite Queen waits in two bodies.
add_item("waterskin", 10)
add_item("kebab", 12, heal=6)
SHOPS["shantay"] = {"waterskin": 10, "knife": 6, "bread": 12}
SHOPS["kebab"] = {"kebab": 12, "waterskin": 12}
PICKPOCKET["menaphite thug"] = (65, 137, 140, 5)
add_mob(
    "desert bandit",
    {
        "abonus": 10,
        "atktype": ["slash"],
        "att": 40,
        "cb": 41,
        "dstab": 15,
        "dslash": 15,
        "dcrush": 15,
        "dmagic": 10,
        "drange": 15,
        "def": 30,
        "hp": 40,
        "maxhit": 6,
        "str": 40,
        "weak": "crush",
    },
    [("coins", 20, 180, 0.9), ("waterskin", 1, 2, 0.3)],
    members=True,
    rank="medium",
)
add_mob(
    "kalphite worker",
    {
        "abonus": 5,
        "atktype": ["crush"],
        "att": 25,
        "cb": 28,
        "dstab": 20,
        "dslash": 20,
        "dcrush": 10,
        "dmagic": 15,
        "drange": 20,
        "def": 22,
        "hp": 32,
        "maxhit": 4,
        "str": 25,
        "weak": "crush",
    },
    [("coins", 10, 80, 0.7), ("waterskin", 1, 1, 0.1)],
    members=True,
    rank="medium",
)
add_mob(
    "kalphite soldier",
    {
        "abonus": 20,
        "atktype": ["crush"],
        "att": 75,
        "cb": 85,
        "dstab": 45,
        "dslash": 45,
        "dcrush": 25,
        "dmagic": 35,
        "drange": 45,
        "def": 60,
        "hp": 90,
        "maxhit": 12,
        "str": 80,
        "weak": "crush",
    },
    [("coins", 80, 400, 0.9), ("mithril bar", 1, 1, 0.1)],
    members=True,
    rank="elite",
)
# --- the Queen: two bodies, one grudge ------------------------------------------
KQ_ART = r"""
       \_          _/
        \ \__    __/ /
     ____\/##\==/##\/____
    <=((  \(@)==(@)/  ))=>
        \_/|/    \|\_/
      _/  /|      |\  \_
     <__ / |______| \ __>
"""


def _kq_intro(name: str) -> list[str]:
    return [tint(KQ_ART, "brown"), tint(KQ_ART, "byellow", "bold"), tint(KQ_ART, "orange", "bold")]


def _kq_death(name: str) -> list[str]:
    return [tint(KQ_ART, "orange"), tint(KQ_ART, "grey", "dim")]


KQ_ATTACKS = [
    {
        "label": "her scything mandibles",
        "verb": "snaps with",
        "color": ("byellow", "bold"),
        "builder": lambda: [tint(KQ_ART, "byellow", "bold")],
        "mult": 1.2,
        "w": 3,
        "atype": "crush",
    },
    {
        "label": "a hail of hardened chitin",
        "verb": "flings",
        "color": ("brown",),
        "builder": lambda: [tint(KQ_ART, "brown")],
        "mult": 1.0,
        "w": 2,
        "atype": "ranged",
    },
    {
        "label": "a crackling bolt of hive-magic",
        "verb": "spits",
        "color": ("bmagenta", "bold"),
        "builder": lambda: [tint(KQ_ART, "bmagenta", "bold")],
        "mult": 1.1,
        "w": 2,
        "atype": "magic",
    },
]
add_mob(
    "kalphite queen",
    {
        "abonus": 35,
        "atktype": ["crush", "ranged", "magic"],
        "att": 150,
        "cb": 333,
        "dstab": 70,
        "dslash": 70,
        "dcrush": 50,
        "dmagic": 60,
        "drange": 70,
        "def": 85,
        "hp": 255,
        "maxhit": 22,
        "str": 150,
        "weak": "crush",
    },
    [
        ("big bones", 1, 1, 1.0),
        ("coins", 3000, 12000, 1.0),
        ("dragon chainbody", 1, 1, 0.04),
        ("uncut diamond", 1, 2, 0.15),
        ("grimy ranarr", 1, 3, 0.3),
        ("waterskin", 2, 4, 0.5),
    ],
    members=True,
)
MONSTERS["kalphite queen"]["boss"] = True
MONSTERS["kalphite queen"]["rank"] = "boss"
MONSTERS["kalphite queen"]["carapace"] = True
MONSTERS["kalphite queen"]["transform"] = True
MONSTERS["kalphite queen"]["transform_flies"] = True
BOSSES.add("kalphite queen")
BOSS_INTRO["kalphite queen"] = _kq_intro
BOSS_DEATH["kalphite queen"] = _kq_death
BOSS_TURN["kalphite queen"] = lambda p, m: boss_take_turn(p, m, KQ_ATTACKS)
MONSTER_ART["kalphite queen"] = KQ_ART
# --- the region -------------------------------------------------------------------
ROOMS.update(
    {
        "shantay_pass": dict(
            name="Shantay Pass",
            desc="The gate to the Kharidian Desert. Shantay eyes your pack: "
            "'Waterskins, friend. The sun out there is a murderer.'",
            exits={"north": "al_kharid_square", "south": "desert_road"},
            shop="shantay",
            desert=True,
            members=True,
        ),
        "desert_road": dict(
            name="Kharidian Dunes",
            desc="An ocean of sand rolling south. Bandits shadow the caravan "
            "routes, and something vast has tunnelled under the western "
            "dunes ('hive').",
            exits={"north": "shantay_pass", "south": "pollnivneach", "hive": "kalphite_hive"},
            monsters=["desert bandit", "scorpion"],
            hostile=True,
            desert=True,
            members=True,
        ),
        "pollnivneach": dict(
            name="Pollnivneach",
            desc="A lawless town of thieves and kebab smoke, halfway to "
            "nowhere. Menaphite thugs swagger between the tents — light "
            "fingers could live well here.",
            exits={"north": "desert_road", "south": "nardah"},
            pickpocket=["menaphite thug", "man"],
            shop="kebab",
            desert=True,
            members=True,
        ),
        "nardah": dict(
            name="Nardah",
            desc="A shrine town at the desert's edge, built around a holy "
            "fountain said to wash away any weariness ('pray altar').",
            exits={"north": "pollnivneach"},
            bank=True,
            prayer_altar=True,
            desert=True,
            members=True,
        ),
        "kalphite_hive": dict(
            name="Kalphite Hive",
            desc="A honeycomb of waxy tunnels breathing hot, sweet air. "
            "Workers boil out of the dark, and a deeper shaft descends "
            "('down').",
            exits={"out": "desert_road", "down": "kq_lair"},
            monsters=["kalphite worker", "kalphite soldier"],
            hostile=True,
            desert=True,
            members=True,
        ),
        "kq_lair": dict(
            name="The Queen's Chamber",
            desc="The heart of the hive. THE KALPHITE QUEEN towers over her "
            "eggs, carapace glinting like wet amber.",
            exits={"up": "kalphite_hive"},
            monsters=["kalphite queen"],
            desert=True,
            members=True,
        ),
        "duel_arena": dict(
            name="Duel Arena",
            desc="A colosseum of hot sandstone east of Al Kharid. The "
            "Duelmaster takes stakes and the crowd takes sides. "
            "('duel <coins>' to fight under the rules of the house)",
            exits={"west": "al_kharid_square"},
            npc="duelmaster",
            desert=True,
            members=True,
        ),
    }
)
ROOMS["al_kharid_square"]["exits"]["south"] = "shantay_pass"
ROOMS["al_kharid_square"]["exits"]["arena"] = "duel_arena"
ROOMS["al_kharid_square"]["desc"] += (
    " The Shantay Pass opens south, and the Duel Arena roars east ('arena')."
)
for _rm in (
    "shantay_pass",
    "desert_road",
    "pollnivneach",
    "nardah",
    "kalphite_hive",
    "kq_lair",
    "duel_arena",
):
    REGIONS[_rm] = "AlKharid"
TRAVEL_HUBS["pollnivneach"] = "pollnivneach"
TRAVEL_NAMES.append("Pollnivneach")

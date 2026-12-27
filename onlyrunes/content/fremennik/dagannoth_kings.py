"""The fremennik province  (the trials, rock crabs, and the three kings)."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.core.animation import tint
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    EFFECT_NOTES,
    MONSTER_ART,
    MONSTERS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    REGIONS,
    ROOMS,
    SHOPS,
    SPELLS,
    TRAVEL_HUBS,
    Monster,
    add_item,
    add_mob,
)
from onlyrunes.core.term import paint
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS
from onlyrunes.systems.world.happenings import REGION_AMBIENT
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# Rellekka lies north of Seers' Village. The Fremennik Trials earn you a
# Fremennik name and the sail to Waterbirth Island, where the Dagannoth
# Kings circle beneath the rock — a tribrid trio: magic fells Rex, arrows
# fell Prime, steel fells Supreme. Their rings have no equal.

# --- items -----------------------------------------------------------------
add_item("lyre", 40, members=True)
add_item("yak-hide", 60, members=True)
add_item("dagannoth bones", 110, bury=("prayer", 62), members=True)
add_item(
    "helm of neitiznot",
    55000,
    members=True,
    equip={
        "slot": "head",
        "dstab": 31,
        "dslash": 29,
        "dcrush": 34,
        "dmagic": 3,
        "drange": 30,
        "str": 3,
        "prayer": 3,
        "quest": "fremennik_trials",
    },
)
add_item(
    "berserker ring",
    45000,
    members=True,
    equip={"slot": "ring", "str": 4, "dstab": 4, "dslash": 4, "dcrush": 4},
)
add_item("warrior ring", 30000, members=True, equip={"slot": "ring", "aslash": 4, "dslash": 4})
add_item("archers ring", 42000, members=True, equip={"slot": "ring", "arange": 4, "drange": 4})
add_item("seers ring", 38000, members=True, equip={"slot": "ring", "amagic": 6, "dmagic": 6})
add_item(
    "dragon axe",
    61000,
    members=True,
    tool="axe",
    tier=7,
    equip={"slot": "weapon", "aslash": 38, "acrush": 32, "str": 42, "req": {"woodcutting": 61}},
)
EFFECT_NOTES["dragon axe"] = (
    "the finest axe in Gielinor — its edge counts as +3 woodcutting levels while you chop"
)
EFFECT_NOTES["helm of neitiznot"] = (
    "the Jarl's gift: a berserker helm without the drawbacks, blessed for prayer"
)
SHOPS["neitiznot"] = {"helm of neitiznot": 55000, "harpoon": 5, "lobster pot": 20}
# --- creatures ---------------------------------------------------------------
add_mob(
    "rock crab",
    {
        "abonus": 0,
        "atktype": ["crush"],
        "att": 5,
        "cb": 13,
        "dstab": 8,
        "dslash": 8,
        "dcrush": 8,
        "dmagic": 0,
        "drange": 8,
        "def": 5,
        "hp": 50,
        "maxhit": 1,
        "str": 10,
        "weak": "crush",
    },
    [("coins", 1, 12, 0.3), ("raw tuna", 1, 1, 0.1)],
    members=True,
    rank="easy",
)
add_mob(
    "yak",
    {
        "abonus": 0,
        "atktype": ["crush"],
        "att": 10,
        "cb": 22,
        "dstab": 5,
        "dslash": 5,
        "dcrush": 5,
        "dmagic": 0,
        "drange": 5,
        "def": 10,
        "hp": 50,
        "maxhit": 2,
        "str": 15,
        "weak": "stab",
    },
    [("yak-hide", 1, 1, 1.0), ("bones", 1, 1, 1.0)],
    members=True,
    rank="easy",
)
add_mob(
    "dagannoth",
    {
        "abonus": 30,
        "atktype": ["ranged"],
        "att": 80,
        "cb": 90,
        "dstab": 60,
        "dslash": 60,
        "dcrush": 60,
        "dmagic": 30,
        "drange": 60,
        "def": 70,
        "hp": 70,
        "maxhit": 9,
        "str": 80,
        "weak": "magic",
    },
    [
        ("bones", 1, 1, 1.0),
        ("coins", 40, 220, 0.8),
        ("blood rune", 2, 6, 0.15),
        ("grimy ranarr", 1, 1, 0.05),
        ("steel arrow", 5, 20, 0.3),
    ],
    members=True,
    rank="elite",
)
add_mob(
    "the draugen",
    {
        "abonus": 20,
        "atktype": ["magic"],
        "att": 60,
        "cb": 69,
        "dstab": 30,
        "dslash": 30,
        "dcrush": 20,
        "dmagic": 40,
        "drange": 30,
        "def": 50,
        "hp": 60,
        "maxhit": 7,
        "str": 60,
        "weak": "crush",
    },
    [("coins", 200, 500, 1.0)],
    members=True,
    rank="hard",
)
DURADEL_TARGETS.append("dagannoth")
# --- wave spells (magic's missing top end — Rex demands a real spellbook) ----
add_item("blood rune", 400, members=True)
SHOPS["rune"]["blood rune"] = 450
SPELLS.update(
    {
        "wind wave": {
            "type": "combat",
            "max": 17,
            "lvl": 62,
            "xp": 36,
            "runes": {"air rune": 5, "blood rune": 1},
        },
        "water wave": {
            "type": "combat",
            "max": 18,
            "lvl": 65,
            "xp": 37.5,
            "runes": {"water rune": 7, "air rune": 5, "blood rune": 1},
        },
        "earth wave": {
            "type": "combat",
            "max": 19,
            "lvl": 70,
            "xp": 40,
            "runes": {"earth rune": 7, "air rune": 5, "blood rune": 1},
        },
        "fire wave": {
            "type": "combat",
            "max": 20,
            "lvl": 75,
            "xp": 42.5,
            "runes": {"fire rune": 7, "air rune": 5, "blood rune": 1},
        },
    }
)
# --- the three Kings ----------------------------------------------------------
DK_ART = r"""
              ,--.___
         __.-'   \o  `\__
     _.-'    /\   \      `--.
   ,'   /\  /  \   \  /\     `.
  /    /  \/    \   \/  \      \
  ~^~^~/    ~^~^~\   ~^~^\~^~^~^~
"""
_DK_TINT = {"dagannoth rex": "bred", "dagannoth prime": "bcyan", "dagannoth supreme": "bgreen"}


def _dk_intro(name: str) -> list[str]:
    c = _DK_TINT.get(name, "bcyan")
    return [tint(DK_ART, "grey"), tint(DK_ART, c, "bold")]


def _dk_death(name: str) -> Any:
    c = _DK_TINT.get(name, "bcyan")
    return [tint(DK_ART, c), tint(DK_ART, "grey", "dim")]


# while you fight one King, the other two circle the lair
_DK_SNIPE = {
    "dagannoth rex": (
        "melee",
        "REX barrels through the shallows, jaws snapping at your blind side",
    ),
    "dagannoth prime": (
        "magic",
        "PRIME rears from the water and spits a crackling bolt at your back",
    ),
    "dagannoth supreme": ("ranged", "SUPREME wheels past and rakes you with a volley of spikes"),
}


def _dk_take_turn(p: Player, m: Monster, attacks: list[dict[str, Any]]) -> str | None:
    if random.random() < 0.22:
        name = random.choice([k for k in _DK_SNIPE if k != m["name"]])
        style, flavor = _DK_SNIPE[name]
        print("  " + paint(flavor + "!", "bcyan"))
        if p.prayer_protects(style):
            print("  " + paint("Your prayer turns the ambush aside.", "teal"))
        else:
            dmg = random.randint(2, 13)
            p.hp -= dmg
            print(
                "  " + paint(f"It strikes from nowhere for {dmg}. (protect from {style}!)", "bred")
            )
            if p.hp <= 0:
                return "died"
    return boss_take_turn(p, m, attacks)


REX_ATTACKS = [
    {
        "label": "jaws like a ship's ram",
        "verb": "lunges with",
        "color": ("bred", "bold"),
        "builder": lambda: [tint(DK_ART, "bred", "bold")],
        "mult": 1.2,
        "w": 3,
        "atype": "stab",
    },
    {
        "label": "a tail-sweep that shakes the cavern",
        "verb": "spins into",
        "color": ("orange",),
        "builder": lambda: [tint(DK_ART, "orange")],
        "mult": 1.0,
        "w": 2,
        "atype": "crush",
    },
]
PRIME_ATTACKS = [
    {
        "label": "a bolt of deep-water lightning",
        "verb": "spits",
        "color": ("bcyan", "bold"),
        "builder": lambda: [tint(DK_ART, "bcyan", "bold")],
        "mult": 1.2,
        "w": 3,
        "atype": "magic",
    },
    {
        "label": "a scalding geyser",
        "verb": "summons",
        "color": ("bblue",),
        "builder": lambda: [tint(DK_ART, "bblue")],
        "mult": 1.0,
        "w": 2,
        "atype": "magic",
    },
]
SUPREME_ATTACKS = [
    {
        "label": "a storm of barbed spikes",
        "verb": "launches",
        "color": ("bgreen", "bold"),
        "builder": lambda: [tint(DK_ART, "bgreen", "bold")],
        "mult": 1.2,
        "w": 3,
        "atype": "ranged",
    },
    {
        "label": "a darting peck",
        "verb": "snaps out",
        "color": ("green",),
        "builder": lambda: [tint(DK_ART, "green")],
        "mult": 0.8,
        "w": 1,
        "atype": "stab",
    },
]
_DK_KINGS = {
    "dagannoth rex": (
        {
            "abonus": 45,
            "atktype": ["stab"],
            "att": 180,
            "cb": 303,
            "dstab": 220,
            "dslash": 220,
            "dcrush": 220,
            "dmagic": 0,
            "drange": 220,
            "def": 90,
            "hp": 255,
            "maxhit": 26,
            "str": 180,
            "weak": "magic",
        },
        [
            ("dagannoth bones", 1, 1, 1.0),
            ("coins", 1500, 8000, 1.0),
            ("berserker ring", 1, 1, 0.05),
            ("warrior ring", 1, 1, 0.05),
            ("dragon axe", 1, 1, 0.03),
            ("grimy ranarr", 1, 3, 0.25),
        ],
        REX_ATTACKS,
    ),
    "dagannoth prime": (
        {
            "abonus": 45,
            "atktype": ["magic"],
            "att": 180,
            "cb": 303,
            "dstab": 220,
            "dslash": 220,
            "dcrush": 220,
            "dmagic": 220,
            "drange": 0,
            "def": 90,
            "hp": 255,
            "maxhit": 25,
            "str": 180,
            "weak": "ranged",
        },
        [
            ("dagannoth bones", 1, 1, 1.0),
            ("coins", 1500, 8000, 1.0),
            ("seers ring", 1, 1, 0.05),
            ("dragon axe", 1, 1, 0.03),
            ("blood rune", 5, 20, 0.5),
            ("nature rune", 10, 40, 0.4),
        ],
        PRIME_ATTACKS,
    ),
    "dagannoth supreme": (
        {
            "abonus": 45,
            "atktype": ["ranged"],
            "att": 180,
            "cb": 303,
            "dstab": 10,
            "dslash": 10,
            "dcrush": 10,
            "dmagic": 220,
            "drange": 220,
            "def": 90,
            "hp": 255,
            "maxhit": 24,
            "str": 180,
            "weak": "slash",
        },
        [
            ("dagannoth bones", 1, 1, 1.0),
            ("coins", 1500, 8000, 1.0),
            ("archers ring", 1, 1, 0.05),
            ("dragon axe", 1, 1, 0.03),
            ("raw swordfish", 2, 5, 0.5),
        ],
        SUPREME_ATTACKS,
    ),
}
for _k, (_st, _drops, _atk) in _DK_KINGS.items():
    add_mob(_k, _st, _drops, members=True)
    MONSTERS[_k]["boss"] = True
    MONSTERS[_k]["rank"] = "boss"
    BOSSES.add(_k)
    BOSS_TURN[_k] = (lambda atk: lambda p, m: _dk_take_turn(p, m, atk))(_atk)
    BOSS_INTRO[_k] = _dk_intro
    BOSS_DEATH[_k] = _dk_death
    MONSTER_ART[_k] = DK_ART
# --- the province --------------------------------------------------------------
ROOMS.update(
    {
        "rellekka": dict(
            name="Rellekka",
            desc="A palisaded seafarers' town of longhalls, woodsmoke and "
            "gull-cry. Brundt the Chieftain holds court, Olaf the Bard "
            "hums over his strings, and longships rock at the dock "
            "('sail'). Rock crabs bask along the coast ('coast'), and the "
            "Jarl's isle of Neitiznot lies over the water ('isles').",
            exits={
                "south": "seers_village",
                "coast": "rock_crab_coast",
                "sail": "waterbirth_island",
                "isles": "neitiznot",
            },
            bank=True,
            npc=["fremennik_trials", "olaf"],
            members=True,
        ),
        "rock_crab_coast": dict(
            name="Rock Crab Coast",
            desc="A cold grey shore where boulders sprout legs if you step too "
            "close. Warriors come from across Gielinor to batter the "
            "crabs' shells — they hit like pebbles and last like rocks.",
            exits={"west": "rellekka"},
            monsters=["rock crab"],
            fish_tools=["cage", "harpoon"],
            members=True,
        ),
        "neitiznot": dict(
            name="Neitiznot",
            desc="A tidy isle of yak-paddocks and fresh-cut timber. The Jarl's "
            "armoury sells his famous helm — to those the Fremennik call "
            "kin.",
            exits={"sail": "rellekka"},
            monsters=["yak"],
            shop="neitiznot",
            members=True,
        ),
        "waterbirth_island": dict(
            name="Waterbirth Island",
            desc="A storm-lashed rock where dagannoths boil out of blowholes. "
            "A sea-cave mouth yawns at the waterline ('cave').",
            exits={"sail": "rellekka", "cave": "waterbirth_dungeon"},
            monsters=["dagannoth", "rock crab"],
            hostile=True,
            members=True,
            qlock=(
                "fremennik_trials",
                ("complete",),
                "Jarvald bars the gangplank: 'Waterbirth is FREMENNIK "
                "water, outerlander.' (Quest: The Fremennik Trials — speak "
                "to Brundt in Rellekka)",
            ),
        ),
        "waterbirth_dungeon": dict(
            name="Waterbirth Dungeon",
            desc="Sea-cut tunnels booming with surf. Dagannoths swarm the "
            "dark, and the deepest shaft breathes like something asleep "
            "('deep').",
            exits={"up": "waterbirth_island", "deep": "dks_lair"},
            monsters=["dagannoth"],
            hostile=True,
            members=True,
        ),
        "dks_lair": dict(
            name="The Kings' Lair",
            desc="A drowned cathedral of rock. THREE KINGS circle in the black "
            "water: REX the crusher, PRIME the storm-caller, SUPREME the "
            "spike-thrower. Fight one and the others circle...",
            exits={"up": "waterbirth_dungeon"},
            monsters=["dagannoth rex", "dagannoth prime", "dagannoth supreme"],
            members=True,
        ),
    }
)
ROOMS["seers_village"]["exits"]["north"] = "rellekka"
ROOMS["seers_village"]["desc"] += (
    " North, the road runs cold toward Rellekka and the Fremennik Province."
)
for _rm in (
    "rellekka",
    "rock_crab_coast",
    "neitiznot",
    "waterbirth_island",
    "waterbirth_dungeon",
    "dks_lair",
):
    REGIONS[_rm] = "Fremennik"
TRAVEL_HUBS["rellekka"] = "rellekka"
TRAVEL_NAMES.append("Rellekka")
REGION_AMBIENT["Fremennik"] = [
    "Gulls scream over the grey water.",
    "Somewhere in the longhall, a saga finds its chorus.",
    "The surf drags cold fingers up the shingle.",
    "A war-horn sounds far out across the sound, and falls silent.",
]
# --- The Fremennik Trials (3 QP) ---------------------------------------------
ALL_QUESTS["fremennik_trials"] = "The Fremennik Trials"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["fremennik_trials"] = 3
NPC_NAMES["fremennik_trials"] = "Brundt the Chieftain"
NPC_NAMES["olaf"] = "Olaf the Bard"
QUEST_STARTS["fremennik_trials"] = "Brundt the Chieftain, Rellekka"
QUEST_HINTS["fremennik_trials"] = {
    "hunt": "slay the Draugen haunting the rock crab coast east of Rellekka",
    "hunted": "report your kill to Brundt the Chieftain",
    "lyre": "bring Olaf the Bard maple logs and 2 balls of wool",
    "song": "perform in the longhall — talk to Brundt, lyre in hand",
    "feast": "bring Brundt 3 swordfish (cooked) for the longhall table",
}

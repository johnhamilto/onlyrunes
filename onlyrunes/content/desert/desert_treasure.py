"""Zulrah  (the toxic serpent of zul-andra, and the gear it bleeds)."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.content.quests.misthalin import complete_banner
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    BOSSES,
    EFFECT_NOTES,
    MONSTERS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_SPAWNS,
    QUEST_STARTS,
    QUEST_TALK,
    REGIONS,
    ROOMS,
    SPELLS,
    Monster,
    add_item,
    add_mob,
)
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES
from onlyrunes.systems.world.membership import ALTARS


# --- ancient magicks -----------------------------------------------------------
def anc_ice(p: Player, m: Monster, dmg: int) -> None:
    if not m.get("boss") or random.random() < 0.5:
        m["stunned"] = True
        print("  " + paint("Ice locks its limbs — FROZEN for a turn!", "bcyan"))


def anc_blood(p: Player, m: Monster, dmg: int) -> None:
    heal = max(1, dmg // 4)
    p.hp = max(p.hp, min(p.max_hp, p.hp + heal))
    print("  " + paint(f"Blood magic feeds you. (+{heal} hp)", "bred"))


def anc_shadow(p: Player, m: Monster, dmg: int) -> None:
    if m["attack"] > 10:
        m["attack"] = max(10, m["attack"] - 3)
        print("  " + paint("Shadow saps its aim. (-3 attack)", "purple"))


def anc_smoke(p: Player, m: Monster, dmg: int) -> None:
    if m["cur"] > 1:
        extra = min(random.randint(1, 4), m["cur"] - 1)
        m["cur"] -= extra
        print("  " + paint(f"The smoke chokes it for {extra} more.", "grey"))


SPELLS.update(
    {
        "smoke rush": {
            "type": "combat",
            "max": 13,
            "lvl": 50,
            "xp": 30,
            "book": "ancient",
            "effect": anc_smoke,
            "runes": {"fire rune": 1, "air rune": 1, "chaos rune": 2, "death rune": 2},
        },
        "shadow rush": {
            "type": "combat",
            "max": 14,
            "lvl": 52,
            "xp": 31,
            "book": "ancient",
            "effect": anc_shadow,
            "runes": {"earth rune": 1, "chaos rune": 2, "death rune": 2},
        },
        "blood rush": {
            "type": "combat",
            "max": 15,
            "lvl": 56,
            "xp": 33,
            "book": "ancient",
            "effect": anc_blood,
            "runes": {"chaos rune": 2, "death rune": 2, "blood rune": 1},
        },
        "ice rush": {
            "type": "combat",
            "max": 16,
            "lvl": 58,
            "xp": 34,
            "book": "ancient",
            "effect": anc_ice,
            "runes": {"water rune": 2, "chaos rune": 2, "death rune": 2},
        },
        "smoke blitz": {
            "type": "combat",
            "max": 23,
            "lvl": 74,
            "xp": 42,
            "book": "ancient",
            "effect": anc_smoke,
            "runes": {"fire rune": 2, "air rune": 2, "death rune": 2, "blood rune": 2},
        },
        "shadow blitz": {
            "type": "combat",
            "max": 24,
            "lvl": 76,
            "xp": 43,
            "book": "ancient",
            "effect": anc_shadow,
            "runes": {"earth rune": 2, "death rune": 2, "blood rune": 2},
        },
        "blood blitz": {
            "type": "combat",
            "max": 25,
            "lvl": 80,
            "xp": 45,
            "book": "ancient",
            "effect": anc_blood,
            "runes": {"death rune": 2, "blood rune": 4},
        },
        "ice blitz": {
            "type": "combat",
            "max": 26,
            "lvl": 82,
            "xp": 46,
            "book": "ancient",
            "effect": anc_ice,
            "runes": {"water rune": 3, "death rune": 2, "blood rune": 2},
        },
    }
)


def _jaldraocht_altar(p: Player) -> None:
    stage = quest_stage(p, "desert_treasure")
    if stage == "pyramid":
        complete_banner("Desert Treasure")
        say(
            "You set the four diamonds in the altar's carvings. The "
            "pyramid HUMS — and knowledge older than the gods floods "
            "your mind. ANCIENT MAGICKS unlocked: smoke, shadow, blood "
            "and ICE. ('autocast ice blitz' — the altar swaps your "
            "spellbook any time)",
            "bmagenta",
            "bold",
        )
        for gem in ("smoke diamond", "shadow diamond", "blood diamond", "ice diamond"):
            if p.has(gem):
                p.take(gem)
        p.quests["desert_treasure"] = "complete"
        p.spellbook = "ancient"
        p.gain_xp("magic", 20000)
    elif stage == "complete":
        p.spellbook = "ancient" if p.spellbook == "standard" else "standard"
        say(
            f"The altar turns its pages through your mind — spellbook "
            f"swapped to {p.spellbook.upper()}.",
            "bmagenta",
            "bold",
        )
    else:
        say(
            "The altar's carvings show four empty settings, cut for "
            "diamonds. (Quest: Desert Treasure — the archaeologist at "
            "Sophanem)",
            "grey",
        )


ALTARS["jaldraocht"] = _jaldraocht_altar
# --- the four guardians -----------------------------------------------------------
_DT_GUARDIANS = {
    "dessous": (
        "blood diamond",
        "mort_myre",
        {
            "abonus": 30,
            "atktype": ["slash", "magic"],
            "att": 120,
            "cb": 139,
            "dstab": 45,
            "dslash": 45,
            "dcrush": 40,
            "dmagic": 50,
            "drange": 45,
            "def": 70,
            "hp": 105,
            "maxhit": 13,
            "str": 115,
            "weak": "crush",
        },
    ),
    "kamil": (
        "ice diamond",
        "white_wolf_mountain",
        {
            "abonus": 32,
            "atktype": ["magic"],
            "att": 125,
            "cb": 154,
            "dstab": 50,
            "dslash": 50,
            "dcrush": 45,
            "dmagic": 55,
            "drange": 50,
            "def": 75,
            "hp": 110,
            "maxhit": 14,
            "str": 120,
            "weak": "slash",
        },
    ),
    "fareed": (
        "smoke diamond",
        "smoke_dungeon",
        {
            "abonus": 34,
            "atktype": ["magic", "crush"],
            "att": 130,
            "cb": 167,
            "dstab": 55,
            "dslash": 55,
            "dcrush": 50,
            "dmagic": 55,
            "drange": 55,
            "def": 78,
            "hp": 115,
            "maxhit": 15,
            "str": 125,
            "weak": "crush",
        },
    ),
    "damis": (
        "shadow diamond",
        "varrock_sewers",
        {
            "abonus": 36,
            "atktype": ["crush"],
            "att": 135,
            "cb": 174,
            "dstab": 55,
            "dslash": 55,
            "dcrush": 50,
            "dmagic": 60,
            "drange": 55,
            "def": 80,
            "hp": 120,
            "maxhit": 15,
            "str": 130,
            "weak": "crush",
        },
    ),
}


def _dt_guardian_alive(gem: str) -> Callable[..., Any]:
    return lambda p: quest_stage(p, "desert_treasure") == "diamonds" and not p.has(gem)


@on_kill.listen()
def _diamond_kill(p: Player, target: str) -> None:
    if quest_stage(p, "desert_treasure") == "diamonds" and target in _DT_GUARDIANS:
        gem, _room, _s = _DT_GUARDIANS[target]
        if not p.has(gem):
            p.add(gem)
            say(f"From the guardian's ashes you take the {gem.upper()}!", "bmagenta", "bold")


for _g, (_gem, _room, _st) in _DT_GUARDIANS.items():
    add_item(_gem, 5000, members=True)
    add_mob(_g, _st, [("coins", 500, 2000, 1.0)], members=True, rank="elite")
    MONSTERS[_g]["boss"] = True
    MONSTERS[_g]["rank"] = "boss"
    BOSSES.add(_g)
    QUEST_SPAWNS.append((_room, _g, _dt_guardian_alive(_gem)))
# --- the region --------------------------------------------------------------------
ROOMS.update(
    {
        "sophanem": dict(
            name="Sophanem",
            desc="The city of the dead, half-swallowed by sand. Priests "
            "whisper behind cat-masks, the great plunder pyramid stands "
            "open ('pyramid'), and an ARCHAEOLOGIST waves you over, "
            "dusty with excitement. Jaldraocht rises west ('west').",
            exits={"north": "nardah", "pyramid": "plunder_pyramid", "west": "jaldraocht"},
            npc="desert_treasure",
            desert=True,
            members=True,
        ),
        "plunder_pyramid": dict(
            name="The Plunder Pyramid",
            desc="Eight chambers of urns, snakes and sarcophagi, each richer "
            "and meaner than the last. ('plunder' — batch it if you "
            "dare; leaving resets your depth)",
            exits={"out": "sophanem"},
            desert=True,
            members=True,
        ),
        "jaldraocht": dict(
            name="Pyramid of Jaldraocht",
            desc="A black pyramid the sand refuses to touch. At its heart "
            "stands Azzanadra's altar, carved with four empty settings "
            "('pray altar').",
            exits={"east": "sophanem"},
            prayer_altar=True,
            desert=True,
            members=True,
        ),
    }
)
ROOMS["nardah"]["exits"]["south"] = "sophanem"
ROOMS["nardah"]["desc"] += " South, the road dies at Sophanem, city of the dead."
REGIONS.update({"sophanem": "AlKharid", "plunder_pyramid": "AlKharid", "jaldraocht": "AlKharid"})
# --- Desert Treasure (3 QP) --------------------------------------------------------
ALL_QUESTS["desert_treasure"] = "Desert Treasure"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["desert_treasure"] = 3
NPC_NAMES["desert_treasure"] = "The Archaeologist"
QUEST_STARTS["desert_treasure"] = "the Archaeologist, Sophanem (south of Nardah)"
QUEST_HINTS["desert_treasure"] = {
    "diamonds": "slay the four guardians: Dessous (Mort Myre), Kamil "
    "(White Wolf Mtn), Fareed (the smoke dungeon), Damis "
    "(Varrock sewers)",
    "pyramid": "carry the four diamonds to Jaldraocht and 'pray altar'",
}


def talk_archaeologist(p: Player) -> None:
    stage = quest_stage(p, "desert_treasure")
    if stage == "not_started":
        banner("Quest Start: Desert Treasure", color="purple", line_color="bmagenta")
        say(
            'The Archaeologist: "Four DIAMONDS — blood, ice, smoke, '
            "shadow — each guarded by something that should be dead. "
            "Bring all four to the black pyramid west of here, and the "
            "magic sealed inside is yours. I'd do it myself, but I've "
            'got a trowel."'
        )
        p.quests["desert_treasure"] = "diamonds"  # the four guardians wake
    elif stage == "diamonds":
        have = [g for g, (gem, _r, _s) in _DT_GUARDIANS.items() if p.has(gem)]
        if len(have) == 4:
            p.quests["desert_treasure"] = "pyramid"
            say(
                'The Archaeologist goes pale: "All FOUR? Then go — '
                "Jaldraocht, west of the city. Pray at the altar and "
                'take what Azzanadra left."',
                "byellow",
            )
        else:
            say(
                f'The Archaeologist: "{len(have)}/4 diamonds. Dessous '
                "haunts Mort Myre, Kamil the white peaks, Fareed the "
                "smoke below Pollnivneach, Damis the sewers of "
                'Varrock."'
            )
    elif stage == "pyramid":
        say('The Archaeologist: "Jaldraocht! West! Pray at the altar!"')
    elif stage == "complete":
        say(
            'The Archaeologist: "Careful with those spells — the last '
            'owner is still technically alive."'
        )


QUEST_TALK["desert_treasure"] = talk_archaeologist
# Up the jungle river from Shilo, the snake-priests of Zul-Andra feed
# their god. ZULRAH rotates through three forms mid-fight — green, red,
# blue — each attacking differently and each soft to a different style.
# Its fangs and scales build the toxic arsenal: blowpipe, serpentine
# helm, swamp trident.

# --- the toxic arsenal --------------------------------------------------------
add_item("tanzanite fang", 800000, members=True)
add_item("magic fang", 800000, members=True)
add_item("serpentine visage", 800000, members=True)
add_item(
    "toxic blowpipe",
    2500000,
    members=True,
    equip={"slot": "weapon", "arange": 60, "rstr": 40, "self_ammo": True, "req": {"ranged": 75}},
)
EFFECT_NOTES["toxic blowpipe"] = "chews its own scales for darts — ranged with no ammo needed"
add_item(
    "serpentine helm",
    1800000,
    members=True,
    equip={
        "slot": "head",
        "dstab": 30,
        "dslash": 32,
        "dcrush": 34,
        "dmagic": 10,
        "drange": 30,
        "str": 3,
        "req": {"defence": 75},
    },
)
EFFECT_NOTES["serpentine helm"] = "venom cannot touch you while it watches from your brow"
add_item(
    "trident of the swamp",
    3000000,
    members=True,
    equip={"slot": "weapon", "amagic": 28, "dmagic": 3, "powered": 25, "req": {"magic": 78}},
)
EFFECT_NOTES["trident of the swamp"] = "the sea trident, envenomed — runeless magic, max 25"
CRAFT_RECIPES.update(
    {
        "toxic blowpipe": ("tanzanite fang", 1, 73, 500),
        "serpentine helm": ("serpentine visage", 1, 52, 400),
    }
)

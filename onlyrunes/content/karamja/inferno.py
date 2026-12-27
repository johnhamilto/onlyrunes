"""Inferno."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.content.karamja.fight_caves import cmd_challenge, cmd_next, jad_take_turn
from onlyrunes.core.animation import tint
from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    MONSTER_ART,
    MONSTER_EFFECTS,
    MONSTERS,
    REGIONS,
    ROCKS,
    ROOMS,
    SHOPS,
    TRAVEL_HUBS,
    Monster,
    add_item,
    add_mob,
)
from onlyrunes.core.term import banner, bar_meter, paint, say, show_art
from onlyrunes.systems.combat.fight import start_combat
from onlyrunes.systems.combat.status import end_monster_turn
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.records.collection_log import log_loot
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- the Inferno roster ---------------------------------------------------------
_INFERNO_MOBS = {
    "jal-nib": (
        {
            "abonus": 5,
            "atktype": ["crush"],
            "att": 15,
            "cb": 32,
            "dstab": 5,
            "dslash": 5,
            "dcrush": 5,
            "dmagic": 5,
            "drange": 5,
            "def": 10,
            "hp": 10,
            "maxhit": 2,
            "str": 15,
            "weak": "crush",
        },
        [("tokkul", 10, 30, 1.0)],
        "easy",
    ),
    "jal-mejrah": (
        {
            "abonus": 20,
            "atktype": ["ranged"],
            "att": 60,
            "cb": 85,
            "dstab": 30,
            "dslash": 30,
            "dcrush": 30,
            "dmagic": 30,
            "drange": 30,
            "def": 55,
            "hp": 40,
            "maxhit": 7,
            "str": 60,
            "weak": "crush",
        },
        [("tokkul", 20, 60, 1.0)],
        "hard",
    ),
    "jal-ak": (
        {
            "abonus": 30,
            "atktype": ["magic", "ranged"],
            "att": 90,
            "cb": 165,
            "dstab": 45,
            "dslash": 45,
            "dcrush": 45,
            "dmagic": 45,
            "drange": 45,
            "def": 70,
            "hp": 70,
            "maxhit": 10,
            "str": 90,
            "weak": "crush",
        },
        [("tokkul", 40, 100, 1.0)],
        "elite",
    ),
    "jal-imkot": (
        {
            "abonus": 40,
            "atktype": ["crush"],
            "att": 120,
            "cb": 240,
            "dstab": 60,
            "dslash": 60,
            "dcrush": 60,
            "dmagic": 50,
            "drange": 60,
            "def": 85,
            "hp": 100,
            "maxhit": 14,
            "str": 130,
            "weak": "slash",
        },
        [("tokkul", 60, 140, 1.0)],
        "elite",
    ),
    "jal-xil": (
        {
            "abonus": 45,
            "atktype": ["ranged"],
            "att": 140,
            "cb": 370,
            "dstab": 65,
            "dslash": 65,
            "dcrush": 65,
            "dmagic": 55,
            "drange": 70,
            "def": 90,
            "hp": 125,
            "maxhit": 16,
            "str": 140,
            "weak": "crush",
        },
        [("tokkul", 80, 180, 1.0)],
        "elite",
    ),
    "jal-zek": (
        {
            "abonus": 50,
            "atktype": ["magic"],
            "att": 160,
            "cb": 490,
            "dstab": 70,
            "dslash": 70,
            "dcrush": 70,
            "dmagic": 70,
            "drange": 75,
            "def": 95,
            "hp": 150,
            "maxhit": 18,
            "str": 160,
            "weak": "crush",
        },
        [("tokkul", 100, 220, 1.0)],
        "elite",
    ),
}
for _im, (_st, _drops, _rank) in _INFERNO_MOBS.items():
    add_mob(_im, _st, _drops, members=True, rank=_rank)
MONSTER_EFFECTS["jal-mejrah"] = MONSTER_EFFECTS["tz-kih"]  # prayer-eater
add_mob(
    "jaltok-jad",
    {
        "abonus": 60,
        "atktype": ["magic", "ranged", "crush"],
        "att": 200,
        "cb": 900,
        "dstab": 65,
        "dslash": 65,
        "dcrush": 65,
        "dmagic": 65,
        "drange": 65,
        "def": 100,
        "hp": 250,
        "maxhit": 30,
        "str": 200,
        "weak": "crush",
    },
    [("tokkul", 300, 800, 1.0)],
    members=True,
)
MONSTERS["jaltok-jad"]["boss"] = True
MONSTERS["jaltok-jad"]["rank"] = "boss"
BOSSES.add("jaltok-jad")
BOSS_TURN["jaltok-jad"] = jad_take_turn  # telegraphs like his little kin
BOSS_INTRO["jaltok-jad"] = BOSS_INTRO.get("tztok-jad")
BOSS_DEATH["jaltok-jad"] = BOSS_DEATH.get("tztok-jad")
ZUK_ART = r"""
       \\  |  //        \\  |  //
    ====[#######]====[#######]====
      .-'  ___________________ '-.
     /    /  \   _______   /  \   \
    |    | () |  \     /  | () |   |
     \    \__/    \   /    \__/   /
      '-.          \ /         .-'
         '========= V ========='
"""


def _zuk_intro(name: str) -> list[str]:
    return [tint(ZUK_ART, "grey"), tint(ZUK_ART, "orange", "bold"), tint(ZUK_ART, "bred", "bold")]


def _zuk_death(name: str) -> list[str]:
    return [tint(ZUK_ART, "bred"), tint(ZUK_ART, "grey", "dim")]


def _zuk_take_turn(p: Player, m: Monster) -> str | None:
    """Zuk's barrage burns through prayer; every third turn the obsidian
    shield glides between you and the fire."""
    cyc = m.get("zuk_cycle", 0)
    m["zuk_cycle"] = cyc + 1
    if cyc % 3 == 2:
        say(
            "The obsidian shield glides across — you shelter in its "
            "shadow. TzKal-Zuk's fire breaks around you!",
            "bcyan",
        )
    else:
        style = "magic" if cyc % 2 else "ranged"
        say(f"TzKal-Zuk hurls a wall of burning {style}!", "bred", "bold")
        dmg = random.randint(10, m["max_hit"])
        if p.prayer_protects(style):
            dmg = int(dmg * 0.85)
            print(
                "  "
                + paint(
                    "Zuk's fury burns THROUGH your prayer — it barely softens the blow.", "bmagenta"
                )
            )
        p.hp -= dmg
        print(
            "  "
            + paint(f"The fire takes {dmg} from you.", "bred")
            + "  "
            + paint("HP ", "white")
            + bar_meter(max(p.hp, 0), p.max_hp, 18)
        )
    return end_monster_turn(p)


add_mob(
    "tzkal-zuk",
    {
        "abonus": 70,
        "atktype": ["ranged", "magic"],
        "att": 260,
        "cb": 1400,
        "dstab": 250,
        "dslash": 250,
        "dcrush": 250,
        "dmagic": 60,
        "drange": 80,
        "def": 100,
        "hp": 300,
        "maxhit": 26,
        "str": 260,
        "weak": "ranged",
    },
    [("tokkul", 1000, 3000, 1.0), ("uncut diamond", 1, 3, 0.5)],
    members=True,
)
MONSTERS["tzkal-zuk"]["boss"] = True
MONSTERS["tzkal-zuk"]["rank"] = "boss"
BOSSES.add("tzkal-zuk")
BOSS_TURN["tzkal-zuk"] = _zuk_take_turn
BOSS_INTRO["tzkal-zuk"] = _zuk_intro
BOSS_DEATH["tzkal-zuk"] = _zuk_death
MONSTER_ART["tzkal-zuk"] = ZUK_ART
# --- the Inferno machinery -------------------------------------------------------
INFERNO_WAVES = [
    "jal-nib",
    "jal-mejrah",
    "jal-ak",
    "jal-imkot",
    "jal-xil",
    "jal-zek",
    "jaltok-jad",
    "tzkal-zuk",
]


def _inferno_start_wave(p: Player) -> None:
    mon = INFERNO_WAVES[p.inferno_wave - 1]
    say(f"— Inferno wave {p.inferno_wave} of {len(INFERNO_WAVES)} —", "bred", "bold")
    start_combat(p, mon)


def _inferno_challenge(p: Player) -> None:
    if p.inferno_wave:
        say(
            f"You're mid-run — wave {p.inferno_wave}/{len(INFERNO_WAVES)}. "
            "Type 'next' to continue.",
            "byellow",
        )
        return
    banner("THE INFERNO", color="bred", line_color="red")
    say(
        'TzHaar-Ket-Keh: "The Fight Caves was the door, JalYt. This is '
        'the furnace. Eight waves. ZUK waits at the bottom."',
        "orange",
        "bold",
    )
    p.inferno_wave = 1
    _inferno_start_wave(p)


@cmd_challenge.around
def _challenge_inferno(inner: Callable[..., Any], p: Player, arg: str) -> Any:
    return _inferno_challenge(p) if ROOMS[p.location].get("inferno") else inner(p, arg)


@cmd_next.around
def _next_inferno_wave(inner: Callable[..., Any], p: Player, arg: str) -> Any:
    if ROOMS[p.location].get("inferno") and p.inferno_wave:
        return _inferno_start_wave(p)
    return inner(p, arg)


@on_kill.listen()
def _inferno_on_kill(p: Player, target: str) -> None:
    """Advance the Inferno after each wave kill; forge the champion."""
    wave = p.inferno_wave
    if not wave or not ROOMS[p.location].get("inferno") or target != INFERNO_WAVES[wave - 1]:
        return
    if wave < len(INFERNO_WAVES):
        p.inferno_wave += 1
        nxt = INFERNO_WAVES[p.inferno_wave - 1]
        say(
            f"Wave {wave} survived! Breathe, eat, rethink — then 'next' "
            f"(wave {p.inferno_wave}/{len(INFERNO_WAVES)}: {nxt}).",
            "byellow",
            "bold",
        )
    else:
        p.inferno_wave = 0
        show_art(ART_QUEST, "gold", center=True)
        banner("THE INFERNO — EXTINGUISHED", color="bred", line_color="red")
        p.add("infernal cape")
        log_loot(p, "infernal cape", 1, "tzkal-zuk")
        say(
            'TzHaar-Ket-Keh stares into the cooling dark: "...Zuk is '
            'beaten. Take the cape, JalYt. It is quenched in his fire."',
            "orange",
            "bold",
        )
        say("You receive the INFERNAL CAPE! ('equip infernal cape')", "bgreen", "bold")


# --- the region --------------------------------------------------------------------
ROOMS.update(
    {
        "tai_bwo_wannai": dict(
            name="Tai Bwo Wannai",
            desc="A machete-hacked clearing where the Wannai tribe drums "
            "against the jungle dark. The spears here weep green at the "
            "tip — mind the TRIBESMEN. Shilo's gem road runs south.",
            exits={"north": "brimhaven", "south": "shilo_village"},
            monsters=["tribesman"],
            shop="tai_bwo",
            hostile=True,
            members=True,
        ),
        "shilo_village": dict(
            name="Shilo Village",
            desc="A stockaded mining town on the Shilo river. The famous GEM "
            "MINE glitters even in torchlight ('mine gem rock'), and "
            "fly-fishers work the rapids.",
            exits={"north": "tai_bwo_wannai"},
            bank=True,
            rocks=["gem rock"],
            fish_tools=["fly", "rod"],
            members=True,
        ),
        "brimhaven_dungeon": dict(
            name="Brimhaven Dungeon",
            desc="Saniboch's damp stairwell opens into a cavern of red "
            "scales and old gold. RED DRAGONS nest here, and an iron "
            "door glows at the deep end ('deeper').",
            exits={"out": "brimhaven", "deeper": "dragon_forge"},
            monsters=["red dragon", "moss giant"],
            hostile=True,
            members=True,
            fee=(
                875,
                "Saniboch grins: 'The dungeon eats adventurers, friend. 875 coins to feed it you.'",
            ),
        ),
        "dragon_forge": dict(
            name="The Dragon Forge",
            desc="A vault of ancient dwarven fire where METAL DRAGONS pace "
            "on iron claws — bronze, iron, steel. Bring an anti-dragon "
            "shield or bring a will.",
            exits={"back": "brimhaven_dungeon"},
            monsters=["bronze dragon", "iron dragon", "steel dragon"],
            hostile=True,
            members=True,
        ),
        "mor_ul_rek": dict(
            name="Mor Ul Rek",
            desc="The obsidian city of the TzHaar, lit by lava-light. "
            "TzHaar-Hur traders take TOKKUL for obsidian ('redeem'), "
            "and a sealed crack in the floor breathes white heat "
            "('inferno').",
            exits={"out": "karamja_volcano", "inferno": "the_inferno"},
            members=True,
        ),
        "the_inferno": dict(
            name="The Inferno",
            desc="The bottom of the world. Everything here is fire that "
            "learned to want things. ('challenge' — eight waves, then "
            "ZUK)",
            exits={"out": "mor_ul_rek"},
            inferno=True,
            members=True,
            gear_lock=(
                ["fire cape|infernal cape"],
                "TzHaar-Ket-Keh bars the crack: 'The furnace is for "
                "PROVEN JalYt. Wear your fire cape.'",
            ),
        ),
    }
)
SHOPS["tai_bwo"] = {"antipoison": 120, "machete": 40, "banana": 3}
add_item("machete", 40, members=True, equip={"slot": "weapon", "aslash": 7, "str": 6})
ROOMS["brimhaven"]["exits"]["south"] = "tai_bwo_wannai"
ROOMS["brimhaven"]["exits"]["dungeon"] = "brimhaven_dungeon"
ROOMS["brimhaven"]["desc"] += (
    " A jungle track vanishes south toward "
    "Tai Bwo Wannai, and Saniboch loiters by "
    "a dungeon mouth ('dungeon')."
)
ROOMS["karamja_volcano"]["exits"]["city"] = "mor_ul_rek"
ROOMS["karamja_volcano"]["desc"] += (
    " Deeper in the rock, lava-light marks the TzHaar city of Mor Ul Rek ('city')."
)
ROCKS["gem rock"] = ("uncut sapphire", 40, 65)
for _rm in (
    "tai_bwo_wannai",
    "shilo_village",
    "brimhaven_dungeon",
    "dragon_forge",
    "mor_ul_rek",
    "the_inferno",
):
    REGIONS[_rm] = "Karamja"
TRAVEL_HUBS["shilo"] = "shilo_village"
TRAVEL_NAMES.append("Shilo")

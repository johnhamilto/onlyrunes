"""Warlords."""

from __future__ import annotations

import random

from onlyrunes.content.art.superbosses import (
    fx_bolt,
    fx_bolt_blue,
    fx_charge,
    fx_darkness,
    fx_lash,
    fx_roar,
    fx_smash,
    fx_tail,
    fx_web,
)
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BOSS_TURN, BOSSES, MONSTERS, REGIONS, ROOMS, Monster, add_mob
from onlyrunes.core.term import paint
from onlyrunes.systems.combat.bosses import boss_take_turn


# --- the warlords ---------------------------------------------------------------
def _chaos_disrobe(p: Player, m: Monster, dmg: int) -> None:
    slots = [s for s, it in p.equipment.items() if it and s != "weapon"]
    if slots and random.random() < 0.4:
        s = random.choice(slots)
        it = p.equipment[s]
        p.equipment[s] = None
        p.add(it)
        print("  " + paint(f"A tendril flicks your {it} into the mud! (re-equip it)", "bmagenta"))


def _scorpia_sting(p: Player, m: Monster, dmg: int) -> None:
    if dmg > 0 and not p.poison and random.random() < 0.5:
        p.poison = 3
        print("  " + paint("Scorpia's sting pumps venom into you — POISONED!", "green"))


def _venenatis_web(p: Player, m: Monster, dmg: int) -> None:
    if dmg > 0 and random.random() < 0.3:
        p.run_energy = max(0, p.run_energy - 20)
        print("  " + paint("Sticky silk tangles your legs. (-20 run energy)", "grey"))


_WARLORDS = {
    "callisto": (
        {
            "abonus": 45,
            "atktype": ["crush"],
            "att": 180,
            "cb": 470,
            "dstab": 40,
            "dslash": 75,
            "dcrush": 75,
            "dmagic": 70,
            "drange": 75,
            "def": 95,
            "hp": 255,
            "maxhit": 25,
            "str": 190,
            "weak": "stab",
        },
        [
            ("big bones", 1, 1, 1.0),
            ("coins", 3000, 15000, 1.0),
            ("tyrannical ring", 1, 1, 0.04),
            ("dragon pickaxe", 1, 1, 0.03),
            ("grimy ranarr", 2, 5, 0.4),
        ],
        [
            {
                "label": "a mauling charge",
                "verb": "barrels in with",
                "color": ("bred", "bold"),
                "builder": fx_charge,
                "mult": 1.2,
                "w": 3,
                "atype": "crush",
            },
            {
                "label": "a ground-shaking roar",
                "verb": "erupts with",
                "color": ("orange",),
                "builder": fx_roar,
                "mult": 0.9,
                "w": 2,
                "atype": "crush",
            },
        ],
    ),
    "venenatis": (
        {
            "abonus": 40,
            "atktype": ["magic"],
            "att": 170,
            "cb": 464,
            "dstab": 70,
            "dslash": 70,
            "dcrush": 40,
            "dmagic": 70,
            "drange": 70,
            "def": 90,
            "hp": 255,
            "maxhit": 23,
            "str": 160,
            "weak": "crush",
        },
        [
            ("big bones", 1, 1, 1.0),
            ("coins", 3000, 15000, 1.0),
            ("treasonous ring", 1, 1, 0.04),
            ("dragon pickaxe", 1, 1, 0.03),
            ("grimy ranarr", 2, 5, 0.4),
        ],
        [
            {
                "label": "a bolt of woven lightning",
                "verb": "spits",
                "color": ("bmagenta", "bold"),
                "builder": fx_bolt,
                "mult": 1.1,
                "w": 3,
                "atype": "magic",
            },
            {
                "label": "a cast of clinging web",
                "verb": "throws",
                "color": ("grey",),
                "builder": fx_web,
                "mult": 0.8,
                "w": 2,
                "atype": "ranged",
                "effect": _venenatis_web,
            },
        ],
    ),
    "vet'ion": (
        {
            "abonus": 45,
            "atktype": ["crush"],
            "att": 175,
            "cb": 454,
            "dstab": 70,
            "dslash": 70,
            "dcrush": 45,
            "dmagic": 65,
            "drange": 70,
            "def": 90,
            "hp": 220,
            "maxhit": 24,
            "str": 180,
            "weak": "crush",
        },
        [
            ("big bones", 1, 1, 1.0),
            ("coins", 3000, 15000, 1.0),
            ("ring of the gods", 1, 1, 0.04),
            ("dragon pickaxe", 1, 1, 0.03),
            ("grimy ranarr", 2, 5, 0.4),
        ],
        [
            {
                "label": "a sledge of grave-iron",
                "verb": "swings",
                "color": ("purple", "bold"),
                "builder": fx_smash,
                "mult": 1.15,
                "w": 3,
                "atype": "crush",
            },
            {
                "label": "a crackle of earth-lightning",
                "verb": "calls down",
                "color": ("bmagenta",),
                "builder": fx_bolt,
                "mult": 1.0,
                "w": 2,
                "atype": "magic",
            },
        ],
    ),
    "scorpia": (
        {
            "abonus": 35,
            "atktype": ["stab"],
            "att": 140,
            "cb": 225,
            "dstab": 60,
            "dslash": 60,
            "dcrush": 40,
            "dmagic": 55,
            "drange": 60,
            "def": 80,
            "hp": 200,
            "maxhit": 16,
            "str": 140,
            "weak": "crush",
        },
        [
            ("big bones", 1, 1, 1.0),
            ("coins", 2000, 9000, 1.0),
            ("odium shard", 1, 1, 0.2),
            ("malediction shard", 1, 1, 0.2),
            ("antipoison", 1, 2, 0.4),
        ],
        [
            {
                "label": "her barbed tail",
                "verb": "whips over with",
                "color": ("green", "bold"),
                "builder": fx_tail,
                "mult": 1.1,
                "w": 3,
                "atype": "stab",
                "effect": _scorpia_sting,
            },
            {
                "label": "a crushing pincer",
                "verb": "snaps",
                "color": ("byellow",),
                "builder": fx_smash,
                "mult": 1.0,
                "w": 2,
                "atype": "crush",
            },
        ],
    ),
    "chaos elemental": (
        {
            "abonus": 40,
            "atktype": ["magic", "ranged", "crush"],
            "att": 160,
            "cb": 305,
            "dstab": 65,
            "dslash": 45,
            "dcrush": 65,
            "dmagic": 65,
            "drange": 65,
            "def": 90,
            "hp": 250,
            "maxhit": 21,
            "str": 150,
            "weak": "slash",
        },
        [
            ("coins", 3000, 12000, 1.0),
            ("dragon pickaxe", 1, 1, 0.03),
            ("uncut ruby", 1, 3, 0.4),
            ("blood rune", 5, 20, 0.5),
        ],
        [
            {
                "label": "a lash of raw chaos",
                "verb": "whips out",
                "color": ("bmagenta", "bold"),
                "builder": fx_bolt,
                "mult": 1.1,
                "w": 3,
                "atype": "magic",
            },
            {
                "label": "a discombobulating tendril",
                "verb": "flicks",
                "color": ("purple",),
                "builder": fx_lash,
                "mult": 0.7,
                "w": 2,
                "atype": "ranged",
                "effect": _chaos_disrobe,
            },
        ],
    ),
    "kolodion": (
        {
            "abonus": 45,
            "atktype": ["magic"],
            "att": 150,
            "cb": 204,
            "dstab": 80,
            "dslash": 80,
            "dcrush": 80,
            "dmagic": 60,
            "drange": 80,
            "def": 85,
            "hp": 170,
            "maxhit": 18,
            "str": 140,
            "weak": "magic",
        },
        [
            ("god cape", 1, 1, 1.0),
            ("god staff", 1, 1, 1.0),
            ("blood rune", 10, 30, 1.0),
            ("coins", 1000, 5000, 1.0),
        ],
        [
            {
                "label": "a searing bolt of pure magic",
                "verb": "hurls",
                "color": ("bblue", "bold"),
                "builder": fx_bolt_blue,
                "mult": 1.1,
                "w": 3,
                "atype": "magic",
            },
            {
                "label": "a shapeshifted maul-swing",
                "verb": "morphs into",
                "color": ("purple",),
                "builder": fx_smash,
                "mult": 0.9,
                "w": 2,
                "atype": "crush",
            },
        ],
    ),
    "corporeal beast": (
        {
            "abonus": 50,
            "atktype": ["magic", "stab"],
            "att": 220,
            "cb": 785,
            "dstab": 65,
            "dslash": 90,
            "dcrush": 90,
            "dmagic": 80,
            "drange": 90,
            "def": 110,
            "hp": 320,
            "maxhit": 26,
            "str": 220,
            "weak": "stab",
        },
        [
            ("big bones", 1, 1, 1.0),
            ("coins", 8000, 25000, 1.0),
            ("spirit shield", 1, 1, 0.06),
            ("holy elixir", 1, 1, 0.03),
            ("uncut diamond", 2, 4, 0.5),
        ],
        [
            {
                "label": "a gore of black horn",
                "verb": "lowers into",
                "color": ("grey", "bold"),
                "builder": fx_charge,
                "mult": 1.15,
                "w": 3,
                "atype": "stab",
            },
            {
                "label": "a scything blast of dark energy",
                "verb": "exhales",
                "color": ("bmagenta", "bold"),
                "builder": fx_darkness,
                "mult": 1.05,
                "w": 3,
                "atype": "magic",
            },
        ],
    ),
}
for _w, (_st, _drops, _atk) in _WARLORDS.items():
    add_mob(_w, _st, _drops, members=True)
    MONSTERS[_w]["boss"] = True
    MONSTERS[_w]["rank"] = "boss"
    BOSSES.add(_w)
    BOSS_TURN[_w] = (lambda atk: lambda p, m: boss_take_turn(p, m, atk))(_atk)
MONSTERS["vet'ion"]["transform"] = True
MONSTERS["vet'ion"]["transform_msg"] = (
    "VET'ION collapses — and claws "
    "straight back out of the mud, "
    "wreathed in purple flame. "
    "TWICE-BURIED, TWICE-RISEN!"
)
MONSTERS["kolodion"]["mage_only"] = True
MONSTERS["corporeal beast"]["corporeal"] = True
# --- the wastes -------------------------------------------------------------------
ROOMS.update(
    {
        "wilderness_wastes": dict(
            name="Western Wastes",
            desc="A mud-flat of old battlefields under a bruised sky. Lairs "
            "pock the wastes: a bear-den ('bear'), a web-choked hollow "
            "('spider'), a burial rift ('skeleton'), a scorpion pit "
            "('scorpion'), churned ground where the air argues with "
            "itself ('chaos'), Kolodion's arena ('arena') and a cave "
            "mouth of utter dark ('beast').",
            exits={
                "east": "deep_wilderness",
                "bear": "callisto_den",
                "spider": "venenatis_lair",
                "skeleton": "vetion_rift",
                "scorpion": "scorpia_pit",
                "chaos": "chaos_ele_lair",
                "arena": "mage_arena",
                "beast": "corp_cave",
            },
            monsters=["dark warrior", "green dragon"],
            hostile=True,
            members=True,
        ),
        "callisto_den": dict(
            name="Callisto's Den",
            desc="Bones of every size carpet the clearing. CALLISTO rises on "
            "his hind legs — a bear the size of a barn, and angrier.",
            exits={"out": "wilderness_wastes"},
            monsters=["callisto"],
            members=True,
        ),
        "venenatis_lair": dict(
            name="Venenatis' Hollow",
            desc="Webs thick as ship-rope sag between dead trees. VENENATIS "
            "descends slowly, tasting the air with her forelegs.",
            exits={"out": "wilderness_wastes"},
            monsters=["venenatis"],
            members=True,
        ),
        "vetion_rift": dict(
            name="Vet'ion's Rift",
            desc="A grave that wouldn't stay shut. VET'ION stands in the "
            "broken earth, purple fire in his empty eyes.",
            exits={"out": "wilderness_wastes"},
            monsters=["vet'ion"],
            members=True,
        ),
        "scorpia_pit": dict(
            name="Scorpia's Pit",
            desc="A chalk-white pit that clicks and rustles. SCORPIA scuttles "
            "up from the dark, tail curling overhead.",
            exits={"out": "wilderness_wastes"},
            monsters=["scorpia"],
            members=True,
        ),
        "chaos_ele_lair": dict(
            name="The Churned Ground",
            desc="The mud here is wrong — it flows uphill. THE CHAOS "
            "ELEMENTAL drifts over it, a storm with opinions.",
            exits={"out": "wilderness_wastes"},
            monsters=["chaos elemental"],
            members=True,
        ),
        "mage_arena": dict(
            name="The Mage Arena",
            desc="A ring of scorched obsidian in the wastes. KOLODION grins: "
            "'Rules are rules — MAGIC ONLY. Beat me and choose your "
            "god.' (his prize: a god cape and staff)",
            exits={"out": "wilderness_wastes"},
            monsters=["kolodion"],
            members=True,
        ),
        "corp_cave": dict(
            name="Cave of the Corporeal Beast",
            desc="Dark that eats your torchlight. THE CORPOREAL BEAST fills "
            "the cavern wall to wall — bring a SPEAR, or bring regret.",
            exits={"out": "wilderness_wastes"},
            monsters=["corporeal beast"],
            members=True,
        ),
    }
)
ROOMS["deep_wilderness"]["exits"]["wastes"] = "wilderness_wastes"
for _rm in (
    "wilderness_wastes",
    "callisto_den",
    "venenatis_lair",
    "vetion_rift",
    "scorpia_pit",
    "chaos_ele_lair",
    "mage_arena",
    "corp_cave",
):
    REGIONS[_rm] = "Wilderness"

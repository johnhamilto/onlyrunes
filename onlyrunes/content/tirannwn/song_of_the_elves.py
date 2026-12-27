"""Tirannwn  (the underground pass, song of the elves, prifddinas, the gauntlet, and zalcano)."""

from __future__ import annotations

import random

from onlyrunes.content.art.superbosses import fx, fx_bolt_blue, fx_slag
from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    EFFECT_NOTES,
    MONSTER_ART,
    MONSTERS,
    QUEST_SPAWNS,
    QUEST_TALK,
    Monster,
    add_item,
    add_mob,
)
from onlyrunes.core.term import banner, paint, say, show_art
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.victory import AFTER_SLAYER, on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES

# West of Ardougne a tunnel swallows the light: the Underground Pass opens
# onto Isafdar, the elven forest, where Eluned begins SONG OF THE ELVES —
# slay the Fragment of Seren at the gates and the crystal city of
# PRIFDDINAS opens: a bank amid singing towers, THE GAUNTLET (Crystalline
# Hunllef, source of the crystal armoury) and Zalcano's mine (the skilling
# boss only a pickaxe can crack).

# --- the crystal armoury -------------------------------------------------------
add_item("crystal shard", 1200, members=True)
EFFECT_NOTES["crystal shard"] = "a splinter of living crystal — Prifddinas hums with them"
add_item("crystal armour seed", 800000, members=True)
EFFECT_NOTES["crystal armour seed"] = "sing it into crystal armour ('craft crystal body' / 'legs')"
add_item("enhanced crystal weapon seed", 4500000, members=True)
EFFECT_NOTES["enhanced crystal weapon seed"] = (
    "the rarest song of the Gauntlet — becomes the blade of saeldor"
)
add_item(
    "blade of saeldor",
    5200000,
    members=True,
    equip={
        "slot": "weapon",
        "astab": 55,
        "aslash": 94,
        "acrush": 40,
        "str": 89,
        "req": {"attack": 80},
    },
)
EFFECT_NOTES["blade of saeldor"] = "a sword sung from crystal — the sharpest slash in Gielinor"
add_item(
    "crystal body",
    1500000,
    members=True,
    equip={
        "slot": "body",
        "arange": 14,
        "amagic": 10,
        "dstab": 70,
        "dslash": 78,
        "dcrush": 72,
        "dmagic": 55,
        "drange": 80,
        "req": {"defence": 70, "crafting": 72},
    },
)
add_item(
    "crystal legs",
    1100000,
    members=True,
    equip={
        "slot": "legs",
        "arange": 9,
        "amagic": 6,
        "dstab": 45,
        "dslash": 50,
        "dcrush": 47,
        "dmagic": 35,
        "drange": 52,
        "req": {"defence": 70, "crafting": 72},
    },
)
EFFECT_NOTES["crystal body"] = "hybrid crystal plate — arrows and spells both fly truer"
CRAFT_RECIPES.update(
    {
        "blade of saeldor": ("enhanced crystal weapon seed", 1, 82, 1500),
        "crystal body": ("crystal armour seed", 1, 74, 900),
        "crystal legs": ("crystal armour seed", 1, 72, 700),
    }
)
# --- the elves of Isafdar --------------------------------------------------------
add_mob(
    "elf warrior",
    {
        "abonus": 20,
        "atktype": ["stab", "ranged"],
        "att": 90,
        "cb": 108,
        "dstab": 35,
        "dslash": 40,
        "dcrush": 35,
        "dmagic": 40,
        "drange": 45,
        "def": 80,
        "hp": 105,
        "maxhit": 11,
        "str": 90,
        "weak": "crush",
    },
    [("coins", 200, 900, 1.0), ("crystal shard", 1, 2, 0.15), ("grimy ranarr", 1, 3, 0.2)],
    members=True,
    rank="hard",
)
# --- Fragment of Seren (Song of the Elves finale) --------------------------------
SEREN_ART = r"""
          .    /\    .
         / \  /  \  / \
        <   \/ () \/   >     the FRAGMENT OF SEREN —
         \   |    |   /       grief given crystal form
        < \  |    |  / >
         \ \_|____|_/ /
          '   \  /   '
               \/
"""


def _seren_heal(p: Player, m: Monster, dmg: int) -> None:
    if m["cur"] > 0 and m["cur"] < m["hp"] and random.random() < 0.35:
        heal = min(random.randint(4, 10), m["hp"] - m["cur"])
        m["cur"] += heal
        print("  " + paint(f"Shards sing themselves whole again. (+{heal})", "bcyan"))


SEREN_ATTACKS = [
    {
        "label": "a lance of crystal light",
        "verb": "focuses",
        "color": ("bcyan", "bold"),
        "builder": fx_bolt_blue,
        "mult": 1.1,
        "w": 3,
        "atype": "magic",
    },
    {
        "label": "a storm of singing shards",
        "verb": "scatters",
        "color": ("bwhite", "bold"),
        "builder": fx_slag,
        "mult": 0.9,
        "w": 2,
        "atype": "ranged",
        "effect": _seren_heal,
    },
]


def _seren_intro(name: str) -> list[str]:
    return fx((SEREN_ART, "grey", "dim"), (SEREN_ART, "bcyan"), (SEREN_ART, "bwhite", "bold"))


def _seren_death(name: str) -> list[str]:
    return fx((SEREN_ART, "bcyan"), (SEREN_ART, "grey", "dim"))


add_mob(
    "fragment of seren",
    {
        "abonus": 40,
        "atktype": ["magic", "ranged"],
        "att": 200,
        "cb": 494,
        "dstab": 90,
        "dslash": 90,
        "dcrush": 60,
        "dmagic": 95,
        "drange": 90,
        "def": 130,
        "hp": 250,
        "maxhit": 22,
        "str": 170,
        "weak": "crush",
    },
    [("crystal shard", 6, 14, 1.0), ("coins", 6000, 18000, 1.0)],
    members=True,
)
MONSTERS["fragment of seren"]["boss"] = True
MONSTERS["fragment of seren"]["rank"] = "boss"
BOSSES.add("fragment of seren")
BOSS_TURN["fragment of seren"] = lambda p, m: boss_take_turn(p, m, SEREN_ATTACKS)
BOSS_INTRO["fragment of seren"] = _seren_intro
BOSS_DEATH["fragment of seren"] = _seren_death
MONSTER_ART["fragment of seren"] = SEREN_ART


def talk_eluned(p: Player) -> None:
    stage = quest_stage(p, "song_of_the_elves")
    if stage == "not_started":
        banner("Quest Start: Song of the Elves", color="purple", line_color="bmagenta")
        say(
            'Eluned: "Prifddinas has been sealed for an age — and what '
            "seals it is no gate. A FRAGMENT OF SEREN, our own goddess's "
            "grief, stands vigil and strikes down all who approach. End "
            'her sorrow at the gates, and the city will sing again."'
        )
        p.quests["song_of_the_elves"] = "seren"
    elif stage == "seren":
        say(
            "Eluned: \"The Fragment waits at the gates ('gates'). Crush "
            "weapons shatter crystal best — and go blessed, her light "
            'burns."'
        )
    elif stage == "complete":
        say(
            'Eluned: "The city sings because of you. The Gauntlet and '
            "Zalcano's mine test even heroes — go well.\""
        )


QUEST_TALK["song_of_the_elves"] = talk_eluned
# the Fragment stands vigil only while the quest demands it
QUEST_SPAWNS.append(
    (
        "prifddinas_gates",
        "fragment of seren",
        lambda pl: quest_stage(pl, "song_of_the_elves") == "seren",
    )
)


# --- kill hooks: Seren's fall opens the city; Zalcano pays in xp ------------------
@on_kill.listen(order=AFTER_SLAYER)
def _tirannwn_kill(p: Player, target: str) -> None:
    if target == "fragment of seren" and quest_stage(p, "song_of_the_elves") == "seren":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Song of the Elves", color="byellow", line_color="gold")
        say(
            "The Fragment sighs into a rain of gentle light, and the "
            "gates of Prifddinas swing wide for the first time in an age. "
            "20,000 agility and 20,000 crafting xp awarded — and the "
            "elves press CRYSTAL SHARDS into your hands.",
            "bgreen",
        )
        p.gain_xp("agility", 20000)
        p.gain_xp("crafting", 20000)
        p.add("crystal shard", 20)
        p.quests["song_of_the_elves"] = "complete"
    if target == "zalcano":
        mxp, sxp = 1500, 1000
        p.gain_xp("mining", mxp)
        p.gain_xp("smithing", sxp)
        say("Prospecting her shattered core pays in kind.", "brown")

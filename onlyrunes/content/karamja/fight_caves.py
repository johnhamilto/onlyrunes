"""The Fight Caves: seven waves that end with TzTok-Jad, and the fire cape."""

from __future__ import annotations

import random

from onlyrunes.content.art.fight_caves import (
    JAD_ART,
    KET_ZEK_ART,
    TOK_XIL_ART,
    TZ_KEK_ART,
    TZ_KIH_ART,
    YT_MEJKOT_ART,
)
from onlyrunes.content.bosses.common import add_boss, frames, hurt
from onlyrunes.core.animation import animate
from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    MONSTER_ART,
    MONSTER_EFFECTS,
    MONSTERS,
    NPC_NAMES,
    QUEST_TALK,
    REGIONS,
    ROOMS,
    Monster,
    add_item,
    add_mob,
    command,
)
from onlyrunes.core.term import banner, paint, say, show_art
from onlyrunes.systems.combat.fight import start_combat
from onlyrunes.systems.combat.status import end_monster_turn
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.records.collection_log import log_loot

# 'challenge' in the Fight Caves starts a run: seven waves of TzHaar-kin,
# 'next' between waves (heal up first!), leaving or dying abandons the run.
# Each TzHaar has its OSRS signature: Tz-Kih drains prayer, Tz-Kek's spikes
# recoil, Tok-Xil shoots, Yt-MejKot heals itself, Ket-Zek blasts magic. The
# final wave is TzTok-Jad, who telegraphs every attack — switch to the right
# protection prayer or be flattened. Reward: the fire cape (and tokkul).
add_item("tokkul", 1)  # the obsidian currency of the TzHaar
add_mob(
    "tz-kih",
    {
        "abonus": 0,
        "atktype": ["crush"],
        "att": 32,
        "cb": 22,
        "dstab": 0,
        "dslash": 0,
        "dcrush": 0,
        "dmagic": 0,
        "drange": 0,
        "def": 12,
        "hp": 10,
        "maxhit": 4,
        "str": 30,
        "weak": "crush",
    },
    [("tokkul", 3, 9, 1.0)],
    members=True,
    rank="easy",
)
add_mob(
    "tz-kek",
    {
        "abonus": 0,
        "atktype": ["crush"],
        "att": 40,
        "cb": 45,
        "dstab": 5,
        "dslash": 5,
        "dcrush": 5,
        "dmagic": 5,
        "drange": 5,
        "def": 28,
        "hp": 20,
        "maxhit": 7,
        "str": 40,
        "weak": "slash",
    },
    [("tokkul", 6, 15, 1.0)],
    members=True,
    rank="medium",
)
MONSTERS["tz-kek"]["recoil"] = 1  # spiked hide: melee hits bite back
add_mob(
    "tok-xil",
    {
        "abonus": 20,
        "atktype": ["ranged"],
        "att": 65,
        "cb": 90,
        "dstab": 20,
        "dslash": 20,
        "dcrush": 20,
        "dmagic": 10,
        "drange": 25,
        "def": 45,
        "hp": 40,
        "maxhit": 13,
        "str": 60,
        "weak": "stab",
    },
    [("tokkul", 15, 40, 1.0)],
    members=True,
    rank="hard",
)
add_mob(
    "yt-mejkot",
    {
        "abonus": 10,
        "atktype": ["slash"],
        "att": 90,
        "cb": 180,
        "dstab": 40,
        "dslash": 45,
        "dcrush": 40,
        "dmagic": 30,
        "drange": 40,
        "def": 65,
        "hp": 80,
        "maxhit": 20,
        "str": 95,
        "weak": "stab",
    },
    [("tokkul", 30, 90, 1.0)],
    members=True,
    rank="elite",
)
add_mob(
    "ket-zek",
    {
        "abonus": 40,
        "atktype": ["magic"],
        "att": 130,
        "cb": 360,
        "dstab": 45,
        "dslash": 60,
        "dcrush": 60,
        "dmagic": 70,
        "drange": 60,
        "def": 80,
        "hp": 160,
        "maxhit": 22,
        "str": 120,
        "weak": "stab",
    },
    [("tokkul", 90, 270, 1.0)],
    members=True,
    rank="elite",
)
MONSTER_ART["tz-kih"] = TZ_KIH_ART
MONSTER_ART["tz-kek"] = TZ_KEK_ART
MONSTER_ART["tok-xil"] = TOK_XIL_ART
MONSTER_ART["yt-mejkot"] = YT_MEJKOT_ART
MONSTER_ART["ket-zek"] = KET_ZEK_ART


def _kih_drain(p: Player, m: Monster, dmg: int) -> None:
    if p.prayer_points > 0:
        drain = dmg + 2
        p.prayer_points = max(0, p.prayer_points - drain)
        print("  " + paint(f"The Tz-Kih latches on and drains {drain} prayer points!", "bmagenta"))


def _mejkot_heal(p: Player, m: Monster, dmg: int) -> None:
    if m["cur"] < m["hp"]:
        heal = random.randint(3, 8)
        m["cur"] = min(m["hp"], m["cur"] + heal)
        print(
            "  " + paint(f"The Yt-MejKot knits its obsidian flesh back together. (+{heal})", "lime")
        )


MONSTER_EFFECTS["tz-kih"] = _kih_drain
MONSTER_EFFECTS["yt-mejkot"] = _mejkot_heal
CAVE_WAVES = ["tz-kih", "tz-kek", "tok-xil", "yt-mejkot", "ket-zek", "ket-zek", "tztok-jad"]
add_item(
    "fire cape",
    50000,
    members=True,
    equip={
        "astab": 1,
        "aslash": 1,
        "acrush": 1,
        "amagic": 1,
        "arange": 1,
        "dstab": 11,
        "dslash": 11,
        "dcrush": 11,
        "dmagic": 11,
        "drange": 11,
        "str": 4,
        "prayer": 2,
        "slot": "cape",
    },
)


JAD_CUES = {
    "magic": "TzTok-Jad rears back, flame gathering between his horns — "
    "MAGIC is coming! (pray 'protect from magic')",
    "ranged": "TzTok-Jad slams his forelegs into the rock — a boulder "
    "barrage is coming! (pray 'protect from missiles')",
    "melee": "TzTok-Jad crouches low, jaws gaping wide — a MELEE bite is "
    "coming! (pray 'protect from melee')",
}


_jad_strikes = frames((JAD_ART, "orange", "bold"), (JAD_ART, "bred", "bold"))


def jad_take_turn(p: Player, m: Monster) -> str | None:
    """Jad telegraphs each attack a turn ahead: pray right or be flattened."""
    style = m.get("jad_next")
    if style:
        animate(_jad_strikes(), delay=0.12, center=True)
        say(f"{m['name'].title()} unleashes his {style} attack!", "orange", "bold")
        if p.prayer_protects(style):
            print(
                "  " + paint("Your prayer holds — the attack breaks harmlessly over you!", "bcyan")
            )
        else:
            dmg = random.randint(8, m["max_hit"])
            hurt(p, dmg, f"It smashes into you for a devastating {dmg}!")
    else:
        say(f"{m['name'].title()} sizes you up, embers dripping from his jaws...", "orange")
    nxt = random.choice(["magic", "ranged", "melee"])
    m["jad_next"] = nxt
    print("  " + paint(JAD_CUES[nxt], "byellow"))
    return end_monster_turn(p)


add_boss(
    "tztok-jad",
    {
        "abonus": 0,
        "atktype": ["crush", "magic", "ranged"],
        "att": 160,
        "cb": 702,
        "dstab": 0,
        "dslash": 0,
        "dcrush": 0,
        "dmagic": 0,
        "drange": 0,
        "def": 100,
        "hp": 250,
        "maxhit": 25,
        "str": 160,
        "weak": "ranged",
    },
    [("coins", 5000, 20000, 1.0), ("tokkul", 1000, 3000, 1.0)],
    jad_take_turn,
    intro=frames(
        (JAD_ART, "brown"),
        (JAD_ART, "orange", "bold"),
        (JAD_ART, "bred", "bold"),
        (JAD_ART, "orange", "bold"),
    ),
    death=frames((JAD_ART, "orange"), (JAD_ART, "grey"), (JAD_ART, "grey", "dim")),
    art=JAD_ART,
)
ROOMS.update(
    {
        "fight_caves": dict(
            name="The Fight Caves",
            desc="A scorched arena deep in the volcano. TzHaar-Mej-Jal guards "
            "the entrance, sizing up challengers. Seven waves await the "
            "brave — and TzTok-Jad awaits the foolish. (members)",
            exits={"out": "karamja_volcano"},
            npc="tzhaar",
            fight_caves=True,
            members=True,
        )
    }
)
ROOMS["karamja_volcano"]["exits"]["caves"] = "fight_caves"
ROOMS["karamja_volcano"]["desc"] += " A heat-shimmering tunnel leads to the Fight Caves ('caves')."
REGIONS["fight_caves"] = "Karamja"
NPC_NAMES["tzhaar"] = "TzHaar-Mej-Jal"


def talk_tzhaar(p: Player) -> None:
    wave = p.cave_wave
    if wave:
        say(
            f'TzHaar-Mej-Jal: "You fight good so far, JalYt — wave {wave} of '
            f"{len(CAVE_WAVES)}. Type 'next' when ready. Leave, and you start "
            'over."',
            "orange",
        )
        return
    if p.has("fire cape") or "tztok-jad" in p.bosses:
        say(
            'TzHaar-Mej-Jal: "The JalYt who slew TzTok-Jad! You fight again '
            "any time — 'challenge'.\"",
            "orange",
        )
        return
    say(
        'TzHaar-Mej-Jal: "You want good fight, JalYt? Seven waves of my '
        "kin, no mercy, no leaving. TZ-KIH drinks your prayers. TZ-KEK's "
        "spikes bite back. TOK-XIL shoots true. YT-MEJKOT mends its own "
        "flesh. KET-ZEK burns with sorcery — twice. Survive them all and "
        "face TZTOK-JAD: watch his moves and pray right, or die fast. Beat "
        "him and the FIRE CAPE is yours. Bring food, prayer potions, your "
        "best gear. Type 'challenge' to begin.\"",
        "orange",
    )


QUEST_TALK["tzhaar"] = talk_tzhaar


def _cave_start_wave(p: Player) -> None:
    mon = CAVE_WAVES[p.cave_wave - 1]
    say(f"— Wave {p.cave_wave} of {len(CAVE_WAVES)} —", "byellow", "bold")
    start_combat(p, mon)


@command("challenge")
@extensible
def cmd_challenge(p: Player, _a: str) -> None:
    if p.location != "fight_caves":
        say("There's nothing to challenge here.", "grey")
        return
    if p.cave_wave:
        say(
            f"You're mid-run — wave {p.cave_wave}/{len(CAVE_WAVES)}. Type 'next' to continue.",
            "byellow",
        )
        return
    banner("THE FIGHT CAVES", color="orange", line_color="red")
    say('TzHaar-Mej-Jal: "Seven waves. No mercy. Fight good, JalYt!"', "orange", "bold")
    p.cave_wave = 1
    _cave_start_wave(p)


@command("next", "wave")
@extensible
def cmd_next(p: Player, _a: str) -> None:
    if p.location != "fight_caves" or not p.cave_wave:
        say("Nothing to continue. (In the Fight Caves, 'challenge' starts a run.)", "grey")
        return
    _cave_start_wave(p)


@on_kill.listen()
def _cave_on_kill(p: Player, target: str) -> None:
    """Advance the Fight Caves after each wave kill; crown the champion."""
    wave = p.cave_wave
    if not wave or p.location != "fight_caves" or target != CAVE_WAVES[wave - 1]:
        return
    if wave < len(CAVE_WAVES):
        p.cave_wave += 1
        nxt = CAVE_WAVES[p.cave_wave - 1]
        say(
            f"Wave {wave} cleared! Catch your breath, eat up — then 'next' "
            f"(wave {p.cave_wave}/{len(CAVE_WAVES)}: {nxt}).",
            "byellow",
            "bold",
        )
    else:
        p.cave_wave = 0
        show_art(ART_QUEST, "gold", center=True)
        banner("THE FIGHT CAVES — CONQUERED", color="orange", line_color="red")
        p.add("fire cape")
        log_loot(p, "fire cape", 1, "tztok-jad")
        say(
            'TzHaar-Mej-Jal: "You defeated TzTok-Jad?! Unbelievable, JalYt! '
            'Take this — you have earned it."',
            "orange",
            "bold",
        )
        say("You receive a FIRE CAPE! ('equip fire cape')", "bgreen", "bold")

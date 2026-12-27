"""Hunllef."""

from __future__ import annotations

import random

from onlyrunes.content.art.superbosses import FX_SMASH1, FX_SMASH2, fx
from onlyrunes.core.animation import animate
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    MONSTER_ART,
    MONSTERS,
    Monster,
    add_mob,
)
from onlyrunes.core.term import bar_meter, paint, say
from onlyrunes.systems.combat.formulas import accuracy, player_def_roll
from onlyrunes.systems.combat.status import end_monster_turn

# --- the Crystalline Hunllef (the Gauntlet) ---------------------------------------
HUNLLEF_ART = r"""
        /\_/\ ______ /\_/\
       ( >< )/      \( >< )
        \  /| (^^) |\  /       the CRYSTALLINE HUNLLEF
         \/ |  --  | \/         stalks the Gauntlet!
        /|  '------'  |\
       ' |  |  ||  |  | '
         w  w  ww  w  w
"""
_HUNLLEF_STYLES = {
    "magic": (
        "bblue",
        "the Hunllef's horns crackle — CRYSTAL MAGIC incoming! (protect from magic)",
    ),
    "ranged": ("bgreen", "the Hunllef rears — CRYSTAL SPINES incoming! (protect from missiles)"),
}


def _hunllef_take_turn(p: Player, m: Monster) -> str | None:
    t = m.get("hun_turn", 0)
    m["hun_turn"] = t + 1
    if t % 4 == 0:  # swap attack style every 4 turns
        style = "magic" if (t // 4) % 2 == 0 else "ranged"
        m["hun_style"] = style
        color, cry = _HUNLLEF_STYLES[style]
        say(cry, color, "bold")
    if t % 5 == 4:  # crystal tornadoes sweep the floor
        animate(fx((FX_SMASH1, "bcyan"), (FX_SMASH2, "bwhite", "bold")), delay=0.13, center=True)
        dmg = min(random.randint(4, 12), max(0, p.hp - 1))
        if dmg:
            p.hp -= dmg
            print(
                "  "
                + paint(f"Crystal tornadoes rake you for {dmg} — keep moving!", "bcyan")
                + "  "
                + paint("HP ", "white")
                + bar_meter(max(p.hp, 0), p.max_hp, 18)
            )
        return "died" if p.hp <= 0 else None
    atype = m.get("hun_style", "magic")
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    p_def_roll = player_def_roll(p, atype)
    if random.random() < accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, m["max_hit"])
        if p.prayer_protects(atype):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        print(
            "  "
            + paint(f"The Hunllef strikes for {dmg}.", "bred")
            + "  "
            + paint("HP ", "white")
            + bar_meter(max(p.hp, 0), p.max_hp, 18)
        )
    else:
        print("  " + paint("You weave between the crystal bolts.", "grey"))
    return end_monster_turn(p)


def _hunllef_intro(name: str) -> list[str]:
    return fx(
        (HUNLLEF_ART, "grey", "dim"),
        (HUNLLEF_ART, "bcyan"),
        (HUNLLEF_ART, "bwhite", "bold"),
        (HUNLLEF_ART, "bcyan", "bold"),
    )


def _hunllef_death(name: str) -> list[str]:
    return fx((HUNLLEF_ART, "bred"), (HUNLLEF_ART, "bcyan", "dim"), (HUNLLEF_ART, "grey", "dim"))


add_mob(
    "crystalline hunllef",
    {
        "abonus": 45,
        "atktype": ["magic", "ranged"],
        "att": 240,
        "cb": 674,
        "dstab": 60,
        "dslash": 95,
        "dcrush": 95,
        "dmagic": 95,
        "drange": 95,
        "def": 150,
        "hp": 300,
        "maxhit": 24,
        "str": 200,
        "weak": "stab",
    },
    [
        ("crystal shard", 8, 20, 1.0),
        ("crystal armour seed", 1, 1, 0.08),
        ("enhanced crystal weapon seed", 1, 1, 0.02),
        ("coins", 8000, 24000, 1.0),
        ("grimy ranarr", 2, 6, 0.4),
    ],
    members=True,
)
MONSTERS["crystalline hunllef"]["boss"] = True
MONSTERS["crystalline hunllef"]["rank"] = "boss"
BOSSES.add("crystalline hunllef")
BOSS_TURN["crystalline hunllef"] = _hunllef_take_turn
BOSS_INTRO["crystalline hunllef"] = _hunllef_intro
BOSS_DEATH["crystalline hunllef"] = _hunllef_death
MONSTER_ART["crystalline hunllef"] = HUNLLEF_ART

"""The Crystalline Hunllef, who changes between magic and ranged in the Gauntlet."""

from __future__ import annotations

import random

from onlyrunes.content.art.attacks import FX_SMASH1, FX_SMASH2
from onlyrunes.content.art.hunllef import HUNLLEF_ART
from onlyrunes.content.bosses.common import add_boss, frames, fx
from onlyrunes.core.animation import animate
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import say
from onlyrunes.systems.combat.attacks import every, hurt, in_turn, strike

# --- the Crystalline Hunllef (the Gauntlet) ---------------------------------------
_HUNLLEF_STYLES = {
    "magic": (
        "bblue",
        "the Hunllef's horns crackle — CRYSTAL MAGIC incoming! (protect from magic)",
    ),
    "ranged": ("bgreen", "the Hunllef rears — CRYSTAL SPINES incoming! (protect from missiles)"),
}


def _hunllef_attack(p: Player, m: Monster) -> None:
    strike(p, m, m["hun_style"], "The Hunllef strikes", "You weave between the crystal bolts.")


def _tornadoes(p: Player, m: Monster) -> None:
    animate(fx((FX_SMASH1, "bcyan"), (FX_SMASH2, "bwhite", "bold")), delay=0.13, center=True)
    dmg = min(random.randint(4, 12), max(0, p.hp - 1))
    if dmg:
        hurt(p, dmg, f"Crystal tornadoes rake you for {dmg} — keep moving!", "bcyan")


def _swap_style(p: Player, m: Monster) -> None:
    """Every four turns it changes between magic and arrows."""
    turn = m["turn"] - 1
    if turn % 4 == 0:
        m["hun_style"] = "ranged" if turn % 8 else "magic"
        color, cry = _HUNLLEF_STYLES[m["hun_style"]]
        say(cry, color, "bold")


_hunllef_turn = in_turn(_swap_style, every(5, _tornadoes, _hunllef_attack))


add_boss(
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
    _hunllef_turn,
    intro=frames(
        (HUNLLEF_ART, "grey", "dim"),
        (HUNLLEF_ART, "bcyan"),
        (HUNLLEF_ART, "bwhite", "bold"),
        (HUNLLEF_ART, "bcyan", "bold"),
    ),
    death=frames(
        (HUNLLEF_ART, "bred"), (HUNLLEF_ART, "bcyan", "dim"), (HUNLLEF_ART, "grey", "dim")
    ),
    art=HUNLLEF_ART,
)

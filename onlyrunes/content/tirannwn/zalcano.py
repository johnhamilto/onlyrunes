"""Zalcano, who can only be hurt with a pickaxe."""

from __future__ import annotations

from onlyrunes.content.art.zalcano import ZALCANO_ART
from onlyrunes.content.bosses.common import add_boss, bursts, frames
from onlyrunes.content.bosses.effects import fx_slag, fx_smash
from onlyrunes.systems.combat.attacks import Attack, moveset

# --- Zalcano (the skilling boss — pickaxes only) -----------------------------------


ZALCANO_ATTACKS = [
    Attack(
        label="a hail of molten stone",
        verb="hurls",
        color=("orange", "bold"),
        frames=fx_slag,
        mult=1.0,
        weight=3,
        style="ranged",
        effect=bursts(0.35, 2, 7, "Falling rubble batters you for {} more!", "brown"),
    ),
    Attack(
        label="a shockwave through the floor",
        verb="slams",
        color=("brown", "bold"),
        frames=fx_smash,
        mult=0.9,
        weight=2,
        style="crush",
    ),
]


add_boss(
    "zalcano",
    {
        "abonus": 35,
        "atktype": ["ranged", "crush"],
        "att": 180,
        "cb": 336,
        "dstab": 100,
        "dslash": 100,
        "dcrush": 40,
        "dmagic": 100,
        "drange": 100,
        "def": 140,
        "hp": 300,
        "maxhit": 18,
        "str": 160,
        "weak": "crush",
    },
    [
        ("crystal shard", 4, 10, 1.0),
        ("gold ore", 3, 10, 0.7),
        ("uncut ruby", 1, 3, 0.4),
        ("adamant bar", 1, 3, 0.4),
        ("coins", 5000, 16000, 1.0),
        ("crystal armour seed", 1, 1, 0.04),
    ],
    moveset(ZALCANO_ATTACKS),
    intro=frames(
        (ZALCANO_ART, "grey", "dim"), (ZALCANO_ART, "brown"), (ZALCANO_ART, "orange", "bold")
    ),
    death=frames((ZALCANO_ART, "orange"), (ZALCANO_ART, "grey", "dim")),
    art=ZALCANO_ART,
    pick_only=True,
)

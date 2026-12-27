"""Vorkath: dragonfire, ice, acid, and a spawn that puts out your prayers."""

from __future__ import annotations

import random

from onlyrunes.content.art.attacks import FX_BILLOW1, FX_BILLOW2
from onlyrunes.content.art.vorkath import VORKATH_ART
from onlyrunes.content.bosses.common import add_boss, frames, freezes, fx, hurt, poisons
from onlyrunes.content.bosses.effects import fx_bolt_blue, fx_hellfire, fx_jaws, fx_miasma
from onlyrunes.core.animation import animate
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import say
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.status import end_monster_turn

# --- VORKATH  (the undead dragon of Ungael) ----------------------------------


VORKATH_ATTACKS = [
    {
        "label": "a gout of undead dragonfire",
        "verb": "breathes",
        "color": ("orange", "bold"),
        "builder": fx_hellfire,
        "mult": 1.1,
        "w": 3,
        "atype": "magic",
        "dragonfire": True,
    },
    {
        "label": "a lash of frostbreath",
        "verb": "exhales",
        "color": ("bcyan", "bold"),
        "builder": fx_bolt_blue,
        "mult": 0.9,
        "w": 2,
        "atype": "magic",
        "effect": freezes(
            0.5, "Vorkath's frostbreath freezes you solid — your next action fails!", "bcyan"
        ),
    },
    {
        "label": "a spray of acid",
        "verb": "vomits",
        "color": ("green", "bold"),
        "builder": fx_miasma,
        "mult": 0.9,
        "w": 2,
        "atype": "ranged",
        "effect": poisons(0.5, 4, "Acid spatters over you — VENOM courses in!", over=4),
    },
    {
        "label": "a raking bite",
        "verb": "snaps with",
        "color": ("bred", "bold"),
        "builder": fx_jaws,
        "mult": 1.0,
        "w": 2,
        "atype": "stab",
    },
]


def _vorkath_take_turn(p: Player, m: Monster) -> str | None:
    t = m.get("vork_turn", 0)
    m["vork_turn"] = t + 1
    # every seventh turn a ZOMBIFIED SPAWN erupts and snuffs your prayers
    if t and t % 7 == 6:
        animate(
            fx((FX_BILLOW1, "bmagenta"), (FX_BILLOW2, "green", "bold")), delay=0.13, center=True
        )
        say(
            "Vorkath spits a ZOMBIFIED SPAWN — it shrieks, and your prayers "
            "gutter out! (kill it fast — keep attacking)",
            "bmagenta",
            "bold",
        )
        if p.active_prayers or p.prayer_points > 0:
            p.prayer_points = 0
            p.active_prayers = []
        dmg = min(random.randint(4, 11), max(0, p.hp - 1))
        if dmg:
            hurt(p, dmg, f"The spawn savages you for {dmg} before you cut it down.")
        return end_monster_turn(p)
    return boss_take_turn(p, m, VORKATH_ATTACKS)


add_boss(
    "vorkath",
    {
        "abonus": 50,
        "atktype": ["magic", "ranged", "stab"],
        "att": 280,
        "cb": 732,
        "dstab": 130,
        "dslash": 130,
        "dcrush": 125,
        "dmagic": 110,
        "drange": 125,
        "def": 214,
        "hp": 360,
        "maxhit": 30,
        "str": 250,
        "weak": "stab",
    },
    [
        ("superior dragon bones", 1, 2, 1.0),
        ("dragon bolts", 20, 50, 0.6),
        ("coins", 12000, 40000, 1.0),
        ("vorkath's head", 1, 1, 0.03),
        ("draconic visage", 1, 1, 0.03),
        ("dragon hunter crossbow", 1, 1, 0.02),
        ("jar of decay", 1, 1, 0.01),
        ("grimy ranarr", 3, 8, 0.4),
    ],
    _vorkath_take_turn,
    intro=frames(
        (VORKATH_ART, "grey", "dim"),
        (VORKATH_ART, "green"),
        (VORKATH_ART, "bcyan", "bold"),
        (VORKATH_ART, "bred", "bold"),
    ),
    death=frames(
        (VORKATH_ART, "bred"), (VORKATH_ART, "green", "dim"), (VORKATH_ART, "grey", "dim")
    ),
    art=VORKATH_ART,
    dragon=True,
)

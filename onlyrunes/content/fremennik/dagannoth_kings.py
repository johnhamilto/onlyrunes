"""The Dagannoth Kings: Rex, Prime and Supreme. While you fight one, the others may strike."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.content.art.dagannoth_kings import DK_ART
from onlyrunes.content.bosses.common import Turn, add_boss, frames
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import paint
from onlyrunes.systems.combat.bosses import boss_take_turn

# --- the three Kings ----------------------------------------------------------
_DK_TINT = {"dagannoth rex": "bred", "dagannoth prime": "bcyan", "dagannoth supreme": "bgreen"}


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


def _ambush(p: Player, m: Monster) -> None:
    """One of the other two Kings may strike first."""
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


def _king_turn(attacks: list[dict[str, Any]]) -> Turn:
    def turn(p: Player, m: Monster) -> str | None:
        _ambush(p, m)
        return "died" if p.hp <= 0 else boss_take_turn(p, m, attacks)

    return turn


REX_ATTACKS = [
    {
        "label": "jaws like a ship's ram",
        "verb": "lunges with",
        "color": ("bred", "bold"),
        "builder": frames((DK_ART, "bred", "bold")),
        "mult": 1.2,
        "w": 3,
        "atype": "stab",
    },
    {
        "label": "a tail-sweep that shakes the cavern",
        "verb": "spins into",
        "color": ("orange",),
        "builder": frames((DK_ART, "orange")),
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
        "builder": frames((DK_ART, "bcyan", "bold")),
        "mult": 1.2,
        "w": 3,
        "atype": "magic",
    },
    {
        "label": "a scalding geyser",
        "verb": "summons",
        "color": ("bblue",),
        "builder": frames((DK_ART, "bblue")),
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
        "builder": frames((DK_ART, "bgreen", "bold")),
        "mult": 1.2,
        "w": 3,
        "atype": "ranged",
    },
    {
        "label": "a darting peck",
        "verb": "snaps out",
        "color": ("green",),
        "builder": frames((DK_ART, "green")),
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
    _color = _DK_TINT[_k]
    add_boss(
        _k,
        _st,
        _drops,
        _king_turn(_atk),
        intro=frames((DK_ART, "grey"), (DK_ART, _color, "bold")),
        death=frames((DK_ART, _color), (DK_ART, "grey", "dim")),
        art=DK_ART,
    )

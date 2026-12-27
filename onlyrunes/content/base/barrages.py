"""Burst and barrage spells, soul runes and the Soul Altar."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.content.desert.desert_treasure import anc_blood, anc_ice, anc_shadow, anc_smoke
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, REGIONS, ROOMS, RUNECRAFT, SPELLS, Monster, add_item

# Old School's levels, damage and runes. There they hit an area; fights here have
# one target, so they are simply the strongest ancient spells.
add_item("soul rune", 500, members=True)
RUNECRAFT["soul rune"] = (90, 29.7)
ROOMS["soul_altar"] = dict(
    name="Soul Altar",
    desc="A cellar below Port Phasmatys where the ghosts will not go. The altar is "
    "warm. ('craftrune' with rune essence)",
    exits={"up": "port_phasmatys"},
    altar="soul",
    members=True,
)
ROOMS["port_phasmatys"]["exits"]["cellar"] = "soul_altar"
ROOMS["port_phasmatys"]["desc"] += " A cellar door stands open ('cellar')."
REGIONS["soul_altar"] = "Morytania"
for _m, _lo, _hi, _c in (
    ("the nightmare", 10, 30, 0.5),
    ("vet'ion", 5, 20, 0.4),
    ("nex", 10, 40, 0.8),
    ("aberrant spectre", 1, 3, 0.1),
):
    MONSTERS[_m]["drops"].append(("soul rune", _lo, _hi, _c))


def _twice(effect: Callable[..., Any]) -> Callable[..., Any]:
    """A barrage's effect lands twice as hard as a blitz's."""

    def both(p: Player, m: Monster, dmg: Any) -> None:
        effect(p, m, dmg)
        effect(p, m, dmg)

    return both


def _add_barrages() -> None:
    for name, lvl, top, xp, effect, runes in (
        ("smoke burst", 62, 17, 36, anc_smoke, {"air": 2, "fire": 2, "chaos": 4, "death": 2}),
        ("shadow burst", 64, 18, 37, anc_shadow, {"air": 1, "chaos": 4, "death": 2, "soul": 2}),
        ("blood burst", 68, 21, 39, anc_blood, {"blood": 2, "chaos": 4, "death": 2}),
        ("ice burst", 70, 22, 40, anc_ice, {"water": 4, "chaos": 4, "death": 2}),
        (
            "smoke barrage",
            86,
            27,
            48,
            _twice(anc_smoke),
            {"air": 4, "fire": 4, "blood": 2, "death": 4},
        ),
        (
            "shadow barrage",
            88,
            28,
            49,
            _twice(anc_shadow),
            {"air": 4, "blood": 2, "death": 4, "soul": 3},
        ),
        ("blood barrage", 92, 29, 51, anc_blood, {"blood": 4, "death": 4, "soul": 1}),
        ("ice barrage", 94, 30, 52, anc_ice, {"water": 6, "blood": 2, "death": 4}),
    ):
        SPELLS[name] = {
            "type": "combat",
            "max": top,
            "lvl": lvl,
            "xp": xp,
            "book": "ancient",
            "effect": effect,
            "runes": {f"{r} rune": q for r, q in runes.items()},
        }


_add_barrages()


#: what a hit of each kind does besides its damage, and what a barrage does
_EFFECTS = {
    "smoke": ("does 1 to 4 more damage", "does 1 to 4 more damage, twice"),
    "shadow": ("lowers its attack by 3", "lowers its attack by 6"),
    "blood": ("heals you a quarter of the damage", "heals you half of the damage"),
    "ice": (
        "freezes it for a turn, or half the time if it is a boss",
        "freezes it for a turn, or three times in four if it is a boss",
    ),
}


def _note_effects() -> None:
    for name, spell in SPELLS.items():
        kind = name.split()[0]
        if spell.get("book") == "ancient" and kind in _EFFECTS:
            twice = spell["effect"].__name__ == "both"
            spell["note"] = "a hit " + _EFFECTS[kind][twice]


_note_effects()

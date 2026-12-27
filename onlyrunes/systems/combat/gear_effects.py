"""The set effects of the Barrows brothers' equipment."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import paint

BARROWS_SET_NOTES = {
    "dharok": "SET (weapon+body): your max hit climbs as YOUR hp falls — "
    "up to double at death's door",
    "ahrim": "SET (weapon+body): magic hits may sap the monster's strength",
    "karil": "SET (weapon+body): ranged hits may corrode the monster's defence",
    "guthan": "SET (weapon+body): a quarter of your hits siphon life, healing you",
    "torag": "SET (weapon+body): hits may leave the monster reeling, losing its turn",
    "verac": "SET (weapon+body): a quarter of your misses strike true anyway",
}


def barrows_set(p: Player) -> str | None:
    """The brother whose weapon AND body you wear (else None)."""
    w = p.equipment.get("weapon") or ""
    b = p.equipment.get("body") or ""
    for bro in ("dharok", "ahrim", "karil", "guthan", "torag", "verac"):
        if w.startswith(bro) and b.startswith(bro):
            return bro
    return None


def barrows_set_proc(p: Player, m: Monster, bro: str, kind: str, dmg: int) -> None:
    """On-hit set effects (dharok & verac are handled in the hit roll)."""
    if bro == "guthan" and random.random() < 0.25 and p.hp < p.max_hp:
        heal = max(1, dmg // 2)
        p.hp = max(p.hp, min(p.max_hp, p.hp + heal))
        print("  " + paint(f"Guthan's spear siphons life (+{heal} hp).", "lime"))
    elif bro == "ahrim" and kind == "magic" and random.random() < 0.25:
        m["attack"] = max(1, m["attack"] - 5)
        print("  " + paint("Ahrim's blight saps its strength!", "bblue"))
    elif bro == "karil" and kind == "ranged" and random.random() < 0.25:
        m["defence"] = max(1, m["defence"] - 5)
        print("  " + paint("Karil's taint corrodes its defence!", "bblue"))
    elif bro == "torag" and random.random() < 0.15:
        m["stunned"] = True
        print("  " + paint("Torag's hammers leave it reeling!", "teal"))

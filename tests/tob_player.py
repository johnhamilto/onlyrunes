"""Plays the Theatre of Blood's fights as a player who reads the signs would."""

from __future__ import annotations

from helpers import send_flat

from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster

WEAPONS = {"melee": "scythe of vitur", "ranged": "toxic blowpipe", "magic": "trident of the swamp"}


def answer(p: Player, m: Monster) -> str:
    """The right command for this turn."""
    if m.get("tell"):
        return next(iter(m["tell"]["safe"])) or "attack"
    if (
        m["name"] == "nylocas vasilias"
        and not m.get("ward")
        and p.style != (m.get("hue") or p.style)
    ):
        return "wait"
    if m["name"] == "verzik vitur" and m.get("act", 1) == 1 and not m.get("dawn"):
        return "dawnbringer" if m.get("always") else "attack"
    return "attack"


def fight(p: Player, boss: str, wise: bool = True, immortal: bool = True) -> tuple[set[str], str]:
    """Fight it to the end. Returns the signs it showed and all it said."""
    said = send_flat(p, "fight " + boss)[0]
    signs: set[str] = set()
    for _ in range(600):
        m = p.combat
        if not m:
            break
        if immortal:
            p.hp, p.prayer_points = p.max_hp, 99
        if m.get("tell"):
            signs.add(m["tell"]["ask"].split(":")[0][:14])
        said += send_flat(p, answer(p, m) if wise else "attack")[0]
    return signs, said

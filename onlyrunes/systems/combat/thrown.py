"""Chinchompas: thrown, used up, and their blast also hurts the next monster in line."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.gear import equip_stats
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import paint
from onlyrunes.systems.combat.player_turn import resolve_player_hit


def _waiting(p: Player, m: Monster) -> int:
    """The damage that earlier blasts did to monsters of this kind here."""
    name, room, damage = p.blast
    return damage if (name, room) == (m["name"], p.location) else 0


def _arrives_hurt(p: Player, m: Monster) -> None:
    """A monster that stood in the blast begins with that damage."""
    m["met"] = True
    damage = _waiting(p, m)
    if not damage or m.get("boss"):
        return
    taken = min(damage, m["cur"] - 1)
    m["cur"] -= taken
    p.blast = (m["name"], p.location, damage - taken)
    if taken:
        print("  " + paint(f"It was caught in the last blast: {taken} damage.", "orange"))


@resolve_player_hit.around
def _blast(
    inner: Callable[..., str | None],
    p: Player,
    m: Monster,
    acc_mult: float = 1.0,
    dmg_mult: float = 1.0,
) -> str | None:
    if not m.get("met"):
        _arrives_hurt(p, m)
    share = equip_stats(p.equipment.get("weapon")).get("thrown") if p.style == "ranged" else None
    before = m["cur"]
    result = inner(p, m, acc_mult, dmg_mult)
    if share and not m.get("boss") and m["cur"] < before:
        over = max(0, -m["cur"])
        more = int((before - max(0, m["cur"])) * share) + over
        p.blast = (m["name"], p.location, _waiting(p, m) + more)
    return result

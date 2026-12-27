"""Poison, prayer drain and the other effects that last from turn to turn."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.term import bar_meter, paint
from onlyrunes.systems.character.consumables import potion_on


def shake_off(p: Player) -> None:
    """What an enemy did to you ends with its fight."""
    p.poison = 0
    p.frozen = False
    p.stat_drain = {}


def clear_status(p: Player) -> None:
    """Everything that lasts only for a fight, your own boosts included."""
    shake_off(p)
    p.stat_boost = {}


def drain_prayer(p: Player) -> None:
    """Prayers cost points every turn, and go out when none are left."""
    if not p.active_prayers:
        return
    p.prayer_points -= p.prayer_drain()
    if p.prayer_points <= 0:
        p.prayer_points = 0
        p.active_prayers = []
        print("  " + paint("Your prayers flicker out (no prayer points).", "bmagenta"))


def tick_poison(p: Player) -> None:
    """Apply one tick of poison at the start of the player's turn."""
    if potion_on(p, "poison"):
        p.poison = 0
    if p.poison <= 0:
        return
    if p.equipment.get("head") == "serpentine helm":
        p.poison = 0
        print("  " + paint("Your serpentine helm drinks the venom harmlessly.", "green"))
        return
    dmg = 3
    p.poison -= 1
    p.hp -= dmg
    print(
        "  "
        + paint(f"Poison courses through you for {dmg}.", "bgreen")
        + "  "
        + paint("HP ", "white")
        + bar_meter(max(p.hp, 0), p.max_hp, 18)
    )

"""Consumables."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.term import paint


# --- eating, magic utility ------------------------------------------------
@extensible
def foods_carried(p: Player) -> list[str]:
    """Every food in the pack, the one that heals most first."""
    return sorted(
        (i for i in p.inventory if "heal" in ITEMS.get(i, {})), key=lambda i: -ITEMS[i]["heal"]
    )


def eat_up(p: Player) -> None:
    """Between actions: eat from the pack until well again."""
    ate = {}
    while p.hp < p.max_hp * 0.7:
        food = next(iter(foods_carried(p)), None)
        if not food:
            break
        swallow(p, food)
        ate[food] = ate.get(food, 0) + 1
    if ate:
        menu = ", ".join(f"{n}x {f}" for f, n in ate.items())
        print("  " + paint(f"(You pause to eat {menu} — hp {p.hp}/{p.max_hp}.)", "lime"))


BREW_HEAL = 32
POTION_KILLS = 5  # how long antifire and poison immunity last


def heal_top(p: Player, food: str) -> int:
    """How far this food can heal: a brew or an anglerfish goes past the
    maximum."""
    return p.max_hp + (
        p.max_hp * 15 // 100 + 2 if food == "saradomin brew" else 22 if food == "anglerfish" else 0
    )


def swallow(p: Player, food: str) -> None:
    """Eat one, by hand or by reflex."""
    p.take(food)
    p.hp = max(p.hp, min(heal_top(p, food), p.hp + ITEMS[food]["heal"]))
    if food == "saradomin brew":
        p.stat_boost["defence"] = max(
            p.stat_boost.get("defence", 0), p.base_lvl("defence") // 5 + 2
        )


def potion_on(p: Player, kind: str) -> bool:
    return p.potion_kills.get(kind, 0) > 0


def potions_wear_off(p: Player) -> None:
    """Called once per kill."""
    left = p.potion_kills
    if left:
        p.potion_kills = {k: n - 1 for k, n in left.items() if n > 1}

"""Slayer unlocks for auto-fights, and which bosses may be auto-fought."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player

BOSS_AUTO_KILLS = 10  # kills of one boss that unlock auto-fighting it


def boss_kills(p: Player, name: str) -> int:
    return p.kill_log.get(name, 0)


# Bought once with slayer points ('slayerbuy') and kept in the save as
# p.unlocks. 'auto' lists them and switches the helpers on and off.
SLAYER_UNLOCKS = {
    "auto boss": (60, f"auto-fight any boss you have beaten {BOSS_AUTO_KILLS} times"),
    "auto prayer": (60, "auto-fights use the right protection prayer"),
    "slayer ring": (75, "'task go' teleports to your task, 'task new' gets one from anywhere"),
    "auto gear": (40, "swaps in carried gear that suits the monster"),
    "auto potions": (
        30,
        "auto-fights drink the boosts, prayer potions, restores, antifire and antipoison you "
        "carry. In your own fights you drink for prayer when a quarter is left",
    ),
}
AUTO_BOSS_DRAIN = 2  # prayers drain this much faster in auto boss fights


def has_unlock(p: Player, unlock: str) -> bool:
    return unlock in p.unlocks


def auto_on(p: Player, unlock: str) -> bool:
    """Bought, and not switched off."""
    return has_unlock(p, unlock) and unlock not in p.auto_off


@extensible
def boss_auto_block(p: Player, boss: str) -> str | None:
    """Why this boss cannot be auto-fought yet, or None."""
    kc = boss_kills(p, boss)
    if kc < BOSS_AUTO_KILLS:
        return (
            f"it can't be auto-fought until you have beaten it "
            f"{BOSS_AUTO_KILLS} times ({kc}/{BOSS_AUTO_KILLS})"
        )
    if not has_unlock(p, "auto boss"):
        return (
            "it can't be auto-fought without the AUTO BOSS unlock "
            f"({SLAYER_UNLOCKS['auto boss'][0]} slayer points, from "
            "Vannaka in Edgeville)"
        )
    return None

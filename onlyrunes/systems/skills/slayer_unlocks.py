"""The unlocks bought with slayer points, and the switches for auto-fight care."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.boss_access import (
    AUTO_BOSS_DRAIN,
    SLAYER_UNLOCKS,
    auto_on,
    has_unlock,
)
from onlyrunes.systems.skills.slayer import SLAYER_REWARDS, cmd_slayerbuy

AUTO_TOGGLES = {"prayer": "auto prayer", "potions": "auto potions", "gear": "auto gear"}
AUTO_RESTORE_AT = 10  # levels drained before an auto-fight spends a restore


@command("auto")
def cmd_auto(p: Player, arg: str) -> bool | None:
    """'auto' lists the auto-fight unlocks; 'auto prayer off' switches one."""
    parts = arg.lower().split()
    if parts:
        name = next((k for k in AUTO_TOGGLES if k.startswith(parts[0].rstrip("s"))), None)
        if not name or parts[1:] not in ([], ["on"], ["off"]):
            say(
                "'auto prayer off', 'auto potions on', 'auto gear off'... 'auto' alone lists them.",
                "grey",
            )
            return False
        unlock = AUTO_TOGGLES[name]
        if not has_unlock(p, unlock):
            say(
                f"You need the {unlock} unlock first "
                f"({SLAYER_UNLOCKS[unlock][0]} slayer points, from Vannaka in "
                "Edgeville).",
                "byellow",
            )
            return False
        off = [u for u in p.auto_off if u != unlock]
        on = parts[1] == "on" if parts[1:] else not auto_on(p, unlock)
        p.auto_off = off if on else off + [unlock]
        say(f"{unlock.capitalize()} is {'ON' if on else 'OFF'}.", "bcyan")
        return None
    banner("Slayer unlocks", color="teal", line_color="teal")
    print("  " + paint(f"Your points: {p.slayer_points}", "white"))
    for name, (cost, desc) in SLAYER_UNLOCKS.items():
        state = f"{cost} pts" if not has_unlock(p, name) else "on" if auto_on(p, name) else "off"
        print(
            f"  {name:13} "
            + paint(f"{state:>6}", "bgreen" if state == "on" else "teal")
            + "  "
            + paint(desc, "grey")
        )
    say(
        "  Buy them from Vannaka in Edgeville: 'slayerbuy <name>'. Switch one "
        "with 'auto prayer off'.",
        "grey",
    )
    say(f"  Prayers drain {AUTO_BOSS_DRAIN}x as fast when auto-fighting bosses.", "grey")
    return None


@cmd_slayerbuy.around
def _buy_unlock(inner: Callable[[Player, str], bool | None], p: Player, arg: str) -> bool | None:
    want = arg.strip().lower()
    hits = [want] if want in SLAYER_REWARDS else [n for n in SLAYER_REWARDS if want and want in n]
    if len(hits) > 1 and p.location == "edgeville":
        say("Which one? " + ", ".join(hits), "grey")
        return False
    if not hits or hits[0] not in SLAYER_UNLOCKS or p.location != "edgeville" or not p.members:
        return inner(p, hits[0] if hits else arg)
    name = hits[0]
    if has_unlock(p, name):
        say(f"You already have the {name} unlock.", "grey")
        return False
    cost = SLAYER_UNLOCKS[name][0]
    if p.slayer_points < cost:
        say(
            f"You need {cost} slayer points ({p.slayer_points} held). Complete tasks to earn more.",
            "byellow",
        )
        return False
    p.slayer_points -= cost
    p.unlocks = list(p.unlocks) + [name]
    say(f"UNLOCKED: {name.upper()} — {SLAYER_UNLOCKS[name][1]}.", "teal", "bold")
    say(f"  {p.slayer_points} points left. 'auto' lists your unlocks.", "grey")
    return None

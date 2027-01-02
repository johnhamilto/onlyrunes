"""Firemaking: lighting logs to cook on, and bonfires that raise your hitpoints."""

from __future__ import annotations

import math

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, cape_perk, house_perk
from onlyrunes.core.tables import FIRE_LEVELS, ITEMS, command
from onlyrunes.core.term import paint, say


@command("light", "firemake", repeats=("light",))
@extensible
def cmd_light(p: Player, arg: str) -> bool | None:
    if not p.find_tool("tinderbox"):
        say("You need a tinderbox.")
        return None
    logs = arg.strip().lower() or "logs"
    if logs not in ITEMS or "log_fm_xp" not in ITEMS[logs]:
        say("You can't light that.")
        return None
    if not p.has(logs):
        say(f"You have no {logs}.")
        return None
    if p.lvl("firemaking") < FIRE_LEVELS.get(logs, 1):
        say(f"You need firemaking level {FIRE_LEVELS[logs]} to light {logs}.", "byellow")
        return None
    p.take(logs)
    p.fire = {"room": p.location, "left": 25}
    say(
        f"You light the {logs}. A fire crackles to life — you can 'cook' "
        "over it here while it burns."
    )
    p.gain_xp("firemaking", ITEMS[logs]["log_fm_xp"] * fire_xp(p))
    return True


PYROMANCER = {"hood": "head", "garb": "body", "robe": "legs", "boots": "boots"}


def fire_xp(p: Player) -> float:
    """What the pyromancers' clothes and a fire pit do to the XP of a fire."""
    whole = all(p.equipment.get(slot) == f"pyromancer {s}" for s, slot in PYROMANCER.items())
    return (1.25 if house_perk(p, "fire pit") else 1) * (1.025 if whole else 1)


# --- bonfires --------------------------------------------------------------------
# RuneScape's formula: half your Firemaking level, in tenths of a percent, up to
# 5.6% more hitpoints. The logs decide how many kills it lasts.
BONFIRE_LOGS = 5
BONFIRE_KILLS = {
    "logs": 5,
    "oak logs": 10,
    "willow logs": 15,
    "teak logs": 20,
    "maple logs": 30,
    "mahogany logs": 35,
    "yew logs": 45,
    "magic logs": 60,
}


def _bonfire_hp(p: Player) -> int:
    return max(
        1,
        math.ceil(
            p.base_lvl("hitpoints") * min(5.6, math.ceil((p.lvl("firemaking") + 1) / 2) / 10) / 100
        ),
    )


@command("bonfire")
def cmd_bonfire(p: Player, arg: str) -> bool | None:
    fire = p.bonfire
    logs = arg.strip().lower()
    if not logs:
        if fire:
            say(
                f"Warmed by a bonfire: +{fire['hp']} maximum hitpoints for {fire['left']} "
                "more kills.",
                "orange",
            )
        say(
            f"'bonfire <logs>' burns {BONFIRE_LOGS} logs for +{_bonfire_hp(p)} maximum "
            "hitpoints. How many kills it lasts: "
            + ", ".join(f"{i} {n}" for i, n in BONFIRE_KILLS.items())
            + ".",
            "grey",
        )
        return None
    if logs not in BONFIRE_KILLS:
        logs = next((i for i in BONFIRE_KILLS if i.startswith(logs)), logs)
    if logs not in BONFIRE_KILLS:
        say("You can't make a bonfire of that.")
        return None
    if not p.find_tool("tinderbox"):
        say("You need a tinderbox.")
        return None
    if p.lvl("firemaking") < FIRE_LEVELS.get(logs, 1):
        say(f"You need firemaking level {FIRE_LEVELS[logs]} to light {logs}.", "byellow")
        return None
    if not p.take(logs, BONFIRE_LOGS):
        say(f"A bonfire takes {BONFIRE_LOGS} {logs}. You have {p.count(logs)}.", "byellow")
        return None
    p.bonfire = None
    more = _bonfire_hp(p)
    p.bonfire = {"hp": more, "left": _bonfire_kills(p, logs)}
    p.hp = min(p.max_hp, p.hp + more)
    p.fire = {"room": p.location, "left": 25}
    say(
        f"The bonfire warms you through: +{more} maximum hitpoints for {p.bonfire['left']} kills.",
        "orange",
        "bold",
    )
    p.gain_xp("firemaking", BONFIRE_LOGS * ITEMS[logs]["log_fm_xp"] * fire_xp(p))
    return True


def _bonfire_kills(p: Player, logs: str) -> int:
    return int(BONFIRE_KILLS[logs] * (1.5 if cape_perk(p, "firemaking") else 1))


def bonfire_burns(p: Player) -> None:
    """Called once per kill."""
    fire = p.bonfire
    if fire:
        fire["left"] -= 1
        if fire["left"] <= 0:
            p.bonfire = None
            p.hp = min(p.hp, p.max_hp)
            print("  " + paint("The warmth of the bonfire is gone.", "grey"))

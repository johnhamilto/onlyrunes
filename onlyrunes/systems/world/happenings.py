"""What can happen as you enter a room: an ambush, or a line about the region."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, REGIONS, ROOMS
from onlyrunes.core.term import say
from onlyrunes.systems.combat.fight import start_combat
from onlyrunes.systems.quests.spawns import room_monsters


def maybe_ambush(p: Player) -> None:
    """Entering hostile ground can start a fight on THEIR terms. Strong
    adventurers get left alone (double a monster's level and it ignores
    you), and bosses never lurk."""
    r = ROOMS[p.location]
    if not r.get("hostile") or p.combat is not None:
        return
    if p.auto is not None:
        return
    cb = p.combat_level()
    lurkers = [
        m
        for m in room_monsters(p)
        if not MONSTERS[m].get("boss")
        and (MONSTERS[m].get("level") or 1) * 2 >= cb
        and p.lvl("slayer") >= MONSTERS[m].get("slayer_req", 0)
    ]
    if not lurkers or random.random() > 0.30:
        return
    m = random.choice(lurkers)
    say(f"\u26a0 Ambush! A {m} lunges at you from the shadows!", "bred", "bold")
    start_combat(p, m)


# --- ambient flavour on the road --------------------------------------------------
REGION_AMBIENT = {
    "Wilderness": [
        "A cold wind drags ash across the wastes.",
        "Somewhere out in the grey, something howls.",
        "Old bones crunch underfoot.",
    ],
    "Morytania": [
        "The mist thickens, and the light gives up early here.",
        "Something watches from between the trees. It does not blink.",
        "A church bell tolls, far off and wrong.",
    ],
    "Karamja": [
        "Parrots shriek somewhere in the green.",
        "The volcano grumbles in its sleep.",
        "The air is thick enough to drink.",
    ],
    "AlKharid": ["Heat shimmers off the dunes.", "Sand hisses across the road."],
    "Kandarin": ["Bees drone through the long grass.", "A cart rattles by on the King's road."],
}


def ambient(p: Player) -> None:
    lines = REGION_AMBIENT.get(REGIONS.get(p.location, ""))
    if lines and random.random() < 0.22:
        say(random.choice(lines), "grey")

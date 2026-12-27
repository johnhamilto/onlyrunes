"""Bird's nests: a rare find while chopping trees, and a steady one from the bird table."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player, has_upgrade
from onlyrunes.core.tables import command
from onlyrunes.core.term import paint, say
from onlyrunes.systems.house.upgrades import NEST_ACTIONS, NEST_CAP, need_home

# --- bird's nests (woodcutting's little jackpot) --------------------------------
NEST_LOOT: list[tuple[str, float]] = [
    ("potato seed", 18),
    ("onion seed", 14),
    ("cabbage seed", 12),
    ("guam seed", 12),
    ("marrentill seed", 8),
    ("tarromin seed", 6),
    ("sweetcorn seed", 5),
    ("gold ring", 10),
    ("sapphire ring", 6),
    ("emerald ring", 4),
    ("ranarr seed", 3),
    ("watermelon seed", 2),
]


def birds_nest(p: Player) -> None:
    prize = random.choices([i for i, _ in NEST_LOOT], weights=[w for _, w in NEST_LOOT])[0]
    p.add(prize)
    p.add("bird's nest")
    print(
        "  "
        + paint(
            f"\u2726 A bird's nest tumbles from the branches \u2014 inside: {prize}!",
            "gold",
            "bold",
        )
    )


# --- bird table, pantry, pool, servant ----------------------------------------
def nests_ready(p: Player) -> int:
    if not has_upgrade(p, "bird table"):
        return 0
    since: int = p.actions - p.home.nests_at
    return min(NEST_CAP, since // NEST_ACTIONS)


@command("nests")
def cmd_nests(p: Player, _a: str) -> None:
    if need_home(p, "bird table"):
        return
    n = nests_ready(p)
    if not n:
        left = NEST_ACTIONS - (p.actions - p.home.nests_at)
        say(f"No nests yet. The next is about {left} actions away.", "grey")
        return
    p.home.nests_at = p.actions
    for _ in range(n):
        birds_nest(p)

"""Bird houses on Fossil Island: four of them, which fill while you do something else."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import an, say
from onlyrunes.systems.skills.hunter import hunter_gate
from onlyrunes.systems.skills.nests import birds_nest

BIRDHOUSE_ROOM = "fossil_island"
SPOTS = 4
FILLS_IN = 150  # actions
#: logs -> (Crafting level, Crafting XP, Hunter level, Hunter XP, nests for certain)
BIRD_HOUSES: dict[str, tuple[int, int, int, int, int]] = {
    "logs": (5, 15, 5, 112, 1),
    "oak logs": (15, 20, 14, 168, 1),
    "willow logs": (25, 25, 24, 224, 1),
    "teak logs": (35, 30, 34, 280, 1),
    "maple logs": (45, 35, 44, 369, 1),
    "mahogany logs": (50, 40, 49, 480, 2),
    "yew logs": (60, 45, 59, 612, 2),
    "magic logs": (75, 50, 74, 969, 2),
    "redwood logs": (90, 55, 89, 1200, 3),
}


def house_name(logs: str) -> str:
    return f"{logs.removesuffix('logs').strip()} bird house".strip()


def house_left(p: Player, house: dict[str, int]) -> int:
    """Actions until it is full."""
    return max(0, FILLS_IN - (p.actions - house["at"]))


def can_build(p: Player, logs: str) -> bool:
    crafting, _cxp, hunter, _xp, _nests = BIRD_HOUSES[logs]
    return p.lvl("crafting") >= crafting and p.lvl("hunter") >= hunter


def _show(p: Player) -> None:
    for house in p.birdhouses:
        left = house_left(p, house)
        say(f"  {house_name(house['logs'])}: " + (f"full in ~{left} actions" if left else "full"))
    empty = SPOTS - len(p.birdhouses)
    if empty:
        can = [logs for logs in BIRD_HOUSES if can_build(p, logs)]
        say(
            f"{empty} of {SPOTS} spots empty. 'birdhouse <logs>' builds one from a log: "
            + (", ".join(can) or "Hunter 5 and Crafting 5 to begin")
            + ".",
            "grey",
        )


@command("birdhouse", "birdhouses", repeats=("birdhouse",))
def cmd_birdhouse(p: Player, arg: str) -> bool | None:
    """Empty the full ones, or put up one of these logs."""
    if not hunter_gate(p):
        return None
    full = [house for house in p.birdhouses if not house_left(p, house)]
    if p.location != BIRDHOUSE_ROOM:
        if p.birdhouses:
            say(f"{len(full)} of your {len(p.birdhouses)} bird houses are full.", "grey")
        say("Bird houses go up on Fossil Island.", "grey")
        return None
    want = arg.strip().lower()
    if not want:
        for house in full:
            _empty(p, house)
        _show(p)
        return True if full else None
    logs = next((i for i in BIRD_HOUSES if want in (i, house_name(i), i.split(" ")[0])), None)
    if not logs:
        say("A bird house takes logs: " + ", ".join(BIRD_HOUSES) + ".", "bcyan")
        return None
    return _build(p, logs)


def _build(p: Player, logs: str) -> bool | None:
    crafting, cxp, hunter, _xp, _nests = BIRD_HOUSES[logs]
    if not can_build(p, logs):
        say(f"You need crafting {crafting} and hunter {hunter} for that bird house.", "byellow")
        return None
    if len(p.birdhouses) >= SPOTS:
        say("All four spots are taken. ('birdhouse' empties the full ones)", "byellow")
        return None
    if not p.take(logs):
        say(f"You have no {logs}.", "byellow")
        return None
    p.birdhouses.append({"logs": logs, "at": p.actions})
    say(f"You build {an(house_name(logs))} and hang it up. It fills in ~{FILLS_IN} actions.")
    p.gain_xp("crafting", cxp)
    return True


def _empty(p: Player, house: dict[str, int]) -> None:
    p.birdhouses.remove(house)
    _crafting, _cxp, _hunter, xp, nests = BIRD_HOUSES[str(house["logs"])]
    feathers = random.choice((30, 40, 50, 60))
    p.add("feather", feathers)
    p.add("raw bird meat", 10)
    say(f"You empty the {house_name(str(house['logs']))}: {feathers} feathers, 10 raw bird meat.")
    for _ in range(nests + (random.random() < p.lvl("hunter") / 200)):
        birds_nest(p, "was built in it")
    p.gain_xp("hunter", xp)

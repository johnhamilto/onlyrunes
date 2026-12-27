"""The raid in progress and the invocations a player can choose."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.player import Player

# --- invocations -----------------------------------------------------------------
# name: (raid level, group, what it does). One per named group can be on.
INVOCATIONS = {
    "persistence": (10, "attempts", "five deaths end the raid"),
    "softcore run": (15, "attempts", "three deaths end the raid"),
    "hardcore run": (25, "attempts", "one death ends the raid"),
    "need some help": (15, "supplies", "two thirds of the supplies"),
    "need less help": (25, "supplies", "one third of the supplies"),
    "no help needed": (40, "supplies", "no supplies"),
    "pathseeker": (15, "path level", "path bosses hit 5% harder"),
    "pathfinder": (
        40,
        "path level",
        "path bosses hit 10% harder, with one attack fewer between specials",
    ),
    "pathmaster": (
        50,
        "path level",
        "path bosses hit 15% harder, with one attack fewer between specials",
    ),
    "quiet prayers": (20, "", "protection prayers stop 40% instead of half"),
    "deadly prayers": (20, "", "prayer drains by a fifth of the damage you take"),
    "on a diet": (15, "", "no food"),
    "dehydration": (30, "", "no brews"),
    "overly draining": (15, "", "special attacks use all your energy"),
    "lively larvae": (5, "", "Kephri's dark eggs hatch twice as many scarabs"),
    "medic": (15, "", "Kephri's swarm is half as tough again"),
    "aerial assault": (10, "", "Kephri's fireballs hit 20% harder"),
    "not just a head": (15, "", "Zebak's magic drinks blood and heals him"),
    "upset stomach": (15, "", "one more jug to clear Zebak's acid"),
    "stay vigilant": (15, "", "Akkha uses a special one attack sooner"),
    "feeling special": (20, "", "two more lights in Akkha's memory blast"),
    "shaking things up": (10, "", "Ba-Ba's slam hits a third harder"),
    "boulderdash": (10, "", "one more wave of Ba-Ba's boulders"),
    "ancient haste": (10, "", "the obelisk charges twice as fast"),
    "acceleration": (10, "", "more lightning in the Wardens' second phase"),
    "overclocked": (10, "", "the last Warden slams two turns in three"),
    "insanity": (50, "", "the last Warden slams every turn (needs overclocked)"),
}
TOA_ROOMS = (
    "toa_nexus",
    "toa_crondis",
    "toa_het",
    "toa_scabaras",
    "toa_apmeken",
    "toa_wardens",
    "toa_vault",
)
TOA_PATHS = {"crondis": "zebak", "het": "akkha", "scabaras": "kephri", "apmeken": "ba-ba"}
TOA_AUTO_CLEARS = 10
TOA_PACK = 28


def toa(p: Player) -> dict[str, Any]:
    if not p.toa:
        p.toa = {"clears": 0, "best": -1, "inv": []}
    return p.toa


def raid(p: Player) -> dict[str, Any] | None:
    """The raid in progress. Being anywhere else ends it."""
    r = p.raid
    if r and p.location not in TOA_ROOMS:
        end_raid(p)
        return None
    return r


def current_raid(p: Player) -> dict[str, Any]:
    """The raid in progress, where there must be one."""
    assert p.raid, "only called inside the tombs"
    return p.raid


def end_raid(p: Player) -> None:
    p.raid = None
    for i in ("honey locust", "ambrosia"):
        p.inventory.pop(i, None)


def invoked(p: Player, name: str) -> bool:
    r = p.raid
    return r is not None and name in r["inv"]


def raid_level(p: Player) -> int:
    r = p.raid
    return r["level"] if r else 0


def path_level(p: Player) -> int:
    return next(
        (n for n, i in enumerate(("pathseeker", "pathfinder", "pathmaster"), 1) if invoked(p, i)), 0
    )

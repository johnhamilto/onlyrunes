"""What can follow the commands for your house and the carpenters."""

from __future__ import annotations

from onlyrunes.core.completions import Offer, completes
from onlyrunes.core.player import Player, racked
from onlyrunes.core.tables import HOUSE_UPGRADES, ITEMS, MONSTERS
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.combat.boss_access import boss_kills
from onlyrunes.systems.house.building import FURNITURE
from onlyrunes.systems.house.cape_rack import CAPE_PERKS
from onlyrunes.systems.house.contracts import CARPENTER_SHOP, CARPENTERS, CONTRACTS, job_text
from onlyrunes.systems.house.dungeon import keepable
from onlyrunes.systems.house.portal import portal_rooms
from onlyrunes.systems.house.upgrades import MOUNT_COST, MOUNT_KILLS, upgrade_short
from onlyrunes.web.completions.wording import recipe


@completes("rack")
def _rack(p: Player, _verb: str) -> list[Offer]:
    return [("all", "Every skill cape you carry", True)] + [
        (s, CAPE_PERKS[s], True) for s in SKILLS if p.has(f"{s} cape")
    ]


@completes("unrack")
def _unrack(p: Player, _verb: str) -> list[Offer]:
    return [(s, CAPE_PERKS[s], True) for s in racked(p)]


@completes("build")
def _build(p: Player, _verb: str) -> list[Offer]:
    return [
        (n, *recipe(p, "construction", need, mats, xp))
        for n, (need, mats, xp, _d) in FURNITURE.items()
    ] + [
        (n, "Needs " + ", ".join(sum(short, [])) if any(short) else d[4], not any(short))
        for n, d in HOUSE_UPGRADES.items()
        if n not in p.house
        for short in [upgrade_short(p, n)]
    ]


@completes("upgrades", "upgrade")
def _upgrades(p: Player, _verb: str) -> list[Offer]:
    return [(n, "Built" if n in p.house else d[4], True) for n, d in HOUSE_UPGRADES.items()]


@completes("dummy")
def _dummy(p: Player, _verb: str) -> list[Offer]:
    return [(m, "", True) for m in (p.kill_log or MONSTERS)]


@completes("portal")
def _portal(p: Player, _verb: str) -> list[Offer]:
    return [(b, "", True) for b in portal_rooms(p)]


@completes("mount")
def _mount(p: Player, _verb: str) -> list[Offer]:
    return [
        (
            b,
            "Up already" if b in p.home["mounted"] else f"{MOUNT_COST:,} coins",
            b not in p.home["mounted"],
        )
        for b in MONSTERS
        if MONSTERS[b].get("boss") and boss_kills(p, b) >= MOUNT_KILLS
    ]


@completes("dungeon")
def _dungeon(p: Player, _verb: str) -> list[Offer]:
    return [(m, "", True) for m in keepable(p)] + [
        (f"remove {m}", "Let it go", True) for m in p.home["monsters"]
    ]


@completes("fuse")
def _fuse(p: Player, _verb: str) -> list[Offer]:
    rings = [
        i
        for i in p.inventory
        if i != "fused ring" and (ITEMS.get(i, {}).get("equip") or {}).get("slot") == "ring"
    ]
    return [(f"{x} with {y}", "", True) for n, x in enumerate(rings) for y in rings[n + 1 :]]


@completes("contract")
def _contract(p: Player, _verb: str) -> list[Offer]:
    job = p.carpentry["job"]
    office = p.location in CARPENTERS
    return (
        [("new", "Get a job", office and not job)]
        + [
            (
                f"new {t}",
                f"{d[1]}s" if p.lvl("construction") >= d[0] else f"Needs construction {d[0]}",
                office and not job and p.lvl("construction") >= d[0],
            )
            for t, d in CONTRACTS.items()
        ]
        + [
            ("go", job_text(job) if job else "No job yet", bool(job)),
            (
                "fix",
                job_text(job) if job else "No job yet",
                bool(job) and job["town"] == p.location,
            ),
            ("drop", "Give up the job", bool(job)),
            ("shop", "Spend carpenter points", True),
        ]
        + [
            (f"buy {i}", f"{c} points: {d}", office and p.carpentry["points"] >= c)
            for i, (c, d) in CARPENTER_SHOP.items()
        ]
    )

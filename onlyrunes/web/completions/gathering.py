"""What can follow the commands for gathering, farming and trapping."""

from __future__ import annotations

from onlyrunes.core.completions import Offer, completes
from onlyrunes.core.player import Player
from onlyrunes.core.tables import FISH, PICKPOCKET, ROCKS, TREES
from onlyrunes.core.term import XP_RATE
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.skills.farming import SEEDS, crop_name, patch_state, plant_xp
from onlyrunes.systems.skills.gardeners import GARDENERS
from onlyrunes.systems.skills.hunter import HUNT
from onlyrunes.systems.skills.jewellery import GEM_CUT
from onlyrunes.systems.skills.thieving import STALLS
from onlyrunes.web.completions.wording import recipe


def _gather(p: Player, rows: list[tuple[str, int, float]], skill: str) -> list[Offer]:
    return [
        (
            n,
            f"{int(xp * XP_RATE):,} {skill} XP"
            if p.lvl(skill) >= need
            else f"Needs {skill} {need}",
            p.lvl(skill) >= need,
        )
        for n, need, xp in rows
    ]


def _trees(p: Player) -> list[Offer]:
    here = room_view(p).get("trees", [])
    return _gather(p, [(t, TREES[t][1], TREES[t][2]) for t in here], "woodcutting")


@completes("chop")
def _chop(p: Player, _verb: str) -> list[Offer]:
    return _trees(p)


@completes("cut")
def _cut(p: Player, _verb: str) -> list[Offer]:
    return _trees(p) + [
        (g, *recipe(p, "crafting", need, {un: 1}, xp)) for un, (g, need, xp) in GEM_CUT.items()
    ]


@completes("mine")
def _mine(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    return _gather(p, [(k, ROCKS[k][1], ROCKS[k][2]) for k in r.get("rocks", [])], "mining")


@completes("fish")
def _fish(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    return _gather(
        p,
        [
            (f.replace("raw ", ""), need, xp)
            for t in r.get("fish_tools", [])
            for f, need, xp in FISH[t]
        ],
        "fishing",
    )


@completes("pickpocket")
def _pickpocket(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    return _gather(
        p, [(t, *PICKPOCKET[t][:2]) for t in r.get("pickpocket", []) if t in PICKPOCKET], "thieving"
    )


@completes("steal")
def _steal(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    return _gather(p, [(t, *STALLS[t][:2]) for t in r.get("stalls", []) if t in STALLS], "thieving")


@completes("pick")
def _pick(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    return [(i, "", True) for i in r.get("pick", [])]


@completes("harvest")
def _harvest(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    out = []
    for t in r.get("patches", []):
        crop = p.farm.get(f"{p.location}:{t}")
        ready = crop is not None and patch_state(p, crop)[0]
        out.append((t, "Ready" if ready else "Still growing" if crop else "Nothing planted", ready))
    return out


@completes("plant", "farm")
def _plant(p: Player, verb: str) -> list[Offer]:
    r = room_view(p)
    here = r.get("patches", [])
    return (
        [(t, "Plant, water or pick this patch", True) for t in here] if verb == "farm" else []
    ) + [
        (i if verb == "plant" else crop_name(i), *recipe(p, "farming", d[1], {i: 1}, plant_xp(i)))
        for i, d in SEEDS.items()
    ]


@completes("hire")
def _hire(p: Player, _verb: str) -> list[Offer]:
    who = GARDENERS.get(p.location)
    return (
        [
            (
                "gardener",
                f"{who[0]}: farming {who[1]}, {who[2]:,} coins",
                p.lvl("farming") >= who[1] and p.coins >= who[2],
            )
        ]
        if who
        else []
    )


@completes("wyson")
def _wyson(p: Player, _verb: str) -> list[Offer]:
    return [("all", "Trade every mole part you carry", True)]


@completes("settrap")
def _settrap(p: Player, _verb: str) -> list[Offer]:
    return [(n, *recipe(p, "hunter", h[1], {h[0]: 1}, h[3])) for n, h in HUNT.items()]

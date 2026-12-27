"""What can follow the commands for getting around and meeting people."""

from __future__ import annotations

from onlyrunes.core.completions import Offer, completes
from onlyrunes.core.player import Player
from onlyrunes.core.tables import NPC_NAMES, PETS, ROOMS, TRAVEL_HUBS
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.world.maps import TRAVEL_NAMES
from onlyrunes.systems.world.walking import GOTO_SERVICES


@completes("go")
def _go(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    return [(d, ROOMS[t]["name"], True) for d, t in r["exits"].items() if t in ROOMS]


@completes("goto")
def _goto(p: Player, _verb: str) -> list[Offer]:
    seen = p.seen | {p.location}
    names = {ROOMS[k]["name"].lower() for k in seen if k in ROOMS}
    return [(s, "The nearest one you know", True) for s in GOTO_SERVICES] + [
        (n, "You have been there", True) for n in sorted(names)
    ]


@completes("travel")
def _travel(p: Player, _verb: str) -> list[Offer]:
    out = []
    for n in TRAVEL_NAMES:
        to = ROOMS.get(TRAVEL_HUBS.get(n.lower(), ""))
        if not to:
            continue
        lock = to.get("qlock")
        shut = (
            "Needs membership"
            if to.get("members") and not p.members
            else "Locked by a quest"
            if lock and quest_stage(p, lock[0]) not in lock[1]
            else ""
        )
        out.append((n.lower(), shut, not shut))
    return out


@completes("stats")
def _stats(p: Player, _verb: str) -> list[Offer]:
    return [(s, f"Level {p.lvl(s)}", True) for s in SKILLS]


@completes("automap")
def _automap(p: Player, _verb: str) -> list[Offer]:
    return [("off", "", True), ("compass", "", True), ("full", "", True)]


@completes("talk")
def _talk(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    npc = r.get("npc") or []
    return [
        (NPC_NAMES[k].lower(), "", True)
        for k in (npc if isinstance(npc, list) else [npc])
        if k in NPC_NAMES
    ]


@completes("pet")
def _pet(p: Player, _verb: str) -> list[Offer]:
    return [("off", "Walk alone", True)] + [
        (i, "", True) for i in PETS.values() if p.has(i) or p.bank.get(i)
    ]

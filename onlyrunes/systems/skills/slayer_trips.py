"""The slayer ring: 'task go' teleports to your task, 'task new' gets one from afar."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.player import Player
from onlyrunes.core.tables import REGIONS, ROOMS, TRAVEL_HUBS, command
from onlyrunes.core.term import say
from onlyrunes.systems.combat.boss_access import SLAYER_UNLOCKS, has_unlock
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.skills.slayer import cmd_task, talk_duradel, talk_slayer_master, talk_turael
from onlyrunes.systems.world.doors import wears_all
from onlyrunes.systems.world.happenings import maybe_ambush
from onlyrunes.systems.world.look import cmd_look

# --- the slayer ring: 'task go' and 'task new' --------------------------------
_MASTERS: dict[str, Callable[[Player], None]] = {
    "turael": talk_turael,
    "vannaka": talk_slayer_master,
    "duradel": talk_duradel,
}


def door_open(p: Player, room: str) -> bool:
    """Could this player walk through the door? Doors that take a key or a
    god's kill count must be opened by hand."""
    r = ROOMS[room]
    ql, sl, gl = r.get("qlock"), r.get("stat_lock"), r.get("gear_lock")
    return not (
        r.get("key")
        or r.get("kc_lock")
        or (r.get("members") and not p.members)
        or (ql and quest_stage(p, ql[0]) not in ql[1])
        or (sl and sum(p.lvl(s) for s in sl[0]) < sl[1])
        or (gl and not wears_all(p, gl[0]))
    )


def _reachable(p: Player) -> dict[str, int]:
    """{room: entry fees on the way} for every room you could walk to."""
    todo = ["lumbridge_castle"] + [r for r in TRAVEL_HUBS.values() if door_open(p, r)]
    fees = {r: 0 for r in todo}
    for room in todo:
        for to in ROOMS[room]["exits"].values():
            if to in ROOMS and to not in fees and door_open(p, to):
                fees[to] = fees[room] + (ROOMS[to].get("fee") or (0,))[0]
                todo.append(to)
    return fees


def _task_places(p: Player, mon: str) -> list[tuple[str, int]]:
    """[(room, fee)] where the monster lives and you may go, calmest first."""
    fees = _reachable(p)
    seen = p.seen
    rooms = [r for r in ROOMS if r in fees and mon in room_monsters(p, r)]
    return [
        (r, fees[r])
        for r in sorted(
            rooms,
            key=lambda r: (
                REGIONS.get(r) == "Wilderness",
                bool(ROOMS[r].get("hostile")),
                fees[r],
                r not in seen,
                ROOMS[r]["name"],
            ),
        )
    ]


def _task_go(p: Player, where: str) -> bool | None:
    t = p.slayer_task
    if not t or t["remaining"] <= 0:
        say("You have no slayer task. 'task new' gets one.", "byellow")
        return False
    mon = t["monster"]
    places = _task_places(p, mon)
    if not places:
        homes = sorted({r["name"] for r in ROOMS.values() if mon in r.get("monsters", [])})
        say(
            f"The ring can't take you to a {mon} yet: {', '.join(homes[:4])} "
            "is behind a quest, level or gear requirement you don't meet.",
            "byellow",
        )
        return False
    picks = [x for x in places if where in ROOMS[x[0]]["name"].lower()]
    if not picks:
        say(f"No {mon}s there. Try: " + ", ".join(ROOMS[r]["name"] for r, _f in places), "grey")
        return False
    if any(r == p.location for r, _f in picks):
        say(f"You are already among the {mon}s.", "grey")
        return None
    room, fee = picks[0]
    if fee and not p.has("coins", fee):
        say(f"Entry to {ROOMS[room]['name']} costs {fee} coins — you can't pay.", "byellow")
        return False
    if fee:
        p.take("coins", fee)
        say(f"You pay the {fee} coin entry fee.", "grey")
    if p.cave_wave or p.inferno_wave:
        p.cave_wave = p.inferno_wave = 0
        say("You leave — your run is abandoned.", "byellow")
    if p.plunder_tier:
        p.plunder_tier = 0
    p.location = room
    p.seen.add(room)
    say(f"The slayer ring flares, and you land among the {mon}s.", "teal", "bold")
    others = [ROOMS[r]["name"] for r, _f in places if r != room]
    if others:
        say("  (Also at: " + ", ".join(others[:4]) + ". 'task go <place>' picks one.)", "grey")
    cmd_look(p, "")
    maybe_ambush(p)
    return None


def _task_new(p: Player, who: str) -> bool | None:
    t = p.slayer_task
    busy = t and t["remaining"] > 0
    master = next((m for m in _MASTERS if who and m.startswith(who)), None)
    if who and not master:
        say("Masters: Turael, Vannaka, Duradel.", "grey")
        return False
    if not master:
        master = "duradel" if p.combat_level() >= 100 and p.lvl("slayer") >= 50 else "vannaka"
    _MASTERS[master](p)
    return False if busy or p.slayer_task is t else None


@command("task")
def cmd_task_ring(p: Player, arg: str) -> bool | None:
    parts = arg.strip().lower().split(maxsplit=1)
    if not parts:
        cmd_task(p, "")
        if has_unlock(p, "slayer ring") and p.combat is None:
            say(
                "  Slayer ring: 'task go' teleports to your task, 'task new' "
                "gets one. 'fight task all' fights it.",
                "teal",
            )
        return None
    act, rest = parts[0], parts[1] if parts[1:] else ""
    if act not in ("go", "new"):
        say("'task', 'task go [place]' or 'task new [master]'.", "grey")
        return False
    if not has_unlock(p, "slayer ring"):
        say(
            "You need the SLAYER RING unlock "
            f"({SLAYER_UNLOCKS['slayer ring'][0]} slayer points, from Vannaka "
            "in Edgeville).",
            "byellow",
        )
        return False
    return _task_go(p, rest) if act == "go" else _task_new(p, rest)

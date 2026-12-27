"""Walking."""

from __future__ import annotations

import difflib
from collections.abc import Callable
from typing import Any

from onlyrunes.core.hooks import extensible
from onlyrunes.core.parsing import DIRECTIONS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, TRAVEL_HUBS, command
from onlyrunes.core.term import say
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.world.happenings import ambient, maybe_ambush
from onlyrunes.systems.world.journeys import start_journey
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.travel import cmd_travel


@command("go")
@extensible
def cmd_go(p: Player, arg: str) -> None:
    r = ROOMS[p.location]
    d = arg.strip().lower()
    if d not in r["exits"]:
        d = DIRECTIONS.get(d, d)  # 'go n' means 'go north'
    if d not in r["exits"]:
        # a compass direction that simply isn't an exit stays a refusal;
        # anything else may be a place: 'go bank', 'go cow field'
        if d not in DIRECTIONS.values() and cmd_goto(p, d, quiet_fail=True):
            return
        say("You can't go that way.")
        return
    dest = r["exits"][d]
    if ROOMS[dest].get("members") and not p.members:
        say("A magical barrier blocks the way — that area is members-only.", "bmagenta")
        say("(Type 'membership' to unlock members content in this tribute game.)", "grey")
        return
    ql = ROOMS[dest].get("qlock")  # some places are locked behind a quest
    if ql and quest_stage(p, ql[0]) not in ql[1]:
        say(ql[2], "byellow")
        return
    sl = ROOMS[dest].get("stat_lock")  # guild doors weigh your levels
    if sl:
        skills, need, msg = sl
        have = sum(p.lvl(s) for s in skills)
        if have < need:
            say(msg, "byellow")
            say(f"  ({' + '.join(skills)} = {have}, needs {need}.)", "grey")
            return
    gl = ROOMS[dest].get("gear_lock")  # some doors demand a disguise
    if gl:
        worn = set(filter(None, p.equipment.values()))
        # each entry may offer alternatives: "fire cape|infernal cape"
        if any(not any(alt in worn for alt in i.split("|")) for i in gl[0]):
            say(gl[1], "byellow")
            say(
                "  (You must be wearing: "
                + ", ".join(i.replace("|", " or ") for i in gl[0])
                + ".)",
                "grey",
            )
            return
    kcl = ROOMS[dest].get("kc_lock")  # god doors drink kill count
    if kcl:
        god, need = kcl
        have = p.gwd_kc.get(god, 0)
        if have < need:
            say(
                f"The great door of {god.title()} is sealed. Slay {god}'s "
                f"followers in this dungeon to earn entry "
                f"({have}/{need} kill count).",
                "byellow",
            )
            return
        p.gwd_kc[god] = have - need
        say(f"The door drinks your kill count (-{need}) and grinds open...", "bmagenta")
    key = ROOMS[dest].get("key")  # some doors need (and consume) a key
    if key and p.location != dest:
        if not p.has(key):
            say(f"The way is locked. You need a {key} to enter.", "byellow")
            return
        p.take(key)
        say(f"You unlock the door with the {key}.", "bgreen")
    fee = ROOMS[dest].get("fee")  # some doors charge admission
    if fee:
        cost, msg = fee
        if not p.has("coins", cost):
            say(msg, "byellow")
            say(f"  (Entry costs {cost} coins — you can't pay.)", "grey")
            return
        p.take("coins", cost)
        say(f"You pay the {cost} coin entry fee.", "grey")
    if p.location == "fight_caves" and p.cave_wave:
        p.cave_wave = 0  # walking out abandons the run
        say("You leave the Fight Caves — your run is abandoned.", "byellow")
    if ROOMS[p.location].get("inferno") and p.inferno_wave:
        p.inferno_wave = 0
        say("You leave the Inferno — your run is abandoned.", "byellow")
    if p.location == "plunder_pyramid" and p.plunder_tier:
        p.plunder_tier = 0  # daylight resets the pyramid's depths
    if ROOMS[p.location].get("toll") and dest == "al_kharid_square":
        if quest_stage(p, "prince_ali") == "complete":  # Prince Ali Rescue reward
            say(
                "The gate guards recognise the prince's rescuer and wave you through for free.",
                "bgreen",
            )
        else:
            toll = ROOMS[p.location]["toll"]
            if not p.has("coins", toll):
                say(f"The gate guard demands {toll} coins. You can't afford it.")
                return
            p.take("coins", toll)
            say(f"You pay the {toll} coin toll.")
    p.location = dest
    p.seen.add(dest)
    cmd_look(p, "")
    ambient(p)
    maybe_ambush(p)


# --- goto: auto-walk anywhere you've already discovered --------------------
def bfs_path(p: Player, is_target: Callable[..., Any]) -> list[str] | None:
    """Shortest walk from here to a target, through discovered rooms only.
    Returns a list of exit directions, or None. You can only auto-walk
    roads you've walked before — exploring stays a hands-on affair."""
    seen = p.seen | {p.location}
    if is_target(p.location):
        return []
    came = {p.location: None}  # room -> (previous room, direction)
    queue = [p.location]
    i = 0
    while i < len(queue):
        cur = queue[i]
        i += 1
        for d, nxt in ROOMS[cur]["exits"].items():
            if nxt in came or nxt not in seen:
                continue
            came[nxt] = (cur, d)
            if is_target(nxt):
                path = []
                node = nxt
                while came[node]:
                    node, step = came[node]
                    path.append(step)
                return path[::-1]
            queue.append(nxt)
    return None


def _walk_path(p: Player, path: list[str]) -> bool:
    """Follow a list of exit directions, stopping honestly at trouble."""
    start_journey(p, path=path)
    return True


# 'goto <service>' finds the nearest discovered room offering it
GOTO_SERVICES = {
    "bank": "bank",
    "ge": "ge",
    "grand exchange": "ge",
    "anvil": "anvil",
    "furnace": "furnace",
    "range": "range",
    "kitchen": "range",
    "altar": "prayer_altar",
    "shop": "shop",
    "spinning wheel": "spinning_wheel",
    "tanner": "tanner",
}


@command("goto", "walk")
def cmd_goto(p: Player, arg: str, quiet_fail: bool = False) -> bool | None:
    """Auto-walk to any place you've discovered: 'goto draynor village',
    'goto bank'. Stops at locked doors and ambushes, like honest feet."""
    want = arg.strip().lower().replace("_", " ")
    if p.combat is not None:
        say("Not while something is trying to kill you!", "bred")
        return True
    if not want:
        say(
            "Go where? 'goto <place>' walks you anywhere you've explored — "
            "try 'goto bank' or 'goto cow field'.",
            "grey",
        )
        return True
    svc = GOTO_SERVICES.get(want)
    if svc:
        path = bfs_path(p, lambda room: ROOMS[room].get(svc))
        if path is None:
            say(
                f"You don't know anywhere around here with a {want}. "
                "Explore, or 'travel' to a city.",
                "grey",
            )
        elif not path:
            say(f"There's a {want} right here.", "grey")
        else:
            _walk_path(p, path)
        return True
    seen = p.seen | {p.location}

    def label(k: str) -> str:
        return ROOMS[k]["name"].lower()

    hits = [k for k in seen if k.replace("_", " ") == want or label(k) == want]
    if not hits:
        hits = [k for k in seen if want in k.replace("_", " ") or want in label(k)]
    if not hits:
        # a city you've never walked to? take the road — that's what feet
        # would do ('goto varrock' on a fresh character just travels)
        hub = want if want in TRAVEL_HUBS else next((c for c in TRAVEL_HUBS if want in c), None)
        if hub:
            say(
                f"You don't know the streets yet — you take the road to {hub.title()} instead.",
                "grey",
            )
            cmd_travel(p, hub)
            return True
        anywhere = [k for k in ROOMS if want in k.replace("_", " ") or want in label(k)]
        if quiet_fail and not anywhere:
            return False  # let 'go' print its own refusal
        if anywhere:
            say(
                f"You haven't found the way to {ROOMS[anywhere[0]]['name']} "
                "yet — explore, or 'travel' to a city and walk from there.",
                "grey",
            )
        else:
            close = difflib.get_close_matches(want, [label(k) for k in seen], 1, 0.6)
            hint = f" Did you mean '{close[0]}'?" if close else ""
            say(f"You don't know a place called '{arg.strip()}'.{hint}", "grey")
        return True
    targets = set(hits)
    if targets == {p.location}:
        say("You're already there.", "grey")
        return True
    targets.discard(p.location)
    path = bfs_path(p, lambda room: room in targets)
    if path is None:  # discovered, but across the sea
        hub = next((c for c, r in TRAVEL_HUBS.items() if r in targets), None)
        if hub:
            say("No walking route that you know — you take the road.", "grey")
            cmd_travel(p, hub)
        else:
            say(
                "No walking route that you know — 'travel' to a nearby city and walk from there.",
                "grey",
            )
        return True
    _walk_path(p, path)
    return True

"""Reads one typed line and runs the command it names."""

from __future__ import annotations

import difflib
import re

from onlyrunes.core.parsing import DIRECTIONS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BATCHABLE, HANDLERS, ROOMS
from onlyrunes.core.term import paint, say, session
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.combat.fight import combat_action
from onlyrunes.systems.commands.repeat import (
    INSTANT,
    changes,
    run_instant,
    split_count,
    start_repeat,
    tally_line,
)
from onlyrunes.systems.commands.runs import auto_step, current_run, run_kind
from onlyrunes.systems.house.building import FURNITURE
from onlyrunes.systems.records.achievements import check_achievements
from onlyrunes.systems.world.clock import pass_time


def _backup_nudge(p: Player) -> None:
    """One-time reminder to export a save once a player has some progress."""
    seen = p.tips_seen
    if "backup" in seen:
        return
    if p.combat_level() >= 10 or sum(p.lvl(s) for s in SKILLS) >= 60:
        seen.append("backup")
        print()
        print(
            "  "
            + paint("⚑ Tip: ", "byellow")
            + paint("you're making progress! Your game saves in this browser only — type ", "grey")
            + paint("save export", "byellow")
            + paint(" to back it up so you never lose your character.", "grey")
        )


_FAREWELL = "Farewell, adventurer. May your bank be ever full."


def dispatch(player: Player, raw: str) -> bool:
    """Execute a single command line. Returns False if the player quit."""
    raw = raw.strip()
    session.attempted = False
    if player.god:  # [dev] god mode pins hp to full
        player.hp = player.max_hp
    player.seen.add(player.location)
    if player.auto is not None and _hurried_or_stopped(player, raw):
        return True
    if raw.lower() in ("quit", "exit", "q"):
        say(_FAREWELL, "gold")
        return False
    # interactive combat captures every other command (Enter = attack)
    if player.combat is not None:
        combat_action(player, raw)
        pass_time(player)
        check_achievements(player)
        _backup_nudge(player)
        return True
    if not raw:  # empty Enter repeats your last command
        raw = player.last_cmd
        if not raw:
            return True
        say(f"(again: {raw})", "grey")
    verb, arg = _parse(player, raw)
    if _obey(player, verb, arg):
        player.last_cmd = raw  # something real: remember it for Enter
    if player.auto is not None:
        player.auto["cmd"] = " ".join(raw.lower().split())
    if verb != "rest":
        pass_time(player)
    check_achievements(player)
    _backup_nudge(player)
    return True


def _hurried_or_stopped(player: Player, raw: str) -> bool:
    """A command during a run. Enter, or the same again, hurries it along;
    anything else ends it. True when that was all the command was for."""
    kind = run_kind(player)
    if not raw or " ".join(raw.lower().split()) == current_run(player).get("cmd"):
        if kind.hurried:  # walking and resting cannot be hurried
            auto_step(player)
            pass_time(player)
            check_achievements(player)
        return True
    kind.stop(player)
    return raw.lower() == "stop"


def _parse(player: Player, raw: str) -> tuple[str, str]:
    """(verb, argument) of a line."""
    verb, _space, arg = raw.partition(" ")
    verb, arg = verb.lower(), arg.strip()
    whole = " ".join(raw.lower().split())
    alch = re.match(r"(?:cast )?(high|low)(?: alch(?:emy)?)?(?: (.*))?$", whole)
    if alch and "alch" in whole and alch[2]:  # 'cast high alchemy steel bar all'
        verb, arg = "alch", f"{alch[1]} {alch[2]}"
    if " " in whole and whole in ROOMS[player.location]["exits"]:
        verb, arg = whole, ""  # an exit of two words: 'frozen door'
    return verb, arg


def _obey(player: Player, verb: str, arg: str) -> bool:
    """Do it. False when there is no such command or exit."""
    exits = ROOMS[player.location]["exits"]
    if verb in DIRECTIONS or verb in exits:
        HANDLERS["go"](player, DIRECTIONS.get(verb, verb))
    elif verb not in HANDLERS:
        close = difflib.get_close_matches(verb, list(HANDLERS) + list(exits), n=1, cutoff=0.65)
        hint = f" Did you mean '{close[0]}'?" if close else ""
        say(f"You don't know how to do that.{hint} Type 'help'.")
        return False
    elif verb in BATCHABLE:
        _do_counted(player, verb, arg)
    else:
        HANDLERS[verb](player, arg)
    return True


def _do_counted(player: Player, verb: str, arg: str) -> None:
    """A command that takes a count: once, or as a run."""
    arg, n = split_count(arg)
    if n != 1:
        if verb in INSTANT:
            run_instant(player, HANDLERS[verb], arg, n)
        else:
            start_repeat(player, verb, arg, n)
        return
    before = dict(player.inventory)
    done = HANDLERS[verb](player, arg)
    if done is False:
        session.attempted = True  # tried, but out of luck
    if done is not None and (verb != "build" or any(arg in f for f in FURNITURE)):
        tally = tally_line(player, *changes(player, before))
        if tally:
            print("  " + paint(f"({tally})", "grey"))

"""What you can do against the Wintertodt: chop, fletch, feed, light, repair, step and lift."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import banner, say, session
from onlyrunes.systems.character.food import cmd_eat
from onlyrunes.systems.skills.firemaking import cmd_light
from onlyrunes.systems.skills.fletching import cmd_fletch
from onlyrunes.systems.skills.gathering import cmd_chop
from onlyrunes.systems.skills.tools import best_tool
from onlyrunes.systems.wintertodt.round import LEVEL, POINTS, PRISON, SIGNS, after_turn, new_round
from onlyrunes.systems.wintertodt.supplies import SOURCE, crates_for, open_crate
from onlyrunes.systems.world.clock import time_passes

FEED = 5  # how much goes on the fire at once
_Command = Callable[[Player, str], Any]


def moves(p: Player) -> list[str]:
    """The likeliest first: an answer to its sign, then what the fire needs."""
    r = p.contest
    if not r or r.get("contest") != SOURCE:
        return []
    out = []
    if r["broken"] or r.get("sign") == "ice":
        out.append("repair")
    if r["lit"] and (r["kindling"] or r["roots"]):
        out.append("feed")
    if not r["lit"] and not r["broken"]:
        out.insert(0, "light")
    if r["roots"]:
        out.append("fletch")
    out.append("chop")
    if r.get("sign"):  # all four answers are open, not only the right one
        out += [w for w in (sign.answer for sign in SIGNS.values()) if w not in out]
    return out


def in_round(p: Player) -> bool:
    return bool(p.contest and p.contest.get("contest") == SOURCE)


@command("wintertodt", "todt")
def cmd_wintertodt(p: Player, _a: str) -> bool | None:
    """Begin a round."""
    if in_round(p):
        say("It is here. " + ", ".join(f"'{move}'" for move in moves(p)) + ".", "bcyan")
        return None
    if p.location != PRISON:
        say("The Wintertodt is behind the Doors of Dinh, north of its camp.", "grey")
        return None
    if p.lvl("firemaking") < LEVEL:
        say(f"The doors stay shut for you until Firemaking {LEVEL}.", "byellow")
        return None
    missing = [t for t in ("tinderbox", "hammer", "knife", "axe") if not _tool(p, t)]
    if missing:
        say(f"You need {', '.join(missing)}. The camp has a shop.", "byellow")
        return None
    p.contest = new_round()
    banner("THE WINTERTODT", color="bcyan")
    say(
        "The doors boom shut, and a storm with no face turns towards four small fires. One of "
        "them is yours. 'chop' the bruma roots, 'fletch' them into kindling, 'feed' the fire.",
        "bcyan",
    )
    return True


def _tool(p: Player, kind: str) -> bool:
    if kind == "tinderbox" and p.equipment.get("weapon") == "bruma torch":
        return True
    if kind == "axe":
        return bool(best_tool(p, "axe"))
    return bool(p.has(kind) or p.find_tool(kind))


def _turn(p: Player, did: str) -> bool:
    after_turn(p, did)
    if p.contest and p.contest["cur"] <= 0:
        _won(p)
    return True


def _won(p: Player) -> None:
    r = p.contest
    assert r
    p.contest = None
    p.kill_log[SOURCE] = p.kill_log.get(SOURCE, 0) + 1
    say("The storm folds into itself and is gone. For now.", "bgreen", "bold")
    points = r["points"]
    crates = crates_for(points)
    if not crates:
        say(f"{points} points. The pyromancers share their crates from 500.", "byellow")
        return
    p.gain_xp("firemaking", 100 * p.base_lvl("firemaking"))
    got = [open_crate(p) for _ in range(crates)]
    loot = ", ".join(f"{n}x {item}" for item, n in got)
    say(f"{points} points: {crates} supply crates. {loot}.", "gold")
    say("'wintertodt' waits for the next round.", "grey")


# --- the moves -----------------------------------------------------------------------
@cmd_chop.around
def _chop_roots(plain: _Command, p: Player, arg: str) -> Any:
    if not in_round(p) or not p.contest:
        return plain(p, arg)
    if session.quiet:  # no runs here: you would not see its signs
        return None
    level = p.base_lvl("woodcutting")
    n = 3 + (level >= 50) + (level >= 75) + (best_tool(p, "axe") == "dragon axe")
    p.contest["roots"] += n
    say(f"You chop {n} bruma roots.", "white")
    p.gain_xp("woodcutting", 0.3 * level * n)
    return _turn(p, "chop")


@cmd_fletch.around
def _fletch_kindling(plain: _Command, p: Player, arg: str) -> Any:
    if not in_round(p) or not p.contest:
        return plain(p, arg)
    if session.quiet:  # no runs here: you would not see its signs
        return None
    n = p.contest["roots"]
    if not n:
        say("You have no bruma roots to cut. ('chop')", "byellow")
        return None
    p.contest.update(roots=0, kindling=p.contest["kindling"] + n)
    say(f"You cut {n} roots into kindling. It burns better.", "white")
    p.gain_xp("fletching", 0.6 * p.base_lvl("fletching") * n)
    return _turn(p, "fletch")


@cmd_light.around
def _light_brazier(plain: _Command, p: Player, arg: str) -> Any:
    if not in_round(p) or not p.contest:
        return plain(p, arg)
    if session.quiet:  # no runs here: you would not see its signs
        return None
    r = p.contest
    if r["lit"] or r["broken"]:
        say("It is broken. ('repair')" if r["broken"] else "Your brazier burns.", "byellow")
        return None
    r["lit"] = True
    r["points"] += POINTS["mend"]
    say("The brazier catches, and the cold steps back.", "orange")
    p.gain_xp("firemaking", 6 * p.base_lvl("firemaking"))
    return _turn(p, "light")


@command("feed")
def cmd_feed(p: Player, _a: str) -> bool | None:
    """Put kindling on the fire, or roots when there is none."""
    r = p.contest
    if not in_round(p) or not r:
        say("There is no brazier here to feed.", "grey")
        return None
    if not r["lit"]:
        say("It is out. ('repair')" if r["broken"] else "It is out. ('light')", "byellow")
        return None
    fuel = "kindling" if r["kindling"] else "roots"
    n = min(FEED, r[fuel])
    if not n:
        say("You have nothing to burn. ('chop')", "byellow")
        return None
    r[fuel] -= n
    r["points"] += n * POINTS["kindling" if fuel == "kindling" else "root"]
    r["cur"] = max(0, r["cur"] - n * (2.1 if fuel == "kindling" else 1.2))
    say(f"You feed the fire with {n} {fuel}, and the storm shrinks.", "orange")
    level = p.base_lvl("firemaking")
    p.gain_xp("firemaking", n * level * (3.8 if fuel == "kindling" else 3))
    return _turn(p, "feed")


@command("repair")
def cmd_repair(p: Player, _a: str) -> bool | None:
    r = p.contest
    if not in_round(p) or not r:
        say("Nothing here needs you to repair it.", "grey")
        return None
    if not r["broken"] and r.get("sign") != "ice":
        say("The brazier stands firm.", "byellow")
        return None
    if r["broken"]:
        say("You hammer the brazier back together. It needs a flame. ('light')", "white")
        r["points"] += POINTS["mend"]
    r["broken"] = False
    p.gain_xp("construction", 4 * p.base_lvl("construction"))
    return _turn(p, "repair")


@command("step")
def cmd_step(p: Player, _a: str) -> bool | None:
    if not in_round(p):
        say("You take a step, and another back.", "grey")
        return None
    if not p.contest or p.contest.get("sign") != "snow":
        say("You step aside. Nothing falls.", "grey")
    return _turn(p, "step")


@command("lift")
def cmd_lift(p: Player, _a: str) -> bool | None:
    r = p.contest
    if not in_round(p) or not r:
        say("Nobody here needs lifting.", "grey")
        return None
    if r.get("sign") == "fall":
        pass  # the answer to it
    elif r["down"]:
        r["down"] -= 1
        r["points"] += POINTS["mend"]
        say("You get one of the fallen pyromancers back on his feet.", "bgreen")
    else:
        say("Everybody stands.", "byellow")
        return None
    return _turn(p, "lift")


@cmd_eat.around
def _eat_in_the_cold(plain: _Command, p: Player, arg: str) -> Any:
    """A meal takes a turn here, as it does in a fight."""
    before = sum(p.inventory.values())
    result = plain(p, arg)
    if in_round(p) and sum(p.inventory.values()) < before:
        _turn(p, "eat")
    return result


@time_passes.listen(order=5)
def _left_the_prison(p: Player) -> None:
    """Walking out, or a teleport, gives the round up."""
    if in_round(p) and p.location != PRISON:
        p.contest = None
        say("The doors close behind you. Your points stay with the storm.", "grey")

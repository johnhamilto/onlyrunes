"""Doors: what a room asks for before it lets you in, and what passing costs."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.core.term import an, say
from onlyrunes.systems.quests.journal import quest_stage

# Each check takes the player and the room behind the door. It returns True to let them
# through, or says why not and returns False.


def _members_door(p: Player, dest: str) -> bool:
    if p.members or not ROOMS[dest].get("members"):
        return True
    say("A magical barrier blocks the way — that area is members-only.", "bmagenta")
    say("(Type 'membership' to unlock members content in this tribute game.)", "grey")
    return False


def quest_door(p: Player, dest: str) -> bool:
    lock = ROOMS[dest].get("qlock")
    if not lock:
        return True
    quest, stages, refusal = lock
    if quest_stage(p, quest) in stages:
        return True
    say(refusal, "byellow")
    return False


def _guild_door(p: Player, dest: str) -> bool:
    """Some doors ask for a total of levels."""
    lock = ROOMS[dest].get("stat_lock")
    if not lock:
        return True
    skills, need, refusal = lock
    have = sum(p.lvl(s) for s in skills)
    if have >= need:
        return True
    say(refusal, "byellow")
    say(f"  ({' + '.join(skills)} = {have}, needs {need}.)", "grey")
    return False


def wears_all(p: Player, pieces: list[str]) -> bool:
    """Is every piece worn? A piece may name alternatives: "fire cape|infernal cape"."""
    worn = set(filter(None, p.equipment.values()))
    return all(any(option in worn for option in piece.split("|")) for piece in pieces)


def _disguise_door(p: Player, dest: str) -> bool:
    lock = ROOMS[dest].get("gear_lock")
    if not lock or wears_all(p, lock[0]):
        return True
    say(lock[1], "byellow")
    pieces = ", ".join(piece.replace("|", " or ") for piece in lock[0])
    say(f"  (You must be wearing: {pieces}.)", "grey")
    return False


def _god_door(p: Player, dest: str) -> bool:
    """The doors of the God Wars generals use up kill count."""
    lock = ROOMS[dest].get("kc_lock")
    if not lock:
        return True
    god, need = lock
    have = p.gwd_kc.get(god, 0)
    if have < need:
        say(
            f"The great door of {god.title()} is sealed. Slay {god}'s "
            f"followers in this dungeon to earn entry "
            f"({have}/{need} kill count).",
            "byellow",
        )
        return False
    p.gwd_kc[god] = have - need
    say(f"The door drinks your kill count (-{need}) and grinds open...", "bmagenta")
    return True


def _locked_door(p: Player, dest: str) -> bool:
    """Some doors need a key, and use it up."""
    key = ROOMS[dest].get("key")
    if not key or p.location == dest:
        return True
    if not p.take(key):
        say(f"The way is locked. You need {an(key)} to enter.", "byellow")
        return False
    say(f"You unlock the door with the {key}.", "bgreen")
    return True


def _paid_door(p: Player, dest: str) -> bool:
    fee = ROOMS[dest].get("fee")
    if not fee:
        return True
    cost, refusal = fee
    if not p.take("coins", cost):
        say(refusal, "byellow")
        say(f"  (Entry costs {cost} coins — you can't pay.)", "grey")
        return False
    say(f"You pay the {cost} coin entry fee.", "grey")
    return True


_DOORS: tuple[Callable[[Player, str], bool], ...] = (
    _members_door,
    quest_door,
    _guild_door,
    _disguise_door,
    _god_door,
    _locked_door,
    _paid_door,
)


def pass_doors(p: Player, dest: str) -> bool:
    """Open the way to a room, paying what it takes. The first refusal ends it."""
    return all(door(p, dest) for door in _DOORS)


def pass_toll_gate(p: Player, dest: str) -> bool:
    """The gate to Al Kharid: free once Prince Ali is rescued."""
    toll = ROOMS[p.location].get("toll")
    if not toll or dest != "al_kharid_square":
        return True
    if quest_stage(p, "prince_ali") == "complete":
        say(
            "The gate guards recognise the prince's rescuer and wave you through for free.",
            "bgreen",
        )
        return True
    if not p.take("coins", toll):
        say(f"The gate guard demands {toll} coins. You can't afford it.")
        return False
    say(f"You pay the {toll} coin toll.")
    return True

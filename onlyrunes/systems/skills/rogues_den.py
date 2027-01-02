"""The Rogues' Den: safes to crack, and a maze of traps that pays in the rogue outfit."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import say
from onlyrunes.systems.records.collection_log import MINIGAME_UNIQUES, log_loot
from onlyrunes.systems.skills.thieving import ROGUE
from onlyrunes.systems.skills.tools import gather_chance
from onlyrunes.systems.skills.trails import Trail, begin, follow, next_sign, on_trail

DEN = "rogues_den"
LEVEL = 50
PIECE_CHANCE = 0.5  # for each maze, until you have all five
SAFE_LOOT = (("uncut sapphire", 0.20), ("uncut emerald", 0.10), ("uncut ruby", 0.04))
MAZE = Trail(
    "maze",
    "maze",
    {
        "crawl": (
            "Thin slits in both walls, at the height of your chest. Something clicks behind them.",
            "A blade swings through the corridor, and there is an arm's length of air under it.",
        ),
        "jump": (
            "The next three tiles are a shade lighter, and hollow when you tap them.",
            "The floor stops, and starts again a good stride further on.",
        ),
        "wait": (
            "Boots on stone, coming closer, and a lantern's light on the corner.",
            "A wall of spikes slides out, slides back, slides out. There is a rhythm to it.",
        ),
        "climb": (
            "Water rushes in, ankle deep already. There are rungs on the wall.",
            "A dead end. But the air moves, and it comes from above.",
        ),
        "pick": (
            "A grate, old and solid, with a keyhole polished by other people's tools.",
            "The door has no handle on this side. It does have a lock.",
        ),
    },
    5,
)
MINIGAME_UNIQUES["rogues' den"] = ("rogues' den", {f"rogue {s}": PIECE_CHANCE / 5 for s in ROGUE})


def _may(p: Player) -> bool:
    if not p.members:
        say("The Rogues' Den is members-only. Type 'membership' to unlock it.", "bmagenta")
        return False
    if p.location != DEN:
        say("That is for the Rogues' Den, below Burthorpe.", "grey")
        return False
    return True


@command("maze")
def cmd_maze(p: Player, arg: str) -> bool | None:
    if not _may(p):
        return None
    for skill in ("thieving", "agility"):
        if p.lvl(skill) < LEVEL:
            say(f"You need {skill} level {LEVEL} for the maze.", "byellow")
            return None
    if not on_trail(p, MAZE):
        say("The gate locks behind you. Five traps, and a crate at the end.", "byellow")
        begin(p, MAZE)
        return True
    how = follow(p, MAZE, arg)
    if how is None:
        return None
    if how == "lost":
        dmg = min(random.randint(4, 9), max(0, p.hp - 1))
        p.hp -= dmg
        say(f"Wrong. It takes {dmg} hitpoints, and the gate puts you out at the start.", "bred")
        return False
    p.gain_xp("thieving", 20)
    p.gain_xp("agility", 20)
    if how == "on":
        next_sign(p, MAZE)
        return True
    _crate(p)
    return True


def _crate(p: Player) -> None:
    p.kill_log[DEN_KEY] = p.kill_log.get(DEN_KEY, 0) + 1
    missing = [f"rogue {piece}" for piece in ROGUE if f"rogue {piece}" not in p.owned]
    p.gain_xp("thieving", 400)
    if missing and random.random() < PIECE_CHANCE:
        piece = random.choice(missing)
        p.add(piece)
        log_loot(p, piece, 1, DEN_KEY)
        say(f"You are through. In the crate, folded: a {piece.upper()}.", "gold", "bold")
        return
    coins = random.randint(3000, 8000)
    p.add("coins", coins)
    say(f"You are through. In the crate: {coins:,} coins.", "gold")


DEN_KEY = "rogues' den"


@command("crack", repeats=True)
def cmd_crack(p: Player, _a: str) -> bool | None:
    """Open a wall safe by ear."""
    if not _may(p):
        return None
    if p.lvl("thieving") < LEVEL:
        say(f"You need thieving level {LEVEL} to crack a safe.", "byellow")
        return None
    if random.random() >= gather_chance(p.lvl("thieving"), LEVEL):
        dmg = min(random.randint(1, 4), max(0, p.hp - 1))
        p.hp -= dmg
        say(f"A needle shoots out of the lock: {dmg} damage.", "bred")
        return False
    coins = random.randint(20, 200)
    p.add("coins", coins)
    found = [item for item, chance in SAFE_LOOT if random.random() < chance]
    for item in found:
        p.add(item)
    say(f"Click. {', '.join([f'{coins} coins', *found])}.", "bgreen")
    p.gain_xp("thieving", 70)
    return True

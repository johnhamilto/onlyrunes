"""Thieving: picking pockets, and stealing from market stalls."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player, cape_perk
from onlyrunes.core.tables import PICKPOCKET, ROOMS, command
from onlyrunes.core.term import an, clamp, say
from onlyrunes.systems.combat.defeat import handle_death
from onlyrunes.systems.records.collection_log import log_loot
from onlyrunes.systems.skills.tools import gather_chance


@command("pickpocket", "thieve", repeats=True)
def cmd_pickpocket(p: Player, arg: str) -> bool | None:
    if not p.members:
        say("Thieving is a members skill. Type 'membership' to unlock it.", "bmagenta")
        return None
    targets = ROOMS[p.location].get("pickpocket", [])
    if not targets:
        say("There's no one here worth pickpocketing.")
        return None
    want = arg.strip().lower() or targets[0]
    target = want if want in targets else next((t for t in targets if want in t), want)
    if target not in targets:
        say(f"You can't pickpocket {an(target)} here. Targets: {', '.join(targets)}")
        return None
    lvl, xp, maxc, dmg = PICKPOCKET[target]
    if p.lvl("thieving") < lvl:
        say(f"You need thieving level {lvl} to pickpocket the {target}.")
        return None
    who = target if target[0].isupper() else f"the {target}"
    if random.random() < pocket_chance(p, lvl):
        twice = random.random() < rogue_share(p)
        got = pocket_loot(target, maxc, 2 if twice else 1)
        for item, n in got.items():
            p.add(item, n)
            if item in RARE_POCKETS:
                log_loot(p, item, n, target)
        loot = ", ".join(f"{n:,} {item}" if n > 1 else item for item, n in got.items())
        say(
            f"You slip a hand into {who}'s pocket and lift {loot}." + (" Twice!" if twice else ""),
            "bgreen",
        )
        p.gain_xp("thieving", xp)
        return True
    p.hp = max(0, p.hp - dmg)
    say(
        f"{who[0].upper()}{who[1:]} catches you! You're stunned for {dmg} damage. "
        f"(HP: {max(p.hp, 0)}/{p.max_hp})",
        "bred",
    )
    if p.hp <= 0:
        handle_death(p)
    return False


#: what pockets hold besides coins: {who: [(item, fewest, most, chance)]}
POCKETS: dict[str, list[tuple[str, int, int, float]]] = {}
#: who carries exactly one thing: one of these, by weight
ONE_OF: dict[str, list[tuple[str, float]]] = {}
RARE_POCKETS: dict[str, tuple[str, float]] = {}  # item -> (who, chance), for the log
ROGUE = {"mask": "head", "top": "body", "trousers": "legs", "gloves": "gloves", "boots": "boots"}


def rogue_pieces(p: Player) -> int:
    return sum(p.equipment.get(slot) == f"rogue {piece}" for piece, slot in ROGUE.items())


def rogue_share(p: Player) -> float:
    """How often a pocket gives twice. Always, with the whole outfit."""
    n = rogue_pieces(p)
    return 1.0 if n == len(ROGUE) else 0.15 * n


def pocket_chance(p: Player, level: int) -> float:
    quiet = 1.05 if p.equipment.get("gloves") == "gloves of silence" else 1
    cape = 1.1 if cape_perk(p, "thieving") else 1
    return clamp(0.5 + (p.lvl("thieving") - level) * 0.02, 0.4, 0.95) * cape * quiet


def pocket_loot(target: str, most_coins: int, times: int) -> dict[str, int]:
    got: dict[str, int] = {}
    if most_coins:
        got["coins"] = random.randint(1, most_coins) * times
    if target in ONE_OF:
        rows = ONE_OF[target]
        got[random.choices([i for i, _w in rows], [w for _i, w in rows])[0]] = times
    for item, low, high, chance in POCKETS.get(target, []):
        if random.random() < chance:
            got[item] = random.randint(low, high) * times
    return got


# --- Thieving stalls ---------------------------------------------------------
# stall -> (thieving level, xp, [(loot, weight), ...])
STALLS: dict[str, tuple[int, float, list[tuple[str, float]]]] = {
    "tea stall": (5, 16, [("cup of tea", 1.0)]),
    "baker's stall": (20, 24, [("bread", 0.7), ("cake", 0.3)]),
    "silk stall": (35, 48, [("silk", 1.0)]),
    "gem stall": (
        75,
        160,
        [
            ("uncut sapphire", 0.55),
            ("uncut emerald", 0.30),
            ("uncut ruby", 0.12),
            ("uncut diamond", 0.03),
        ],
    ),
}


@command("steal", repeats=True)
def cmd_steal(p: Player, arg: str) -> bool | None:
    if not p.members:
        say("Thieving is a members skill. Type 'membership' to unlock it.", "bmagenta")
        return None
    stalls = ROOMS[p.location].get("stalls", [])
    if not stalls:
        say("There are no stalls to steal from here.")
        return None
    want = arg.strip().lower()
    stall = next((s for s in stalls if want and want in s), None if want else stalls[0])
    if not stall:
        say(f"No such stall. Here: {', '.join(stalls)}")
        return None
    lvl, xp, loot = STALLS[stall]
    if p.lvl("thieving") < lvl:
        say(f"You need thieving level {lvl} for the {stall}.", "byellow")
        return None
    say("You wait for the stallkeeper to look away...")
    if random.random() < gather_chance(p.lvl("thieving"), lvl) * (
        1.1 if cape_perk(p, "thieving") else 1
    ):
        item = random.choices([i for i, _ in loot], weights=[w for _, w in loot])[0]
        p.add(item)
        say(f"You swipe {item} from the {stall}!", "purple")
        p.gain_xp("thieving", xp)
        return True
    dmg = min(random.randint(1, 3), max(0, p.hp - 1))  # guards won't kill you
    p.hp -= dmg
    say(f"A guard spots you and clubs you for {dmg}! You stumble away, stunned.", "bred")
    return False

"""Thieving."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player, cape_perk
from onlyrunes.core.tables import PICKPOCKET, ROOMS, command
from onlyrunes.core.term import clamp, say
from onlyrunes.systems.combat.defeat import handle_death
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
    target = arg.strip().lower() or targets[0]
    if target not in targets:
        say(f"You can't pickpocket a {target} here. Targets: {', '.join(targets)}")
        return None
    lvl, xp, maxc, dmg = PICKPOCKET[target]
    if p.lvl("thieving") < lvl:
        say(f"You need thieving level {lvl} to pickpocket the {target}.")
        return None
    chance = clamp(0.5 + (p.lvl("thieving") - lvl) * 0.02, 0.4, 0.95) * (
        1.1 if cape_perk(p, "thieving") else 1
    )
    if random.random() < chance:
        coins = random.randint(1, maxc)
        p.add("coins", coins)
        say(f"You slip a hand into the {target}'s pocket and lift {coins} coins.", "bgreen")
        p.gain_xp("thieving", xp)
        return True
    else:
        p.hp = max(0, p.hp - dmg)
        say(
            f"The {target} catches you! You're stunned for {dmg} damage. "
            f"(HP: {max(p.hp, 0)}/{p.max_hp})",
            "bred",
        )
        if p.hp <= 0:
            handle_death(p)
        return False


# ring effects live in: player_recoil (combat), ring_of_life (combat),
# cmd_smelt (forging), _roll_drops (wealth)

# --- Thieving stalls ---------------------------------------------------------
# stall -> (thieving level, xp, [(loot, weight), ...])
STALLS = {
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
    say(f"You wait for the stallkeeper to look away...")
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

"""Woodcutting and mining."""

from __future__ import annotations

import random

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROCKS, ROOMS, TREES, command
from onlyrunes.core.term import an, say
from onlyrunes.systems.skills.jewellery import GEM_CUT, cmd_cutgem, gem_uncut
from onlyrunes.systems.skills.nests import birds_nest
from onlyrunes.systems.skills.tools import ROCK_CHANCE, best_tool, gather_chance


# --- gathering ------------------------------------------------------------
@command("chop", "cut", repeats=True)
@extensible
def cmd_chop(p: Player, arg: str) -> bool | None:
    a = arg.strip().lower()
    if a and gem_uncut(a):  # 'cut sapphire' = gem cutting
        return cmd_cutgem(p, a)
    r = ROOMS[p.location]
    trees = r.get("trees", [])
    if not trees:
        say("No trees here.")
        return None
    tree = arg.strip().lower()
    if not tree:  # bare 'chop': best tree you can actually cut here
        can = [t for t in trees if p.lvl("woodcutting") >= TREES[t][1]]
        tree = max(can, key=lambda t: TREES[t][1]) if can else trees[0]
    if tree not in trees:
        say(f"No {tree} tree here. Available: {', '.join(trees)}")
        return None
    if not p.find_tool("axe"):
        say("You need an axe.")
        return None
    product, req, xp = TREES[tree]
    if p.lvl("woodcutting") < req:
        say(f"You need woodcutting level {req} to chop {tree}.")
        can = [t for t in trees if p.lvl("woodcutting") >= TREES[t][1]]
        if can:
            say("  (Here you can chop: " + ", ".join(can) + ".)", "grey")
        return None
    say(f"You swing your axe at the {tree}...")
    eff = p.lvl("woodcutting")
    if best_tool(p, "axe") == "dragon axe":
        eff += 3  # the dragon axe bites deeper
    if random.random() < gather_chance(eff, req):
        p.add(product)
        say(f"You get some {product}.")
        p.gain_xp("woodcutting", xp)
        if random.random() < 1 / 32:
            birds_nest(p)
        return True
    say("You fail to get any logs this time.")
    return False


@command("mine", repeats=True)
@extensible
def cmd_mine(p: Player, arg: str) -> bool | None:
    r = ROOMS[p.location]
    rocks = r.get("rocks", [])
    if not rocks:
        say("No rocks here.")
        return None
    rock = arg.strip().lower()
    if not rock:  # bare 'mine': best rock you can actually mine here
        can = [x for x in rocks if p.lvl("mining") >= ROCKS[x][1]]
        rock = max(can, key=lambda x: ROCKS[x][1]) if can else rocks[0]
    if rock not in rocks:
        say(f"No {rock} here. Available: {', '.join(rocks)}")
        return None
    if rock != "rune essence" and not p.find_tool("pickaxe"):
        say("You need a pickaxe.")
        return None
    product, req, xp = ROCKS[rock]
    if p.lvl("mining") < req:
        say(f"You need mining level {req} to mine {rock}.")
        can = [r2 for r2 in rocks if p.lvl("mining") >= ROCKS[r2][1]]
        if can:
            say("  (Here you can mine: " + ", ".join(can) + ".)", "grey")
        return None
    say(f"You swing your pickaxe at the {rock} rock...")
    eff = p.lvl("mining")
    if best_tool(p, "pickaxe") == "dragon pickaxe":
        eff += 3  # the dragon pickaxe bites deeper
    if random.random() < gather_chance(eff, req) * ROCK_CHANCE.get(rock, 1):
        if rock == "gem rock":  # Shilo's mine: every strike a gem
            product = random.choices(list(GEM_CUT), weights=[8, 5, 2, 1])[0]
        n = p.lvl("mining") // 10 + 1 if rock == "rune essence" else 1
        p.add(product, n)
        say(f"You manage to mine {f'{n} ' if n > 1 else 'some '}{product}.")
        p.gain_xp("mining", xp)
        if rock != "rune essence" and random.random() < 0.025:
            gem = random.choices(list(GEM_CUT), weights=[8, 5, 2, 1])[0]
            p.add(gem)
            say(f"Your pickaxe strikes something hard — {an(gem)}!", "bcyan")
        return True
    say("You only chip the rock.")
    return False

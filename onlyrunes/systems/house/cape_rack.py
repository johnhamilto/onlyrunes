"""What each skill cape does, and the rack at home that keeps capes working."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player, has_upgrade, racked
from onlyrunes.core.tables import command
from onlyrunes.core.term import banner, paint, say
from onlyrunes.core.xp import SKILLS

# A perk works while the cape is worn, or from anywhere once it hangs on the rack
# in your house.
CAPE_PERKS = {
    "attack": "special attacks cost 10% less energy",
    "strength": "+1 max melee hit",
    "defence": "works as a ring of life that does not break",
    "hitpoints": "each kill heals twice as much",
    "ranged": "works as Ava's accumulator",
    "prayer": "prayers drain 10% slower",
    "magic": "10% chance to keep the runes",
    "cooking": "you never burn food",
    "woodcutting": "10% chance of an extra log",
    "fishing": "10% chance of an extra fish",
    "firemaking": "bonfires last 50% longer",
    "crafting": "10% chance to keep the materials",
    "smithing": "smelting uses half the coal",
    "mining": "10% chance of an extra ore",
    "runecrafting": "10% more runes",
    "agility": "running costs 25% less energy",
    "herblore": "10% chance of an extra potion",
    "thieving": "10% better chance to succeed",
    "slayer": "10% more Slayer points",
    "farming": "10% more from every harvest",
    "fletching": "10% chance of double ammo",
    "construction": "10% chance to keep the planks",
    "hunter": "one more trap",
}


def some_more(n: int, share: float = 0.10) -> int:
    """A share of n, with the fraction as a chance."""
    whole = int(n * share + 1e-9)
    return whole + (random.random() < n * share - whole)


@command("rack")
def cmd_rack(p: Player, arg: str) -> bool | None:
    if not has_upgrade(p, "cape rack"):
        say("You need a cape rack in your house. ('upgrades cape rack' shows the cost)", "byellow")
        return None
    want = arg.strip().lower().replace(" cape", "")
    if not want:
        banner("Cape rack", color="gold", line_color="brown")
        for s in SKILLS:
            up = s in racked(p)
            print(
                "  "
                + paint(("✓ " if up else "  ") + f"{s:13}", "bgreen" if up else "grey")
                + paint(CAPE_PERKS[s], "bcyan" if up else "grey")
            )
        say(
            "  'rack all' hangs every skill cape you carry. 'unrack <skill>' takes one down.",
            "grey",
        )
        return None
    if p.location != "your_house":
        say("Your cape rack is at home.", "byellow")
        return None
    held = [
        s
        for s in SKILLS
        if p.has(f"{s} cape") and s not in racked(p) and (want == "all" or want in s)
    ]
    if not held:
        say(
            "You carry no skill cape to hang" + ("" if want == "all" else f" for '{want}'") + ".",
            "byellow",
        )
        return None
    for s in held:
        p.take(f"{s} cape")
    p.home["capes"] = [*racked(p), *held]
    say("On the rack: " + ", ".join(f"{s} ({CAPE_PERKS[s]})" for s in held) + ".", "gold")
    return True


@command("unrack")
def cmd_unrack(p: Player, arg: str) -> bool | None:
    want = arg.strip().lower().replace(" cape", "")
    if p.location != "your_house" or want not in racked(p):
        say(
            "Take down which cape? On the rack at home: " + (", ".join(racked(p)) or "none") + ".",
            "byellow",
        )
        return None
    p.home["capes"] = [s for s in racked(p) if s != want]
    p.add(f"{want} cape")
    say(f"You take the {want} cape down.")
    return True

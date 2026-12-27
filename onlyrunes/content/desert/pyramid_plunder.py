"""Pyramid Plunder: the 'plunder' command, its eight chambers and the pharaoh's sceptre."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import EFFECT_NOTES, add_item, command
from onlyrunes.core.term import an, say
from onlyrunes.systems.records.collection_log import log_loot
from onlyrunes.systems.skills.jewellery import GEM_CUT

# South of Nardah the desert ends in Sophanem, city of the dead. Its great
# pyramid is a thieving playground of eight ever-richer rooms — and an
# archaeologist's dig points to four diamonds, four guardians, and the
# pyramid of Jaldraocht, where Azzanadra's ANCIENT MAGICKS wait.

# --- pyramid plunder ---------------------------------------------------------
add_item(
    "pharaoh's sceptre", 250000, members=True, equip={"slot": "weapon", "amagic": 5, "dmagic": 3}
)
EFFECT_NOTES["pharaoh's sceptre"] = (
    "the golden prize of Pyramid Plunder — proof you robbed the dead blind"
)
PLUNDER_TIERS = [
    (21, 60),
    (31, 90),
    (41, 125),
    (51, 165),
    (61, 215),
    (71, 275),
    (81, 350),
    (91, 450),
]


@command("plunder", repeats=True)
def cmd_plunder(p: Player, arg: str) -> bool | None:
    if p.location != "plunder_pyramid":
        say("The Sophanem pyramid is where the plundering happens.", "grey")
        return None
    if p.lvl("thieving") < 21:
        say("You need thieving level 21 for even the first room.")
        return None
    tier = min(p.plunder_tier + 1, len(PLUNDER_TIERS))
    while tier > 1 and p.lvl("thieving") < PLUNDER_TIERS[tier - 1][0]:
        tier -= 1
    p.plunder_tier = tier
    req, xp = PLUNDER_TIERS[tier - 1]
    say(f"— Room {tier} of 8 —", "byellow", "bold")
    if random.random() < 0.25:
        dmg = min(random.randint(2, 6), max(0, p.hp - 1))
        p.hp -= dmg
        say(f"A snake strikes from an urn — it bites you for {dmg}!", "green")
    coins = random.randint(20 * tier, 90 * tier)
    p.add("coins", coins)
    say(f"You rifle the urns for {coins} coins.")
    if random.random() < 0.10:
        gem = random.choices(list(GEM_CUT), weights=[8, 5, 2, 1])[0]
        p.add(gem)
        say(f"Something glitters in the dust — {an(gem)}!", "bcyan")
    if tier == len(PLUNDER_TIERS) and random.random() < 0.04:
        p.add("pharaoh's sceptre")
        log_loot(p, "pharaoh's sceptre", 1, "pyramid plunder")
        say("Inside the golden sarcophagus lies the PHARAOH'S SCEPTRE!", "gold", "bold")
    p.gain_xp("thieving", xp)
    return True

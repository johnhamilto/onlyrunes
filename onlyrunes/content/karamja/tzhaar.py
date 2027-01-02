"""Obsidian gear for tokkul ('redeem'), and the tribesmen with poisoned spears."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTER_EFFECTS, Monster, add_mob, command
from onlyrunes.core.term import col, paint, say
from onlyrunes.systems.records.guide import ItemGuide, guide_rows

TOKKUL_SHOP = {
    "obsidian cape": 9000,
    "toktz-ket-xil": 12000,
    "toktz-xil-ak": 15000,
    "uncut onyx": 60000,
}


@command("redeem", "exchange")
def cmd_redeem(p: Player, arg: str) -> bool | None:
    if p.location != "mor_ul_rek":
        say("Only the TzHaar of Mor Ul Rek trade in tokkul.", "grey")
        return None
    want = arg.strip().lower()
    if not want:
        say("The TzHaar armoury (pay in tokkul — 'redeem <item>'):", "orange", "bold")
        for it, cost in TOKKUL_SHOP.items():
            say(f"  {col(it, 16)} {cost:,} tokkul", "grey")
        say(f"  (You carry {p.count('tokkul'):,} tokkul.)", "grey")
        return None
    match = next((it for it in TOKKUL_SHOP if want in it), None)
    if not match:
        say("The TzHaar shrugs: no such ware. ('redeem' lists the armoury.)")
        return None
    cost = TOKKUL_SHOP[match]
    if p.count("tokkul") < cost:
        say(
            f'TzHaar-Hur: "{cost:,} tokkul. You carry {p.count("tokkul"):,}. Go fight, JalYt."',
            "byellow",
        )
        return None
    p.take("tokkul", cost)
    p.add(match)
    say(f"You trade {cost:,} tokkul for the {match.upper()}.", "bgreen", "bold")
    return True


@guide_rows.listen(order=60)
def _guide_tokkul(guide: ItemGuide) -> None:
    for i, cost in TOKKUL_SHOP.items():
        guide.put(i, "get", f"'redeem {i}' in Mor Ul Rek, {cost:,} tokkul")
        guide.put("tokkul", "use", f"{i}: 'redeem {i}' in Mor Ul Rek, {cost:,}")


# --- jungle creatures + dragons -----------------------------------------------
def _tribes_poison(p: Player, m: Monster, dmg: int) -> None:
    if dmg > 0 and not p.poison and random.random() < 0.4:
        p.poison = 2
        print("  " + paint("The spear's coating burns — you are POISONED!", "green"))


add_mob(
    "tribesman",
    {
        "abonus": 10,
        "atktype": ["stab"],
        "att": 30,
        "cb": 32,
        "dstab": 15,
        "dslash": 15,
        "dcrush": 15,
        "dmagic": 5,
        "drange": 15,
        "def": 25,
        "hp": 32,
        "maxhit": 4,
        "str": 30,
        "weak": "slash",
    },
    [("bones", 1, 1, 1.0), ("coins", 5, 60, 0.6), ("grimy harralander", 1, 1, 0.15)],
    members=True,
    rank="medium",
)
MONSTER_EFFECTS["tribesman"] = _tribes_poison

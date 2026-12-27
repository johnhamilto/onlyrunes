"""The ring workbench: 'fuse' joins two rings into one, 'unfuse' parts them."""

from __future__ import annotations

import re

from onlyrunes.core.parsing import pick_boss
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, command
from onlyrunes.core.term import say
from onlyrunes.systems.house.upgrades import FUSE_COST, need_home


@command("fuse")
def cmd_fuse(p: Player, arg: str) -> None:
    if need_home(p, "ring workbench"):
        return
    rings = [
        i
        for i in p.inventory
        if i != "fused ring" and (ITEMS.get(i, {}).get("equip") or {}).get("slot") == "ring"
    ]
    parts = [
        x.strip() for x in re.split(r"\s+(?:with|and|to)\s+|\s*[,+]\s*", arg.lower()) if x.strip()
    ]
    picks = [ring for x in parts if (ring := pick_boss(x, rings))]
    if len(parts) != 2 or len(picks) != 2 or picks[0] == picks[1]:
        say(
            "'fuse <ring> with <ring>': two different rings from your pack, for "
            f"{FUSE_COST:,} coins. You carry: " + (", ".join(rings) or "none") + ".",
            "grey",
        )
        return
    if p.home["fused"]:
        say("You already have a fused ring. 'unfuse' it first.", "byellow")
        return
    if not p.has("coins", FUSE_COST):
        say(f"Fusing costs {FUSE_COST:,} coins.", "byellow")
        return
    p.take("coins", FUSE_COST)
    for i in picks:
        p.take(i)
    p.home["fused"] = picks
    p.add("fused ring")
    say(f"The {picks[0]} and the {picks[1]} close into one. 'equip fused ring'.", "gold", "bold")


@command("unfuse")
def cmd_unfuse(p: Player, _a: str) -> None:
    if need_home(p, "ring workbench"):
        return
    rings = p.home["fused"]
    if not rings:
        say("You have no fused ring.", "grey")
        return
    if p.equipment.get("ring") == "fused ring":
        p.equipment["ring"] = None
    p.inventory.pop("fused ring", None)
    p.bank.pop("fused ring", None)
    for i in rings:
        p.add(i)
    p.home["fused"] = []
    say("The ring parts into " + " and ".join(rings) + ".", "bgreen")

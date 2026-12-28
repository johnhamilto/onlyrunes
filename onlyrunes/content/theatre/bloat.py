"""Pestilent Bloat: keep the pillar between you while he walks, and hit him when he drops."""

from __future__ import annotations

import random

from onlyrunes.content.art.theatre_of_blood import BLOAT_ART
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import say
from onlyrunes.systems.raids.scenes import layer_frames
from onlyrunes.systems.raids.signs import RAID_BOSSES, RaidBoss, big_hit, settle_sign, show_sign

ROUNDS, DOWN = 3, 4  # corners he turns before he drops, and the turns he lies there
_OTHER = {"left": "right", "right": "left"}
_SIDES = [("Go left", "left"), ("Go right", "right")]


def _flies(p: Player, m: Monster) -> None:
    p.poison = max(p.poison, 2)
    big_hit(p, m, 0.27, "He sees you, and the flies cover you")


def _stomp(p: Player, m: Monster) -> None:
    layer_frames((BLOAT_ART, "bred", "bold"))
    big_hit(p, m, 0.50, "He stamps, with you under his feet,")


def _corner(m: Monster) -> None:
    side = random.choice(tuple(_OTHER))
    say(f"Bloat comes round the pillar from the {side.upper()}.", "byellow", "bold")
    show_sign(
        m,
        f"He comes from the {side}. Keep the pillar between you",
        _SIDES,
        {_OTHER[side]},
        _flies,
        "You circle away. He does not see you.",
    )


def _turn(p: Player, m: Monster) -> None:
    if m.get("down"):
        m["down"] -= 1
        if m["down"] == 1:
            say("Bloat's feet twitch.", "byellow", "bold")
            moves = [("Back away", "back"), ("Go left", "left")]
            show_sign(m, "He is waking up", moves, {"back"}, _stomp, "The stamp misses you.")
        elif not m["down"]:
            settle_sign(p, m)
            m["walked"] = 0
            say("Bloat gets up and walks again.", "grey")
        return
    settle_sign(p, m)
    if p.hp <= 0:
        return
    if m.setdefault("walked", 0) >= ROUNDS:
        m["down"] = DOWN
        say("Bloat stops, sways and DROPS. Hit him now!", "bgreen", "bold")
        layer_frames((BLOAT_ART, "bgreen"), (BLOAT_ART, "grey", "dim"), delay=0.3)
        return
    m["walked"] += 1
    _corner(m)


def _hide(p: Player, m: Monster, dealt: int) -> int:
    if m.get("down"):
        return dealt * 2
    m["told"] = True
    say("  He is walking, and his hide turns most of the blow.", "grey")
    return -(-dealt // 4)


RAID_BOSSES["pestilent bloat"] = RaidBoss(_turn, hit=_hide)

"""The Maiden of Sugadinti: tides of blood, pools under your feet, and crawlers that heal her."""

from __future__ import annotations

from onlyrunes.content.art.theatre_of_blood import MAIDEN_ART
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import say
from onlyrunes.systems.raids.scenes import layer_frames
from onlyrunes.systems.raids.signs import (
    RAID_BOSSES,
    Count,
    RaidBoss,
    big_hit,
    count_turn,
    drop_signs,
    raid_strike,
    settle_sign,
    show_sign,
    start_count,
)

_MOVES = [("Step off", "step"), ("Hold your ground", "hold")]


def _fed(p: Player, m: Monster) -> None:
    healed = min(m["hp"] // 10, m["hp"] - m["cur"])
    m["cur"] += healed
    m["max_hit"] = int(m["max_hit"] * 1.12) + 1
    say(f"The crawlers reach her. She drinks {healed} and hits harder.", "bred", "bold")


def _crawlers(p: Player, m: Monster) -> None:
    drop_signs(m)
    say("NYLOCAS crawl out of the walls towards the Maiden, fat with blood.", "byellow", "bold")
    layer_frames((MAIDEN_ART, "bred"), (MAIDEN_ART, "purple", "bold"), delay=0.25)
    start_count(
        m,
        Count(
            "Crawlers", "Crush a crawler", "crush", 3, 2, "You crush one.", "None reach her.", _fed
        ),
    )


def _pool(p: Player, m: Monster) -> None:
    before = p.hp
    big_hit(p, m, 0.28, "The blood boils under you")
    m["cur"] = min(m["hp"], m["cur"] + max(0, before - p.hp))


def _turn(p: Player, m: Monster) -> None:
    if count_turn(p, m) or settle_sign(p, m):
        return
    m["n"] = m.get("n", 0) + 1
    if m["n"] % 3 == 0:
        say("Blood spreads across the floor, and pools around your feet.", "byellow", "bold")
        show_sign(m, "You stand in her blood", _MOVES, {"step"}, _pool, "It boils where you stood.")
        return
    raid_strike(
        p,
        m,
        "magic",
        1.0,
        "A tide of blood breaks over you",
        (MAIDEN_ART, "red"),
        (MAIDEN_ART, "bred", "bold"),
    )


RAID_BOSSES["the maiden"] = RaidBoss(_turn, [(x, _crawlers) for x in (0.7, 0.5, 0.3)])

"""Xarpus: bones that heal him, acid on the floor, and at the end a stare that hits back."""

from __future__ import annotations

import random

from onlyrunes.content.art.theatre_of_blood import XARPUS_ART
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
    lanes_sign,
    raid_strike,
    settle_sign,
    show_sign,
    start_count,
)


def _mended(p: Player, m: Monster) -> None:
    healed = min(m["hp"] // 7, m["hp"] - m["cur"])
    m["cur"] += healed
    say(f"The exhumed mend him: +{healed}.", "bred", "bold")


def _exhumed(p: Player, m: Monster) -> None:
    drop_signs(m)
    say("EXHUMED push up through the floor, and green light runs from them to Xarpus.", "byellow")
    start_count(
        m,
        Count(
            "Exhumed",
            "Stand on one",
            "cover",
            3,
            2,
            "You stand on one, and its light goes out.",
            "The light stops.",
            _mended,
        ),
    )


def _wakes(p: Player, m: Monster) -> None:
    drop_signs(m)
    m.update(stare=True, n=0)
    say(
        "Xarpus SCREAMS and rears up. He turns his head slowly, looking for whoever strikes him.",
        "bred",
        "bold",
    )
    layer_frames((XARPUS_ART, "green"), (XARPUS_ART, "bred", "bold"), delay=0.25)


def _caught(p: Player, m: Monster) -> None:
    big_hit(p, m, 0.48, "He is looking at you when you strike. Acid pours back")


def _turn(p: Player, m: Monster) -> None:
    if count_turn(p, m) or settle_sign(p, m):
        return
    m["n"] = m.get("n", 0) + 1
    if m.get("stare"):
        if m["n"] % 2:
            say("His eyes settle on YOU.", "byellow", "bold")
            hold = [("Hold still", "still")]
            show_sign(
                m, "He is looking at you. Do not strike", hold, {"still"}, _caught, "He looks away."
            )
        else:
            raid_strike(p, m, "ranged", 0.8, "Acid drips on you")
        return
    if m["n"] % 3 == 0:
        say("Acid arcs over the floor, and leaves one lane dry.", "byellow", "bold")
        lanes_sign(p, m, 3, "acid", 0.30, "The acid burns you", "You stand in the dry lane.")
        return
    dealt = raid_strike(
        p, m, "ranged", 1.0, "He spits acid", (XARPUS_ART, "green"), (XARPUS_ART, "bgreen", "bold")
    )
    if dealt and random.random() < 0.4:
        p.poison = max(p.poison, 4)
        say("  The acid is venomous.", "green")


RAID_BOSSES["xarpus"] = RaidBoss(_turn, [(0.75, _exhumed), (0.5, _exhumed), (0.27, _wakes)])

"""Sotetseg: two kinds of orb, a red ball to brace for, and a maze to remember."""

from __future__ import annotations

import random

from onlyrunes.content.art.theatre_of_blood import SOTETSEG_ART
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import say
from onlyrunes.systems.combat.attacks import hurt
from onlyrunes.systems.raids.scenes import layer_frames
from onlyrunes.systems.raids.signs import (
    RAID_BOSSES,
    RaidBoss,
    big_hit,
    cue_style,
    drop_signs,
    path_turn,
    raid_strike,
    settle_sign,
    show_sign,
    start_path,
)


def _maze(p: Player, m: Monster) -> None:
    drop_signs(m)
    say(
        "Sotetseg stamps, and you fall into the dark below. A red PATH lights up through the "
        "maze, one row at a time. Watch.",
        "byellow",
        "bold",
    )
    start_path(m, 4, 0.16, "The wrong tile burns you")


def _ball(p: Player, m: Monster) -> None:
    big_hit(p, m, 0.55, "The red ball catches you running")


def _turn(p: Player, m: Monster) -> None:
    if path_turn(p, m):
        return
    braced = m.get("tell") is not None
    if settle_sign(p, m):
        if braced and p.hp > 0:
            hurt(p, max(1, p.max_hp // 14), "Even braced, it leaves a mark.")
        return
    m["n"] = m.get("n", 0) + 1
    if m["n"] % 5 == 0:
        say("A RED BALL grows between his horns. It will find you wherever you go.", "bred", "bold")
        layer_frames((SOTETSEG_ART, "red"), (SOTETSEG_ART, "bred", "bold"), delay=0.25)
        moves = [("Brace", "brace"), ("Dash away", "dash")]
        show_sign(m, "The red ball is coming", moves, {"brace"}, _ball, "You take it square on.")
        return
    style = "ranged" if m.get("hun_style") == "ranged" else "magic"
    raid_strike(
        p,
        m,
        style,
        1.0,
        "A red orb bursts on you" if style == "magic" else "A grey orb slams into you",
        (SOTETSEG_ART, "grey"),
        (SOTETSEG_ART, "bred" if style == "magic" else "white", "bold"),
    )
    if random.random() < 0.4:
        other = "ranged" if style == "magic" else "magic"
        orb = "GREY orb (ranged)" if other == "ranged" else "RED orb (magic)"
        cue_style(m, other, f"Sotetseg weighs a {orb} in his claw.")


RAID_BOSSES["sotetseg"] = RaidBoss(_turn, [(0.66, _maze), (0.33, _maze)])

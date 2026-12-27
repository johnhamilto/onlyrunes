"""Zebak: spit, jaws, tidal waves and a roar."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.content.art.tombs_of_amascut import ZEBAK_ART, ZEBAK_OPEN, ZEBAK_ROAR
from onlyrunes.content.toa.state import path_level
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import paint, say
from onlyrunes.systems.raids.scenes import layer_frames
from onlyrunes.systems.raids.signs import (
    RAID_BOSSES,
    RaidBoss,
    big_hit,
    cue_style,
    lanes_sign,
    raid_strike,
    settle_sign,
    show_sign,
)
from onlyrunes.systems.raids.state import chosen


# --- Zebak: spit, jaws, tidal waves and a roar -------------------------------------------
def _zebak_special(p: Player, m: Monster) -> None:
    m.pop("tell", None)
    m["sp"] = m.get("sp", 0) + 1
    if m["sp"] % 2:
        need = 2 + chosen(p, "upset stomach")
        m["roar"] = {"left": need + 1, "need": need, "jugs": 0, "new": True}
        say(
            f"Zebak spits ACID over the floor behind three standing stones, and begins to "
            f"breathe in. Roll {need} jugs to wash the acid away, then hide behind a stone "
            "before he ROARS.",
            "byellow",
            "bold",
        )
        layer_frames((ZEBAK_ART, "green"), (ZEBAK_OPEN, "bgreen", "bold"), delay=0.25)
        _zebak_ask(m)
    else:
        m["waves"] = 2 + (path_level(p) >= 2)
        say("Zebak slams the water with his tail. TIDAL WAVES!", "bblue", "bold")
        layer_frames((ZEBAK_ART, "bblue"), (ZEBAK_OPEN, "bcyan", "bold"), delay=0.25)


def _zebak_ask(m: Monster) -> None:
    r = m["roar"]
    left = r["need"] - r["jugs"]
    m["tell"] = {
        "ask": f"He roars in {r['left']}. "
        + (f"Acid left: {left}" if left > 0 else "The ground behind the stone is clean"),
        "choices": [("Roll a jug", "jug"), ("Hide", "hide")],
        "safe": {"jug", "hide"},
        "bad": None,
        "good": "",
    }


def _zebak_roar(p: Player, m: Monster) -> Any:
    """One turn of the countdown. The last turn is the roar."""
    r = m["roar"]
    m.pop("tell", None)
    if p.combat is m:
        did = m.pop("answer", "")
    else:
        did = "" if random.random() < 0.06 else "jug" if r["jugs"] < r["need"] else "hide"
    if did == "jug":
        r["jugs"] += 1
        say("The jug bursts on a stone, and water washes the acid away.", "bcyan")
    r["left"] -= 1
    if r["left"] > 0:
        say(f"Zebak's chest swells. He roars in {r['left']}.", "byellow")
        return _zebak_ask(m)
    m["roar"] = None
    layer_frames(
        (ZEBAK_OPEN, "bgreen"), (ZEBAK_ROAR, "byellow"), (ZEBAK_ROAR, "bred", "bold"), delay=0.2
    )
    if did != "hide":
        big_hit(p, m, 0.60, "The ROAR throws you against the wall")
    elif r["jugs"] < r["need"]:
        p.poison = max(p.poison, 4)
        big_hit(p, m, 0.22 * (r["need"] - r["jugs"]), "You hide in the acid, and it burns")
    else:
        say("The roar breaks around the stone. You are safe behind it.", "bgreen", "bold")


def _zebak_bite(p: Player, m: Monster) -> None:
    m["bleed"] = 4
    big_hit(p, m, 0.30, "The jaws close on you. You are bleeding")


def _zebak_jaws(m: Monster) -> None:
    say("Zebak opens his jaws wide and leans in.", "byellow", "bold")
    layer_frames((ZEBAK_ART, "green"), (ZEBAK_OPEN, "bred", "bold"), delay=0.25)
    show_sign(
        m,
        "The jaws are open",
        [("Back away", "back"), ("Take cover", "cover")],
        {"back"},
        _zebak_bite,
        "The jaws snap shut on air.",
    )


def _zebak_spit(p: Player, m: Monster) -> None:
    """One or two hits of the style he showed, and perhaps a sign that the style changes."""
    style = "ranged" if m.get("hun_style") == "ranged" else "magic"
    rage = m["cur"] < m["hp"] * 0.25
    for _ in range(1 + (rage and random.random() < 0.6)):
        dealt = raid_strike(
            p,
            m,
            style,
            0.75 if rage else 1.0,
            {"magic": "A clay pot bursts into red orbs", "ranged": "A rock splinters over you"}[
                style
            ],
            (ZEBAK_ART, "green"),
            (ZEBAK_OPEN, "bred" if style == "magic" else "brown", "bold"),
        )
        if dealt and style == "magic" and chosen(p, "not just a head"):
            m["cur"] = min(m["hp"], m["cur"] + dealt)
            print("  " + paint(f"Your blood heals him for {dealt}.", "bred"))
        if p.hp <= 0:
            return
    if random.random() < 0.4:
        other = "ranged" if style == "magic" else "magic"
        cue_style(
            m,
            other,
            "Zebak rolls a red POT between his teeth (magic)."
            if other == "magic"
            else "Zebak crunches a ROCK between his teeth (ranged).",
        )


def _zebak_turn(p: Player, m: Monster) -> Any:
    if m.get("roar"):
        # it begins during your hit: his first turn only breathes in
        return None if m["roar"].pop("new", False) else _zebak_roar(p, m)
    settled = settle_sign(p, m)
    if p.hp <= 0:
        return None
    if m.get("waves"):
        m["waves"] -= 1
        say("A wall of water crosses the room, with one gap in it.", "bblue", "bold")
        lanes_sign(p, m, 3, "wave", 0.28, "The wave drags you under", "You slip through the gap.")
        return None
    if settled:
        return None
    m["n"] = m.get("n", 0) + 1
    if m["n"] % 4 == 0:
        _zebak_jaws(m)
    else:
        _zebak_spit(p, m)
    return None


RAID_BOSSES["zebak"] = RaidBoss(
    _zebak_turn, [(x, _zebak_special) for x in (0.85, 0.70, 0.55, 0.40)]
)

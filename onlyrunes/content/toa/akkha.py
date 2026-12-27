"""Akkha."""

from __future__ import annotations

import random

from onlyrunes.content.toa.art import (
    AKKHA_DEAD,
    AKKHA_SHADOW,
    ORBS1,
    ORBS2,
    ORBS3,
    SECTIONS,
    akkha_art,
    layer_frames,
    section_frame,
)
from onlyrunes.content.toa.state import invoked, path_level, raid_level
from onlyrunes.content.toa.tells import (
    RAID_BOSSES,
    RaidBoss,
    toa_big,
    toa_cue,
    toa_resolve,
    toa_strike,
    toa_tell,
    toa_ward,
)
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import bar_meter, paint, say, session

# --- Akkha: three stances, a memory test, four shadows, a last stand ---------------
AKKHA_CYCLE = ("melee", "ranged", "magic")
_AKKHA_WORDS = {
    "melee": "Akkha levels his SPEAR (melee), and guards against melee.",
    "ranged": "Akkha draws his BOW (ranged), and guards against ranged.",
    "magic": "Akkha raises his STAFF (magic), and guards against magic.",
}
_AKKHA_COLOR = {"melee": "bred", "ranged": "bgreen", "magic": "bblue"}


def _akkha_stance(m: Monster, style: str) -> None:
    m["guard"], m["autos"] = style, 0
    layer_frames((akkha_art(style), "grey"), (akkha_art(style), _AKKHA_COLOR[style], "bold"))
    toa_cue(m, style, _AKKHA_WORDS[style])


def _akkha_shadow(p: Player, m: Monster) -> None:
    m.pop("tell", None)
    say("Akkha steps back, and a SHADOW of him takes your blows!", "purple", "bold")
    layer_frames(
        (akkha_art(m["guard"]), "white"),
        (AKKHA_SHADOW, "purple"),
        (AKKHA_SHADOW, "bmagenta", "bold"),
        delay=0.2,
    )
    toa_ward(m, 0.06, "the shadow", _akkha_lit)


def _akkha_lit(p: Player, m: Monster) -> None:
    say("The shadow tears. Akkha stands in the light again.", "bgreen", "bold")
    layer_frames((AKKHA_SHADOW, "purple", "dim"), (akkha_art(m["guard"]), "bwhite"))


def _akkha_stand(p: Player, m: Monster) -> None:
    m.pop("tell", None)
    m.update(cur=int(m["hp"] * 0.2), stand=3, guard=None)
    say(
        "Akkha will not fall! He pours himself into light. THREE clean hits end it.", "gold", "bold"
    )
    layer_frames(
        (AKKHA_DEAD, "grey"),
        (akkha_art("magic"), "byellow"),
        (akkha_art("magic"), "bwhite", "bold"),
        delay=0.2,
    )


def _akkha_memory(p: Player, m: Monster) -> None:
    lights = [random.choice(SECTIONS)]
    while len(lights) < (6 if invoked(p, "feeling special") else 4):
        lights.append(random.choice([s for s in SECTIONS if s != lights[-1]]))
    ask = random.randrange(len(lights))
    nth = ("FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH")[ask]
    say(
        "MEMORY BLAST. Akkha vanishes, and the floor lights up one section at a time. Watch.",
        "byellow",
        "bold",
    )
    pairs = []
    for s in lights:
        pairs += [(section_frame(s), "byellow", "bold"), (section_frame(), "grey")]
    layer_frames(*pairs, delay=0.45, still="  Lights: " + ", ".join(lights))
    if not session.web:  # no moving pictures here: spell it out
        say("  " + ", ".join(lights), "byellow")
    toa_tell(
        m,
        f"Where did the {nth} light fall? Only that section is safe",
        [(s.capitalize(), f"stand {s}") for s in SECTIONS],
        {f"stand {lights[ask]}"},
        lambda p, m: toa_big(p, m, 0.42, f"The blast takes every section but the {lights[ask]}"),
        f"The {lights[ask]} stays dark, and you are standing in it.",
    )


def _akkha_orbs(p: Player, m: Monster) -> None:
    say("White orbs gather at your heels. They burst when you MOVE.", "byellow", "bold")
    layer_frames((ORBS1, "grey"), (ORBS2, "bwhite"), (ORBS1, "bwhite", "bold"))
    toa_tell(
        m,
        "Orbs wait for you to move",
        [("Step away", "step"), ("Dodge", "sidestep")],
        {""},
        lambda p, m: (
            layer_frames((ORBS3, "bwhite", "bold")),
            toa_big(p, m, 0.30, "The orbs burst around you"),
        ),
        "You hold your ground, and the orbs fade.",
    )


def _akkha_turn(p: Player, m: Monster) -> None:
    if m.get("stand"):
        m["hun_style"] = "magic"
        hit = min(25, random.randint(4, 14) + raid_level(p) // 40)
        layer_frames((ORBS1, "bwhite"), (ORBS3, "bwhite", "bold"))
        if random.random() < 0.7:
            p.hp -= hit
            print(
                "  "
                + paint(f"A white orb strikes for {hit}.", "bred")
                + "  "
                + paint("HP ", "white")
                + bar_meter(max(p.hp, 0), p.max_hp, 18)
            )
        else:
            print("  " + paint("The orbs fly wide.", "grey"))
        return
    if not m.get("shown"):
        m["shown"] = True
        _akkha_stance(m, "melee")
    if toa_resolve(p, m):
        _akkha_stance(m, AKKHA_CYCLE[(AKKHA_CYCLE.index(m["guard"]) + 1) % 3])
        return
    limit = 6 - invoked(p, "stay vigilant") - (path_level(p) >= 2)
    if m["autos"] < limit or m.get("ward"):
        m["autos"] += 1
        style = m["guard"]
        toa_strike(
            p,
            m,
            style,
            1.0,
            {
                "melee": "Akkha's spear sweeps low",
                "ranged": "Akkha's arrow flies",
                "magic": "Akkha's staff cracks with light",
            }[style],
        )
        return
    m["sp"] = m.get("sp", 0) + 1
    (_akkha_memory if m["sp"] % 2 else _akkha_orbs)(p, m)


RAID_BOSSES["akkha"] = RaidBoss(
    _akkha_turn, [(x, _akkha_shadow) for x in (0.8, 0.6, 0.4, 0.2)] + [(0, _akkha_stand)]
)

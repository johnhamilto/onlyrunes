"""The Wardens: the obelisk, the first warden and its core, the second warden and the storm."""

from __future__ import annotations

import random

from onlyrunes.content.art.tombs_of_amascut import (
    OBELISK_ART,
    SIPHON_ART,
    WARDEN_ART,
    WARDEN_BOTH,
    WARDEN_CORE,
    WARDEN_DEAD,
    WARDEN_LEFT,
    WARDEN_RIGHT,
)
from onlyrunes.content.toa.akkha import AKKHA_CYCLE
from onlyrunes.content.toa.scenes import layer_frames
from onlyrunes.content.toa.state import invoked
from onlyrunes.content.toa.tells import (
    RAID_BOSSES,
    RaidBoss,
    lanes_tell,
    toa_big,
    toa_cue,
    toa_resolve,
    toa_strike,
    toa_ward,
)
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import say

# --- the Wardens: obelisk, first warden and core, second warden ------------------------------
_SLAMS = ("left", "right", "middle")
_SLAM_ART = {"left": WARDEN_LEFT, "right": WARDEN_RIGHT, "middle": WARDEN_BOTH}


def _wardens_wake(p: Player, m: Monster) -> None:
    m.update(stage="first", n=0, guard="melee", hun_style="ranged")
    m["max_hit"] = int(m["max_hit"] * (1 + min(0.25, m.get("charge", 0) * 0.01)))
    say(
        "The obelisk goes dark, and the first WARDEN stands up. The longer it charged, the "
        "harder this one hits.",
        "gold",
        "bold",
    )
    layer_frames(
        (OBELISK_ART, "grey"), (WARDEN_ART, "grey"), (WARDEN_ART, "gold", "bold"), delay=0.25
    )


def _wardens_core(p: Player, m: Monster) -> None:
    m.pop("tell", None)
    m.update(core=5, guard=None, held=m["defence"], defence=-9)
    say(
        "The Warden falls to its knees and its CORE comes loose. Every blow lands, for "
        "double damage. Break it before it goes back!",
        "bcyan",
        "bold",
    )
    layer_frames(
        (WARDEN_ART, "gold"), (WARDEN_CORE, "gold"), (WARDEN_CORE, "bcyan", "bold"), delay=0.25
    )
    toa_ward(m, 0.12, "the core", _wardens_last)


def _wardens_last(p: Player, m: Monster) -> None:
    m.update(core=0, defence=m.pop("held"), stage="last", n=0, slam=0, pos="middle", guard=None)
    m["always"] = [("Go left", "left"), ("Go middle", "middle"), ("Go right", "right")]
    say(
        "The core breaks, and the second WARDEN wakes. Its fists come down in the same order "
        "every time. You are standing in the MIDDLE.",
        "gold",
        "bold",
    )
    layer_frames(
        (WARDEN_DEAD, "grey"), (WARDEN_ART, "purple"), (WARDEN_ART, "bmagenta", "bold"), delay=0.25
    )
    _warden_raises(m)


def _warden_raises(m: Monster) -> None:
    zone = _SLAMS[m["slam"] % 3]
    layer_frames((WARDEN_ART, "bmagenta"), (_SLAM_ART[zone], "bmagenta", "bold"), delay=0.2)


def _wardens_siphon(p: Player, m: Monster) -> None:
    m["siphon"] = {"left": 3, "need": 2, "new": True}
    say(
        "Three ENERGY SIPHONS rise from the floor and pull at the light in you. Smash two of "
        "them in three turns!",
        "byellow",
        "bold",
    )
    layer_frames((SIPHON_ART, "purple"), (SIPHON_ART, "bmagenta", "bold"), delay=0.25)
    _siphon_ask(m)


def _siphon_ask(m: Monster) -> None:
    s = m["siphon"]
    m["tell"] = {
        "ask": f"Smash {s['need']} more in {s['left']} turn{'s' * (s['left'] > 1)}",
        "choices": [("Smash a siphon", "smash")],
        "safe": {"smash"},
        "bad": None,
        "good": "",
    }


def _wardens_rage(p: Player, m: Monster) -> None:
    m.pop("tell", None)
    m.update(stage="storm", pos=None, cur=min(m["hp"], m["cur"] + m["hp"] // 5), always=[])
    say(
        "The Warden will not lie down. It drinks the last of the light, and RED LIGHTNING "
        "tears up the floor!",
        "bred",
        "bold",
    )
    layer_frames(
        (WARDEN_ART, "bmagenta"), (WARDEN_BOTH, "bred"), (WARDEN_BOTH, "bred", "bold"), delay=0.2
    )


def _bolts(p: Player, m: Monster) -> None:
    say("Lines of lightning crawl across the floor.", "byellow", "bold")
    lanes_tell(
        p, m, 3, "bolt", 0.30, "Lightning burns you", "The lightning runs past on both sides."
    )


def _phantom(p: Player, m: Monster, mult: float = 1.0) -> None:
    style = m.get("hun_style") if m.get("hun_style") in ("ranged", "magic") else "ranged"
    toa_strike(
        p,
        m,
        style,
        mult,
        "A bolt of divine light" if style == "magic" else "A stone fist breaks off and flies",
    )
    if random.random() < 0.35:
        other = "ranged" if style == "magic" else "magic"
        toa_cue(
            m,
            other,
            "The Warden's eyes glow (magic)."
            if other == "magic"
            else "The Warden's fists loosen (ranged).",
        )


def _obelisk_turn(p: Player, m: Monster) -> None:
    m["charge"] = m.get("charge", 0) + 1 + invoked(p, "ancient haste")
    m["hun_style"] = "magic"
    toa_strike(
        p,
        m,
        "magic",
        0.6,
        "The obelisk throws a spark",
        (OBELISK_ART, "gold"),
        (OBELISK_ART, "bcyan", "bold"),
    )


def _core_turn(m: Monster) -> None:
    """The core is loose for a few turns, then goes back and the fight repeats."""
    m["core"] -= 1
    if m["core"]:
        say(f"The core drifts back. {m['core']} turns left.", "byellow")
        return
    m.update(
        ward=0,
        defence=m.pop("held"),
        guard="melee",
        n=0,
        cur=min(m["hp"], m["cur"] + int(m["hp"] * 0.05)),
    )
    m["gates"].insert(0, (0.55, _wardens_core))
    say("The core slides home, and the Warden rises again.", "bred", "bold")


def _siphon_turn(p: Player, m: Monster) -> None:
    if m["siphon"].pop("new", False):
        return
    s = m["siphon"]
    m.pop("tell", None)
    did = m.pop("answer", "") if p.combat is m else ("smash" if random.random() < 0.85 else "")
    s["left"] -= 1
    if did == "smash":
        s["need"] -= 1
        say("A siphon shatters.", "bcyan")
    if s["need"] <= 0:
        m["siphon"] = None
        say("The pull stops.", "bgreen", "bold")
    elif s["left"] <= 0:
        m["siphon"] = None
        m["cur"] = min(m["hp"], m["cur"] + m["hp"] // 25)
        toa_big(p, m, 0.45, "The siphons drink your light")
    else:
        _siphon_ask(m)


def _storm_turn(p: Player, m: Monster, settled: bool) -> None:
    if settled:  # a gap between bolts to strike in
        _phantom(p, m)
    else:
        _bolts(p, m)


def _first_warden_turn(p: Player, m: Monster, settled: bool) -> None:
    if settled:
        return
    if m["n"] % 5 == 0:
        m["guard"] = AKKHA_CYCLE[(AKKHA_CYCLE.index(m["guard"]) + 1) % 3]
        say(f"The Warden's shield turns. It now guards against {m['guard'].upper()}.", "byellow")
    if m["n"] % (2 if invoked(p, "acceleration") else 3) == 0:
        _bolts(p, m)
    else:
        _phantom(p, m)


def _last_warden_turn(p: Player, m: Monster) -> None:
    """A slam on a fixed cycle, and light between slams."""
    if p.combat is m:
        went = m.pop("answer", "")
        if went in _SLAMS:
            m["pos"] = went
            say(f"You run to the {went}.", "bcyan")
    every = m["n"] % 3 if invoked(p, "overclocked") else m["n"] % 2
    if not (invoked(p, "insanity") or every):
        _phantom(p, m)
        return
    zone = _SLAMS[m["slam"] % 3]
    m["slam"] += 1
    if p.combat is not m and random.random() < 0.85:
        m["pos"] = next(z for z in _SLAMS if z != zone)
    if m["pos"] == zone:
        toa_big(p, m, 0.40, f"The fist comes down on the {zone}, on YOU,")
    else:
        say(f"The fist comes down on the {zone}. You are in the {m['pos']}.", "bgreen")
    _warden_raises(m)


def _wardens_turn(p: Player, m: Monster) -> None:
    stage = m.get("stage", "obelisk")
    m["n"] = m.get("n", 0) + 1
    if stage == "obelisk":
        _obelisk_turn(p, m)
    elif m.get("core"):
        _core_turn(m)
    elif m.get("siphon"):
        _siphon_turn(p, m)
    else:
        settled = toa_resolve(p, m)
        if p.hp <= 0:
            return
        if stage == "storm":
            _storm_turn(p, m, settled)
        elif stage == "first":
            _first_warden_turn(p, m, settled)
        else:
            _last_warden_turn(p, m)


RAID_BOSSES["the wardens"] = RaidBoss(
    _wardens_turn,
    [
        (0.82, _wardens_wake),
        (0.55, _wardens_core),
        (0.42, _wardens_siphon),
        (0.28, _wardens_siphon),
        (0.14, _wardens_siphon),
        (0.05, _wardens_rage),
    ],
)

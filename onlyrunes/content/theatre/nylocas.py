"""Nylocas Vasilias: his colour is the style he uses, and the only one that hurts him."""

from __future__ import annotations

import random

from onlyrunes.content.art.theatre_of_blood import NYLOCAS_ART
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import say
from onlyrunes.systems.combat.attacks import hurt
from onlyrunes.systems.raids.scenes import layer_frames
from onlyrunes.systems.raids.signs import RAID_BOSSES, RaidBoss, cue_style, raid_strike, raise_ward

COLOURS = {"melee": ("GREY", "white"), "ranged": ("GREEN", "bgreen"), "magic": ("BLUE", "bblue")}
_HITS = {
    "melee": "A grey leg stabs at you",
    "ranged": "A green spine flies",
    "magic": "A blue spark jumps",
}
STAY = 4  # turns between colours


def _swarm_dies(p: Player, m: Monster) -> None:
    say("The last of the small ones falls. Vasilias drops from the roof.", "bgreen", "bold")
    m["n"] = 0


def _swarm(p: Player, m: Monster) -> None:
    say("Vasilias climbs, and small NYLOCAS pour in for the pillars!", "byellow", "bold")
    layer_frames((NYLOCAS_ART, "grey"), (NYLOCAS_ART, "purple", "bold"), delay=0.25)
    raise_ward(m, 0.12, "the swarm", _swarm_dies)


def _colour(m: Monster) -> None:
    old = m.get("hue")
    m["hue"] = style = random.choice([s for s in COLOURS if s != old])
    word, paint_as = COLOURS[style]
    m["hun_style"] = None
    cue_style(m, style, f"Vasilias turns {word}: only {style} hurts him. 'wait' holds your blow.")
    layer_frames((NYLOCAS_ART, paint_as), (NYLOCAS_ART, paint_as, "bold"))


def _turn(p: Player, m: Monster) -> None:
    m["always"] = [("Wait", "wait")]
    m.pop("answer", None)
    if m.get("ward"):
        style = random.choice(tuple(COLOURS))
        raid_strike(p, m, style, 0.6, "A small nylocas bursts beside you")
        return
    m["n"] = m.get("n", 0) + 1
    if m["n"] % STAY == 1:
        _colour(m)
        return
    raid_strike(p, m, m["hue"], 1.0, _HITS[m["hue"]])


def _by_colour(p: Player, m: Monster, dealt: int) -> int:
    hue = m.get("hue")
    if m.get("ward") or not hue or p.style == hue:
        return dealt
    if p.combat is not m and random.random() < 0.85:
        return dealt  # an auto-fight changes gear in time, most of the time
    m["cur"] = min(m["hp"], m["cur"] + dealt)
    back = max(1, dealt // 2)
    hurt(p, back, f"He drinks your {p.style}: he heals {dealt}, and it stings you for {back}.")
    return 0


RAID_BOSSES["nylocas vasilias"] = RaidBoss(_turn, [(0.66, _swarm), (0.33, _swarm)], _by_colour)

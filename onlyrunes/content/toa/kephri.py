"""Kephri: fireballs, dung and eggs, in three rounds with a swarm between them."""

from __future__ import annotations

import random

from onlyrunes.content.art.tombs_of_amascut import (
    EGGS_ART,
    FIREBALL1,
    FIREBALL2,
    FIREBALL3,
    KEPHRI_ART,
    KEPHRI_BROOD,
    KEPHRI_WINGS,
)
from onlyrunes.content.toa.state import path_level
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import paint, say
from onlyrunes.systems.raids.scenes import layer_frames
from onlyrunes.systems.raids.signs import (
    RAID_BOSSES,
    RaidBoss,
    big_hit,
    raid_strike,
    raise_ward,
    settle_sign,
    show_sign,
)
from onlyrunes.systems.raids.state import chosen


# --- Kephri: three rounds with a swarm between them ------------------------------
def _kephri_swarm(p: Player, m: Monster) -> None:
    m.pop("tell", None)
    say(
        "Kephri folds under her wings and calls her SWARM. It shields and heals her until "
        "it is gone!",
        "byellow",
        "bold",
    )
    layer_frames(
        (KEPHRI_WINGS, "orange"),
        (KEPHRI_WINGS, "byellow", "bold"),
        (KEPHRI_BROOD, "teal"),
        (KEPHRI_BROOD, "bcyan", "bold"),
        delay=0.2,
    )
    raise_ward(m, 0.18 * (1.5 if chosen(p, "medic") else 1), "the swarm", _kephri_back)


def _kephri_back(p: Player, m: Monster) -> None:
    say("The swarm scatters and Kephri lands, exposed.", "bgreen", "bold")
    layer_frames((KEPHRI_BROOD, "grey", "dim"), (KEPHRI_WINGS, "orange"), (KEPHRI_ART, "byellow"))
    m["n"] = 0


def _kephri_dung(p: Player, m: Monster) -> None:
    p.frozen = True
    big_hit(p, m, 0.28, "The dung strike throws you across the room")


def _kephri_hatch(p: Player, m: Monster) -> None:
    m["agile"] = 6 if chosen(p, "lively larvae") else 3
    say("The dark eggs split. Agile scarabs run at you!", "bred", "bold")


def _kephri_burst(p: Player, m: Monster) -> None:
    big_hit(p, m, 0.30, "The pale egg bursts")


_KEPHRI_MOVES = [("Sidestep", "sidestep"), ("Smash the egg", "smash"), ("Back away", "back")]


def _scarab_strikes(p: Player, m: Monster) -> None:
    """While the swarm shields her, its scarabs attack and heal her."""
    m["n"] = m.get("n", 0) + 1
    style = ("ranged", "magic", "melee")[m["n"] % 3]
    m["hun_style"] = ("ranged", "magic", "melee")[(m["n"] + 1) % 3]
    raid_strike(p, m, style, 0.6, f"A {style} scarab strikes")
    heal = min(max(1, m["hp"] // 40), m["hp"] - m["cur"])
    m["cur"] += heal
    print("  " + paint(f"The swarm mends Kephri: +{heal}.", "bgreen"))


def _kephri_fireball(p: Player, m: Monster) -> None:
    m["hun_style"] = "magic"
    raid_strike(
        p,
        m,
        "magic",
        1.2 if chosen(p, "aerial assault") else 1.0,
        "A fireball lands on you",
        (FIREBALL1, "orange"),
        (FIREBALL2, "orange", "bold"),
        (FIREBALL3, "bred", "bold"),
    )


def _kephri_rolls_dung(m: Monster) -> None:
    say(
        "Flies begin to buzz around you. Kephri rears up and rolls something behind her.",
        "byellow",
        "bold",
    )
    layer_frames((KEPHRI_ART, "orange"), (KEPHRI_WINGS, "orange", "bold"))
    show_sign(
        m,
        "Flies buzz around you",
        _KEPHRI_MOVES,
        {"sidestep"},
        _kephri_dung,
        "The ball of dung rolls past.",
    )


def _kephri_lays_eggs(m: Monster) -> None:
    dark = random.random() < 0.5
    say(
        "Kephri lays a ring of eggs. The one at your feet is "
        + ("DARK, and something moves in it." if dark else "PALE, and it swells."),
        "byellow",
        "bold",
    )
    layer_frames((EGGS_ART, "grey"), (EGGS_ART, "purple" if dark else "bwhite", "bold"))
    show_sign(
        m,
        f"A {'dark' if dark else 'pale'} egg lies at your feet",
        _KEPHRI_MOVES,
        {"smash"} if dark else {"back"},
        _kephri_hatch if dark else _kephri_burst,
        "You smash it before it hatches." if dark else "It bursts behind you.",
    )


def _kephri_turn(p: Player, m: Monster) -> None:
    if m.get("agile"):
        m["agile"] -= 1
        bite = random.randint(2, 5)
        p.hp -= bite
        print("  " + paint(f"Agile scarabs bite for {bite}.", "bred"))
    if m.get("ward"):
        _scarab_strikes(p, m)
        return
    if settle_sign(p, m):
        return
    m["n"] = m.get("n", 0) + 1
    if m["n"] % (4 - (path_level(p) >= 2)):
        _kephri_fireball(p, m)
        return
    m["sp"] = m.get("sp", 0) + 1
    if m["sp"] % 2:
        _kephri_rolls_dung(m)
    else:
        _kephri_lays_eggs(m)


def _through_the_shell(p: Player, m: Monster, dealt: int) -> int:
    if p.style != "magic" or "fire" not in p.autocast:
        return dealt
    say("  Fire burns through the shell.", "orange")
    return int(dealt * 1.4)


RAID_BOSSES["kephri"] = RaidBoss(
    _kephri_turn, [(2 / 3, _kephri_swarm), (1 / 3, _kephri_swarm)], _through_the_shell
)

"""Ba-Ba: slam, rockfall, sarcophagus, and boulders down the slope."""

from __future__ import annotations

from onlyrunes.content.art.tombs_of_amascut import (
    BABA_ART,
    BABA_RAISED,
    BABA_SLAM,
    BABA_THROW,
    SARCOPHAGUS_ART,
)
from onlyrunes.content.toa.state import path_level
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import say
from onlyrunes.systems.raids.scenes import layer_frames
from onlyrunes.systems.raids.signs import (
    RAID_BOSSES,
    RaidBoss,
    big_hit,
    lanes_sign,
    raid_strike,
    settle_sign,
    show_sign,
)
from onlyrunes.systems.raids.state import chosen

# --- Ba-Ba: slam, rockfall, sarcophagus, and boulders down the slope -----------------
_BABA_MOVES = [("Back away", "back"), ("Take cover", "cover"), ("Hit the baboon", "baboon")]


def _baba_slope(p: Player, m: Monster) -> None:
    m.pop("tell", None)
    m["rolls"] = 2 + chosen(p, "boulderdash")
    say(
        "Ba-Ba throws you to the bottom of the slope, and climbs to the top. BOULDERS!",
        "byellow",
        "bold",
    )
    layer_frames((BABA_RAISED, "orange"), (BABA_SLAM, "bred", "bold"), delay=0.25)


def _baba_slam(p: Player, m: Monster) -> None:
    hard = 0.45 if chosen(p, "shaking things up") else 0.34

    def shockwave(p: Player, m: Monster) -> None:
        layer_frames((BABA_SLAM, "bred", "bold"))
        big_hit(p, m, hard, "The shockwave hits you")

    layer_frames((BABA_ART, "brown"), (BABA_RAISED, "orange", "bold"), delay=0.25)
    say(
        "Ba-Ba lifts both fists over her head. A cross of shadow spreads around her feet.",
        "byellow",
        "bold",
    )
    show_sign(
        m,
        "Both fists are up",
        _BABA_MOVES,
        {"back"},
        shockwave,
        "The floor cracks where you stood.",
    )


def _baba_rockfall(p: Player, m: Monster) -> None:
    layer_frames((BABA_ART, "brown"), (BABA_THROW, "orange", "bold"), delay=0.25)
    say(
        "Dust falls from the roof, and Ba-Ba weighs a rock in one hand. Rubble lies all "
        "around you.",
        "byellow",
        "bold",
    )
    show_sign(
        m,
        "A rock is about to fly",
        _BABA_MOVES,
        {"cover"},
        lambda p, m: big_hit(p, m, 0.30, "The rock hits you"),
        "The rock breaks on the rubble in front of you.",
    )


def _baba_sarcophagus(p: Player, m: Monster) -> None:
    layer_frames((SARCOPHAGUS_ART, "gold"), (SARCOPHAGUS_ART, "bred", "bold"), delay=0.25)
    say(
        "A baboon pulls at the lid of a sarcophagus by the wall. Something glows inside.",
        "byellow",
        "bold",
    )
    show_sign(
        m,
        "A baboon is opening a sarcophagus",
        _BABA_MOVES,
        {"baboon"},
        lambda p, m: big_hit(p, m, 0.32, "The sarcophagus opens and burns you"),
        "The baboon drops the lid and runs.",
    )


_BABA_SPECIALS = (_baba_slam, _baba_rockfall, _baba_sarcophagus)


def _baba_turn(p: Player, m: Monster) -> None:
    settled = settle_sign(p, m)
    if p.hp <= 0:
        return
    if m.get("rolls"):
        m["rolls"] -= 1
        say("Boulders come down the slope. One lane is open.", "byellow", "bold")
        lanes_sign(
            p, m, 4, "boulder", 0.34, "A boulder rolls over you", "The boulders thunder past."
        )
        return
    if settled:
        return
    m["n"] = m.get("n", 0) + 1
    if m["n"] % (3 - (path_level(p) >= 2)):
        m["hun_style"] = "melee"
        raid_strike(
            p, m, "melee", 1.0, "Ba-Ba swings a fist", (BABA_ART, "brown"), (BABA_THROW, "orange")
        )
        return
    m["sp"] = (m.get("sp", -1) + 1) % 3
    _BABA_SPECIALS[m["sp"]](p, m)


RAID_BOSSES["ba-ba"] = RaidBoss(_baba_turn, [(0.66, _baba_slope), (0.33, _baba_slope)])

"""Verzik Vitur in three acts: her shield, her spider legs, and her last dance."""

from __future__ import annotations

import random

from onlyrunes.content.art.theatre_of_blood import VERZIK_ART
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
    cue_style,
    drop_signs,
    lanes_sign,
    raid_strike,
    settle_sign,
    show_sign,
    start_count,
)

_STAFF = [("Take the Dawnbringer", "dawnbringer")]
_CUES = {
    "melee": "Verzik lowers her claws (melee).",
    "ranged": "Verzik draws back a leg to throw (ranged).",
    "magic": "Verzik's eyes burn green (magic).",
}
_HITS = {
    "melee": "Her claws rake you",
    "ranged": "A thrown spine hits you",
    "magic": "A green bolt hits you",
}


def _fed(p: Player, m: Monster) -> None:
    healed = min(m["hp"] // 9, m["hp"] - m["cur"])
    m["cur"] += healed
    say(f"The red nylocas reach her. She drinks {healed}.", "bred", "bold")


def _red_nylocas(p: Player, m: Monster) -> None:
    drop_signs(m)
    say("RED NYLOCAS drop from the roof and run to her.", "byellow", "bold")
    start_count(
        m,
        Count(
            "Red nylocas",
            "Crush a nylocas",
            "crush",
            3,
            2,
            "You crush one.",
            "None reach her.",
            _fed,
        ),
    )


def _second_act(p: Player, m: Monster) -> None:
    drop_signs(m)
    m.update(act=2, n=0, always=[], dawn=False)
    say(
        "Her shield breaks, and the Dawnbringer crumbles in your hands. Verzik rises on SPIDER "
        'LEGS. "Is that all?"',
        "bmagenta",
        "bold",
    )
    layer_frames((VERZIK_ART, "grey"), (VERZIK_ART, "bmagenta", "bold"), delay=0.25)


def _third_act(p: Player, m: Monster) -> None:
    drop_signs(m)
    m.update(act=3, n=0, hun_style="melee")
    say(
        'The legs give way. "Behold my true nature!" Verzik unfolds, twice as large.',
        "bred",
        "bold",
    )
    layer_frames(
        (VERZIK_ART, "purple"), (VERZIK_ART, "bred"), (VERZIK_ART, "bred", "bold"), delay=0.25
    )


def _tornado(p: Player, m: Monster) -> None:
    drop_signs(m)
    m.update(act=4, n=0)
    say("A purple TORNADO rises behind you. If it touches you, she heals.", "purple", "bold")


def _first_turn(p: Player, m: Monster) -> None:
    """On her throne, behind a shield. Only the Dawnbringer gets through it."""
    if m.pop("answer", "") == "dawnbringer" or p.combat is not m:
        m["dawn"] = True
    if m.get("dawn"):
        m["always"] = []
    elif not m.get("always"):
        m["always"] = _STAFF
        say(
            "Verzik sits on her throne behind a shield of light. A staff lies on the floor, the "
            "DAWNBRINGER.",
            "byellow",
            "bold",
        )
    if m["n"] % 4 == 0:
        say("Lightning gathers in both her hands.", "byellow", "bold")
        show_sign(
            m,
            "She is about to throw lightning",
            [("Hide behind a pillar", "hide"), ("Dash away", "dash")],
            {"hide"},
            lambda p, m: big_hit(p, m, 0.50, "The lightning finds you"),
            "The pillar takes the lightning.",
        )
        return
    raid_strike(p, m, "magic", 0.6, "A spark leaps from the throne")


def _second_turn(p: Player, m: Monster) -> None:
    beat = m["n"] % 4
    if beat == 1:
        say("Verzik throws bombs across the stage, and leaves one lane open.", "byellow", "bold")
        lanes_sign(p, m, 3, "boulder", 0.30, "The bomb goes off beside you", "The bombs miss.")
    elif beat == 3:
        say("Her front legs lift. You are close enough to kick.", "byellow", "bold")
        show_sign(
            m,
            "She is about to kick",
            [("Back away", "back"), ("Go under her", "under")],
            {"back"},
            lambda p, m: big_hit(p, m, 0.36, "The kick throws you across the stage"),
            "The kick meets air.",
        )
    else:
        raid_strike(p, m, "ranged", 0.8, "A spine flies from her leg")


def _webs(p: Player, m: Monster) -> None:
    say("Webs fall in sheets. One lane stays clear.", "byellow", "bold")
    lanes_sign(p, m, 4, "web", 0.34, "The web holds you while she strikes", "The webs miss you.")


def _pools(p: Player, m: Monster) -> None:
    say("The stage goes dark, and one YELLOW POOL of light is left.", "byellow", "bold")
    show_sign(
        m,
        "The dark is about to burst",
        [("Stand in the pool", "pool"), ("Take cover", "cover")],
        {"pool"},
        lambda p, m: big_hit(p, m, 0.55, "The dark bursts over you"),
        "The dark bursts all around the light, and not in it.",
    )


def _third_turn(p: Player, m: Monster) -> None:
    if m["n"] % 4 == 0:
        m["sp"] = m.get("sp", 0) + 1
        (_webs if m["sp"] % 2 else _pools)(p, m)
        return
    style = m.get("hun_style") or "melee"
    raid_strike(p, m, style, 1.0, _HITS[style])
    if random.random() < 0.45:
        other = random.choice([s for s in _HITS if s != style])
        cue_style(m, other, _CUES[other])


def _touched(p: Player, m: Monster) -> None:
    before = p.hp
    big_hit(p, m, 0.26, "The tornado takes you")
    m["cur"] = min(m["hp"], m["cur"] + max(0, before - p.hp))
    say("  She heals by as much.", "bred")


def _last_turn(p: Player, m: Monster) -> None:
    if m["n"] % 3 == 1:
        moves = [("Dash away", "dash"), ("Hold your ground", "hold")]
        show_sign(m, "The tornado is behind you", moves, {"dash"}, _touched, "It spins past you.")
    else:
        _third_turn(p, m)


_ACTS = {1: _first_turn, 2: _second_turn, 3: _third_turn, 4: _last_turn}


def _turn(p: Player, m: Monster) -> None:
    if count_turn(p, m) or settle_sign(p, m):
        return
    m["n"] = m.get("n", 0) + 1
    _ACTS[m.get("act", 1)](p, m)


def _through_the_shield(p: Player, m: Monster, dealt: int) -> int:
    if m.get("act", 1) > 1:
        return dealt
    if m.get("dawn"):
        return max(dealt, random.randint(16, 28))
    say("  Her shield drinks most of it. ('dawnbringer' takes the staff)", "grey")
    return -(-dealt // 5)


RAID_BOSSES["verzik vitur"] = RaidBoss(
    _turn,
    [
        (0.78, _second_act),
        (0.60, _red_nylocas),
        (0.48, _third_act),
        (0.32, _red_nylocas),
        (0.14, _tornado),
    ],
    _through_the_shield,
)

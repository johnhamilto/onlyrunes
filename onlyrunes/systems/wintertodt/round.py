"""One round against the Wintertodt: the cold, the brazier, and the signs it gives.

Every action takes a turn. Then the cold bites, and every third turn it shows what it is
about to do: the next turn is for your answer."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import say
from onlyrunes.systems.character.food import autoeat_bite
from onlyrunes.systems.combat.conditions import Condition, foe_conditions

PRISON, CAMP = "wintertodt_prison", "wintertodt_camp"
LEVEL = 50
ENERGY = 100
SIGN_EVERY = 3
WARM_CLOTHES = (
    "pyromancer hood",
    "pyromancer garb",
    "pyromancer robe",
    "pyromancer boots",
    "warm gloves",
    "bruma torch",
)
#: Old School's points for fuel. There, lighting and repairing give 25: here the right answer
#: to a sign does, and mending what you let happen gives little.
POINTS = {"root": 10, "kindling": 25, "answer": 25, "mend": 5}
Round = dict[str, Any]


@dataclass(frozen=True)
class Sign:
    text: str
    answer: str
    good: str
    bad: str


SIGNS = {
    "snow": Sign(
        "Snow piles up on the ledge right above you.",
        "step",
        "You step aside, and a ton of snow lands where you stood.",
        "The snow comes down on you. Half of what you carry for the fire is buried.",
    ),
    "wind": Sign(
        "The wind turns. The flames of your brazier lie flat.",
        "feed",
        "You feed the fire, and it stands up again.",
        "Your brazier goes out.",
    ),
    "ice": Sign(
        "Ice creeps up the legs of your brazier, and the metal groans.",
        "repair",
        "You knock the ice off and brace the legs.",
        "The brazier breaks, and throws burning splinters at you.",
    ),
    "fall": Sign(
        "The pyromancer beside you drops to his knees, blue in the face.",
        "lift",
        "You pull him up and push him at the fire. He nods.",
        "He stays down. There is one fire less against the cold.",
    ),
}


def new_round() -> Round:
    return {
        "name": "the Wintertodt",
        "contest": "wintertodt",
        "hp": ENERGY,
        "cur": ENERGY,
        "points": 0,
        "roots": 0,
        "kindling": 0,
        "lit": True,
        "broken": False,
        "down": 0,  # pyromancers out of the fight, of three
        "turn": 0,
        "sign": "",
    }


def warm_pieces(p: Player) -> int:
    """At most four count, as in Old School."""
    return min(4, sum(item in WARM_CLOTHES for item in p.equipment.values()))


def cold(p: Player, r: Round) -> int:
    """Hitpoints lost to the cold this turn: a share of your own, less when you dress for it."""
    share = 0.035 + (0 if r["lit"] else 0.025) + 0.012 * r["down"]
    share *= (1 - 0.1 * warm_pieces(p)) * (0.85 if p.bonfire else 1)
    bite: float = p.max_hp * share * random.uniform(0.7, 1.3)
    return max(1, round(bite))


def _hurt(p: Player, share: float) -> int:
    dmg = max(2, round(p.max_hp * share * random.uniform(0.85, 1.15)))
    p.hp = max(0, p.hp - dmg)
    return dmg


def _ignored(p: Player, r: Round, kind: str) -> None:
    sign = SIGNS[kind]
    if kind == "wind":
        r["lit"] = False
        say(sign.bad, "bred")
        return
    if kind == "fall":
        r["down"] += 1
        say(sign.bad, "bred")
        return
    if kind == "snow":
        r["roots"], r["kindling"] = r["roots"] // 2, r["kindling"] // 2
    else:
        r.update(broken=True, lit=False)
    say(f"{sign.bad} ({_hurt(p, 0.14)} damage)", "bred")


def _next_sign(r: Round) -> str:
    kinds = ["snow"]
    if r["lit"]:
        kinds += ["wind", "wind", "ice"]
    if r["down"] < 3:
        kinds.append("fall")
    return random.choice([k for k in kinds if k != r.get("last")] or kinds)


def after_turn(p: Player, did: str) -> None:
    """The Wintertodt's half of the turn. `did` is the word for what you did."""
    r = p.contest
    assert r
    r["turn"] += 1
    kind = r.pop("sign", "")
    if kind:
        r["last"] = kind
        if did == SIGNS[kind].answer:
            say(SIGNS[kind].good, "bgreen")
            r["points"] += POINTS["answer"]
        else:
            _ignored(p, r, kind)
    bite = cold(p, r)
    p.hp = max(0, p.hp - bite)
    r["cur"] = max(0, r["cur"] - 0.5 * (3 - r["down"]) * 0.8)
    if p.hp <= 0:
        _dragged_out(p)
        return
    if r["cur"] <= 0:
        return  # the caller ends the round
    say(f"The cold bites for {bite}.", "grey")
    if r["turn"] % SIGN_EVERY == 0:
        r["sign"] = _next_sign(r)
        say(SIGNS[r["sign"]].text, "byellow", "bold")
    elif p.autoeat and p.hp <= p.max_hp * 0.4 and autoeat_bite(p):
        after_turn(p, "eat")


def _dragged_out(p: Player) -> None:
    p.contest, p.hp, p.location = None, max(1, p.max_hp // 10), CAMP
    say(
        "You cannot feel your hands. Somebody drags you out through the doors, and the round "
        "goes on without you. You keep everything but your points.",
        "bred",
        "bold",
    )


@foe_conditions.listen(order=0)
def _how_it_stands(p: Player, m: Monster, out: list[Condition]) -> None:
    if m.get("contest") != "wintertodt":
        return
    fire = (
        "brazier broken" if m["broken"] else "your fire is lit" if m["lit"] else "your fire is out"
    )
    out.append((fire, "" if m["lit"] else "good"))
    if m["down"]:
        out.append((f"{m['down']} pyromancer{'s' * (m['down'] > 1)} down", "good"))
    out.append((f"{m['points']} points", ""))
    carried = [f"{m[k]} {k}" for k in ("roots", "kindling") if m[k]]
    if carried:
        out.append((", ".join(carried), ""))

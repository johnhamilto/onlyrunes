"""What is affecting you and your enemy: the short words under the two health bars.

A feature with an effect of its own listens to `your_conditions` or `foe_conditions` and adds
(words, tone). Show only what the game has already told: a boss's next move stays its own."""

from __future__ import annotations

from onlyrunes.core.hooks import Event
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster

#: (words, tone): "prayer", "good" for whom it is about, "bad" for them, or "" for a plain fact
Condition = tuple[str, str]
your_conditions: Event[[Player, list[Condition]]] = Event()
foe_conditions: Event[[Player, Monster, list[Condition]]] = Event()

_POTIONS = {"fire": "antifire", "superfire": "super antifire", "poison": "antipoison"}


def conditions_of_player(p: Player) -> list[Condition]:
    out: list[Condition] = []
    your_conditions(p, out)
    return out


def conditions_of_foe(p: Player, m: Monster) -> list[Condition]:
    out: list[Condition] = []
    foe_conditions(p, m, out)
    return out


@your_conditions.listen(order=0)
def _harm(p: Player, out: list[Condition]) -> None:
    if p.poison > 0:
        out.append((f"poisoned ({p.poison})", "bad"))
    if p.frozen:
        out.append(("frozen", "bad"))
    out += [(f"{skill} -{n}", "bad") for skill, n in p.stat_drain.items() if n > 0]


@your_conditions.listen(order=10)
def _prayers(p: Player, out: list[Condition]) -> None:
    out += [(name.replace("protect from", "protect"), "prayer") for name in p.active_prayers]


@your_conditions.listen(order=20)
def _potions(p: Player, out: list[Condition]) -> None:
    boosts = {skill: n for skill, n in p.stat_boost.items() if n > 0}
    if boosts:  # 'stats' lists them one by one
        name = next(iter(boosts)) if len(boosts) == 1 else "boosted"
        out.append((f"{name} +{max(boosts.values())}", "good"))
    out += [(f"{_POTIONS.get(kind, kind)} ({n})", "good") for kind, n in p.potion_kills.items()]


@foe_conditions.listen(order=10)
def _weakened(p: Player, m: Monster, out: list[Condition]) -> None:
    if m.get("stunned"):
        out.append(("dazed", "bad"))
    start = m.get("start") or {}
    for stat, was in start.items():
        if m[stat] < was and not m.get("core"):
            out.append((f"{stat} -{was - m[stat]}", "bad"))


@foe_conditions.listen(order=30)
def _nature(p: Player, m: Monster, out: list[Condition]) -> None:
    if m.get("flying"):
        out.append(("flying", ""))
    if m.get("weakness"):
        out.append((f"weak to {m['weakness']}", ""))

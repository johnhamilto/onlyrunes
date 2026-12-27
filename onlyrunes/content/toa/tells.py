"""The fight engine."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from onlyrunes.content.toa.art import lane_frames, layer_frames
from onlyrunes.content.toa.state import invoked, raid_level
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import bar_meter, paint, say
from onlyrunes.systems.combat.formulas import accuracy, player_def_roll
from onlyrunes.systems.combat.monster_turn import player_recoil
from onlyrunes.systems.combat.status import end_monster_turn


@dataclass(frozen=True)
class RaidBoss:
    """What makes a boss of the Tombs: its turn, and what happens at each share of its health."""

    turn: Callable[..., Any]
    gates: list[tuple[float, Callable[..., Any]]]


RAID_BOSSES: dict[str, RaidBoss] = {}


def toa_big(p: Player, m: Monster, share: float, text: str) -> None:
    """Damage from a special you did not avoid: a share of your hitpoints."""
    dmg = max(
        1, int(p.max_hp * share * min(1.5, 1 + raid_level(p) * 0.001) * random.uniform(0.85, 1.15))
    )
    p.hp -= dmg
    print(
        "  "
        + paint(f"{text} for {dmg}!", "bred", "bold")
        + "  "
        + paint("HP ", "white")
        + bar_meter(max(p.hp, 0), p.max_hp, 18)
    )


def toa_strike(p: Player, m: Monster, style: str, mult: float, text: str, *frames: Any) -> int:
    """An ordinary attack: rolls to hit, and protection prayers help."""
    if frames:
        layer_frames(*frames)
    kind = {"melee": "crush"}.get(style, style)
    roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    if random.random() >= accuracy(roll, player_def_roll(p, kind)):
        print("  " + paint(f"{text}. It misses.", "grey"))
        return 0
    dmg = random.randint(1, max(1, int(m["max_hit"] * mult)))
    if p.prayer_protects(style):
        dmg = int(dmg * (0.6 if invoked(p, "quiet prayers") else 0.5))
    p.hp -= dmg
    print(
        "  "
        + paint(f"{text}: {dmg}.", "bred")
        + "  "
        + paint("HP ", "white")
        + bar_meter(max(p.hp, 0), p.max_hp, 18)
    )
    if p.hp > 0:
        player_recoil(p, m, dmg)
    return dmg


def toa_tell(
    m: Monster,
    ask: str,
    choices: list[tuple[str, str]],
    safe: set[str],
    bad: Callable[..., Any],
    good: str = "You avoid it.",
) -> None:
    """Show a sign. `choices` are (button, command); `safe` the commands that work,
    '' for anything that is not one of the choices."""
    m["tell"] = {"ask": ask, "choices": choices, "safe": safe, "bad": bad, "good": good}


def _toa_answer(p: Player, m: Monster, tell: dict[str, Any]) -> str:
    """What the player did about the sign. An auto-fight gets it right 85% of the
    time."""
    if p.combat is m:
        return m.pop("answer", "")
    wrong = [c for _l, c in tell["choices"] if c not in tell["safe"]] + (
        [] if "" in tell["safe"] else [""]
    )
    return random.choice(list(tell["safe"]) if random.random() < 0.85 else wrong)


def toa_resolve(p: Player, m: Monster) -> bool:
    """Settle the sign shown last turn. True if there was one."""
    tell = m.pop("tell", None)
    if not tell:
        return False
    if _toa_answer(p, m, tell) in tell["safe"]:
        say(tell["good"], "bgreen")
    else:
        tell["bad"](p, m)
    return True


def toa_cue(m: Monster, style: str, text: str) -> None:
    """Say which style comes next, so that a prayer can be ready."""
    if m.get("hun_style") != style:
        m["hun_style"] = style
        say(text, "byellow")


def toa_turn(p: Player, m: Monster) -> str | None:
    before = p.hp
    RAID_BOSSES[m["toa"]].turn(p, m)
    if m.get("bleed") and p.hp > 0:
        m["bleed"] -= 1
        p.hp -= 3
        print("  " + paint("You bleed for 3.", "bred"))
    lost = max(0, before - p.hp)
    if lost and invoked(p, "deadly prayers"):
        p.prayer_points = max(0, p.prayer_points - lost * 0.2)
    return end_monster_turn(p)


def toa_ward(m: Monster, share: float, name: str, ends: Callable[..., Any]) -> None:
    m.update(ward=max(8, int(m["hp"] * share)), ward_name=name, ward_ends=ends)


def lanes_tell(
    p: Player, m: Monster, lanes: int, thing: str, share: float, text: str, good: str
) -> None:
    safe = random.randint(1, lanes)
    color = {"boulder": "brown", "wave": "bblue", "bolt": "bred"}[thing]
    layer_frames(*[(f, color, "bold") for f in lane_frames(lanes, safe, thing)], delay=0.22)
    toa_tell(
        m,
        "Which lane is open?",
        [(f"Lane {n}", f"lane {n}") for n in range(1, lanes + 1)],
        {f"lane {safe}"},
        lambda p, m: toa_big(p, m, share, text),
        good,
    )

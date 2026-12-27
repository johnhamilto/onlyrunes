"""What an enemy can do with its turn.

An action is any function of (player, monster). Most are made here: an `Attack` holds
one attack as data, `moveset` picks between several, and `every`, `sometimes` and
`in_turn` combine actions. A boss with rules of its own writes a function, and calls
`strike`, `wound` or `hurt` for the damage."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass

from onlyrunes.core.animation import animate
from onlyrunes.core.hooks import Event, extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import live_meter, paint, say
from onlyrunes.systems.combat.auto_care import note_threat
from onlyrunes.systems.combat.formulas import accuracy, dragonfire_adjust, player_def_roll

Action = Callable[[Player, Monster], object]
Effect = Callable[[Player, Monster, int], object]  # the last is the damage that was done

#: (player, monster, damage): an enemy's own hit hurt you, and you are still standing
struck: Event[[Player, Monster, int]] = Event()


# --- damage ----------------------------------------------------------------------
def hp_bar(p: Player) -> str:
    return live_meter("HP ", p.hp, p.max_hp, 18)


def hurt(p: Player, dmg: int, text: str, *styles: str) -> None:
    """Take damage that is nobody's hit, such as a falling rock: nothing answers it."""
    p.hp -= dmg
    print("  " + paint(text, *(styles or ("bred",))) + hp_bar(p))


def wound(p: Player, m: Monster, dmg: int, text: str, *styles: str) -> None:
    """Take an enemy's own hit. Rings, spells and the like may answer it."""
    hurt(p, dmg, text, *styles)
    if dmg > 0 and p.hp > 0:
        struck(p, m, dmg)


def prayer_style(style: str) -> str:
    """The protection prayer that answers an attack: stab, slash and crush are melee."""
    return style if style in ("magic", "ranged") else "melee"


def lands(p: Player, m: Monster, style: str) -> bool:
    """Roll a monster's attack against the player's defence."""
    roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    return random.random() < accuracy(roll, player_def_roll(p, style))


@extensible
def soften(p: Player, style: str, dmg: int) -> int:
    """What is left of a hit after what you wear. Only armour with such an effect changes it."""
    return dmg


def strike(p: Player, m: Monster, style: str, hit: str, miss: str) -> int:
    """A plain hit of up to the monster's maximum. Returns the damage."""
    if not lands(p, m, style):
        print("  " + paint(miss, "grey"))
        return 0
    dmg = random.randint(0, m["max_hit"])
    if p.prayer_protects(prayer_style(style)):
        dmg = int(dmg * 0.5)
    dmg = soften(p, style, dmg)
    wound(p, m, dmg, f"{hit} for {dmg}.")
    return dmg


# --- one attack ------------------------------------------------------------------
@dataclass(frozen=True)
class Attack:
    """One attack: how it looks, how hard it hits and what else it does."""

    label: str = ""  # "<name> <verb> <label>!"; without a label nothing is announced
    verb: str = ""
    color: tuple[str, ...] = ()
    frames: Callable[[], list[str]] | None = None
    style: str = "crush"
    mult: float = 1.0  # of the monster's maximum hit
    weight: float = 1  # how often a moveset picks it
    dragonfire: bool = False  # shields and potions against dragonfire help
    effect: Effect | None = None
    always: bool = False  # the effect also follows a hit that did no damage
    hit: str = "It hits you"
    graze: str = "Its blow grazes you. (0)"
    miss: str = "You weather the blow."


def make_attack(p: Player, m: Monster, attack: Attack) -> None:
    """Announce it, roll to hit, take the damage, then let its effect follow."""
    if attack.frames:
        animate(attack.frames(), delay=0.12, center=True)
    if attack.label:
        say(f"{m['name'].title()} {attack.verb} {attack.label}!", *attack.color)
    if not lands(p, m, attack.style):
        print("  " + paint(attack.miss, "grey"))
        return
    most = m["max_hit"] and max(1, int(m["max_hit"] * attack.mult))
    dmg = random.randint(0, most)
    if attack.dragonfire:
        dmg = dragonfire_adjust(p, dmg)
    answer = prayer_style(attack.style)
    if attack.label:
        note_threat(m, answer, attack.mult)
    if p.prayer_protects(answer):
        dmg = int(dmg * 0.5)
    dmg = soften(p, attack.style, dmg)
    if dmg:
        wound(p, m, dmg, f"{attack.hit} for {dmg}.")
    else:
        hurt(p, 0, attack.graze, "grey")
    if attack.effect and (dmg or attack.always) and p.hp > 0 and m["cur"] > 0:
        attack.effect(p, m, dmg)


# --- combining actions -------------------------------------------------------------
def moveset(attacks: list[Attack]) -> Action:
    """Each turn one of these attacks, picked by weight."""
    weights = [attack.weight for attack in attacks]

    def act(p: Player, m: Monster) -> None:
        make_attack(p, m, random.choices(attacks, weights=weights)[0])

    return act


def every(turns: int, special: Action, otherwise: Action) -> Action:
    """The special on every so many turns, starting with that one."""

    def act(p: Player, m: Monster) -> None:
        (otherwise if m["turn"] % turns else special)(p, m)

    return act


def sometimes(
    chance: float,
    special: Action,
    otherwise: Action,
    when: Callable[[Player, Monster], bool] = lambda p, m: True,
) -> Action:
    """The special with this chance, on turns when it is possible at all."""

    def act(p: Player, m: Monster) -> None:
        chosen = when(p, m) and random.random() < chance
        (special if chosen else otherwise)(p, m)

    return act


def in_turn(*actions: Action) -> Action:
    """All of these in one turn, until somebody falls."""

    def act(p: Player, m: Monster) -> None:
        for action in actions:
            if p.hp > 0 and m["cur"] > 0:
                action(p, m)

    return act

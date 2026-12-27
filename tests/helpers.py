"""Players to test with, and short ways to type a command and read the answer."""

from __future__ import annotations

import contextlib
import io
import json
import random
from collections.abc import Callable, Iterator
from typing import Any

import pytest

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, ROOMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.records.achievements import ACHIEVEMENTS
from onlyrunes.web.api import web_autostep, web_command, web_room_actions

STYLE_COMMANDS = {"melee": "style slash", "ranged": "style ranged", "magic": "style magic"}
COMBAT_RUNES = ("air", "water", "earth", "fire", "mind", "chaos", "death", "blood")
Reply = dict[str, Any]


# --- what the game prints ---


def captured(function: Callable[..., Any], *args: Any) -> tuple[Any, str]:
    """The function's result, and everything it printed (without colors)."""
    with contextlib.redirect_stdout(io.StringIO()) as printed:
        result = function(*args)
    return result, strip_ansi(printed.getvalue())


def output(function: Callable[..., Any], *args: Any) -> str:
    return captured(function, *args)[1]


def quietly(function: Callable[..., Any], *args: Any) -> Any:
    return captured(function, *args)[0]


def flat(text: str) -> str:
    """The text on one line, so a match does not depend on where lines wrap."""
    return " ".join(text.split())


# --- typing commands ---


def do(p: Player, command: str) -> str:
    """Type a command in the terminal game."""
    return output(dispatch, p, command)


def send(p: Player, line: str) -> tuple[str, Reply]:
    """Type a command on the page: the text, and the whole reply."""
    reply = json.loads(web_command(p, line))
    return strip_ansi(reply["text"]), reply


def send_flat(p: Player, line: str) -> tuple[str, Reply]:
    text, reply = send(p, line)
    return flat(text), reply


def attempt(p: Player, line: str) -> tuple[str, bool]:
    """Type a command on the page: the text on one line, and whether it failed."""
    text, reply = send_flat(p, line)
    return text, reply["failed"]


def finish(p: Player, reply: Reply, limit: int = 500) -> tuple[list[Any], str, Reply]:
    """Let a run play on as the page does: the beats, the text and the last reply."""
    beats, text = [], ""
    while reply["auto"] and len(beats) < limit:
        beats.append(reply["beat"])
        reply = json.loads(web_autostep(p))
        text += strip_ansi(reply["text"])
    return beats, text, reply


def play_out(p: Player, line: str) -> tuple[str, bool]:
    """Type a command on the page and let its run end: all the text, and whether it failed."""
    text, reply = send(p, line)
    _beats, more, _last = finish(p, reply)
    return text + more, reply["failed"]


def buttons(p: Player) -> list[str]:
    """The commands of all buttons the page shows."""
    return [b["cmd"] for group in json.loads(web_room_actions(p)) for b in group["actions"]]


# --- players ---


def set_levels(p: Player, level: int) -> None:
    for skill in SKILLS:
        p.skills[skill] = XP_TABLE[level]
    p.hp, p.prayer_points = p.max_hp, p.prayer_max()


def kitted(room: str = "lumbridge_castle", level: int = 99, **items: int) -> Player:
    """A member with every skill at a level, the starting tools and these items."""
    p = Player("Tester")
    p.members, p.location = True, room
    set_levels(p, level)
    p.inventory.update({name.replace("_", " "): count for name, count in items.items()})
    return p


def player(room: str = "lumbridge_castle", level: int = 99, **items: int) -> Player:
    """As kitted(), but carrying only these items; has been everywhere and done every deed."""
    p = kitted(room, level)
    p.seen, p.achievements = set(ROOMS), list(ACHIEVEMENTS)
    p.inventory = {name.replace("_", " "): count for name, count in items.items()}
    return p


def wear_best(p: Player, style: str = "melee") -> None:
    """Put on the best gear for a style that this player may wear."""
    wear(p, *best_gear_for_style(style).values())


def wear(p: Player, *items: str) -> None:
    for item in items:
        p.add(item)
        output(p.equip_item, item, True)


def champion(style: str = "melee", room: str = "lumbridge_castle", food: str = "shark") -> Player:
    """Level 99 in everything, in the best gear for a style, with plenty of food."""
    p = kitted(room)
    wear_best(p, style)
    if style == "ranged" and p.equipment.get("ammo"):
        p.add(p.equipment["ammo"], 20000)
    if style == "magic":
        for rune in COMBAT_RUNES:
            p.add(f"{rune} rune", 5000)
    do(p, STYLE_COMMANDS[style])
    p.add(food, 1000)
    return p


def swordsman(weapon: str = "dragon scimitar", attack_type: str = "crush") -> Player:
    """Level 99 in everything, holding one weapon and wearing nothing else."""
    p = kitted()
    p.add(weapon)
    p.equip_item(weapon, silent=True)
    p.style, p.attack_type = "melee", attack_type
    return p


def finish_all_quests(p: Player) -> None:
    p.quests.update(dict.fromkeys(ALL_QUESTS, "complete"))


# --- fighting ---


def settle(p: Player, limit: int = 400) -> None:
    """Fight out whatever is attacking (an ambush on the road), so the test can go on."""
    for _ in range(limit):
        if p.combat is None or p.hp <= 0:
            return
        do(p, "attack")


def kill(p: Player, monster: str, limit: int = 400) -> bool:
    """Fight at full health every turn; True if it died."""
    do(p, f"fight {monster}")
    for _ in range(limit):
        if p.combat is None:
            return True
        p.hp = p.max_hp
        do(p, "attack")
    return p.combat is None


def fight(
    p: Player,
    monster: str,
    pray: str | None = None,
    food: str = "shark",
    eat_below: int = 60,
    limit: int = 600,
) -> tuple[bool, int]:
    """Fight as a careful player would (prayer potions are free): (won, turns)."""
    do(p, f"fight {monster}")
    turns = 0
    while p.combat is not None and p.hp > 0 and turns < limit:
        turns += 1
        if p.prayer_points < 12:
            p.prayer_points = p.prayer_max()
        if pray and not p.prayer_protects(pray):
            do(p, f"pray protect from {'missiles' if pray == 'ranged' else pray}")
            if p.prayer_protects(pray):
                continue
        do(p, f"eat {food}" if p.hp < eat_below and p.has(food) else "attack")
    return p.hp > 0 and p.combat is None, turns


def damage_shown(text: str) -> int:
    """The damage in 'You hit it for 12!', or 0 for a miss."""
    if "for " not in text or "glances" in text:
        return 0
    number = text.split("for ")[1].split("!")[0].split(".")[0]
    return int(number) if number.isdigit() else 0


def best_hit(p: Player, monster: Reply, swings: int = 300) -> int:
    """The hardest of many hits on a monster that is healed each time."""
    best = 0
    for _ in range(swings):
        monster["cur"] = monster["hp"]
        monster.pop("phase2", None)
        best = max(best, damage_shown(output(resolve_player_hit, p, monster)))
    return best


def training_target(monster: str) -> Reply:
    """One that cannot die: 10**9 hitpoints (its health bar needs both numbers)."""
    return new_monster(Player(), monster) | {"hp": 10**9, "cur": 10**9}


def damage_dealt(p: Player, foe: Reply, swings: int = 300) -> int:
    """The total of many swings at a training target."""
    before = foe["cur"]
    for _ in range(swings):
        output(resolve_player_hit, p, foe)
    return before - foe["cur"]


# --- luck ---


@contextlib.contextmanager
def rolls(value: float) -> Iterator[None]:
    """Every random.random() gives this: 0 is the best luck, near 1 the worst."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(random, "random", lambda: value)
        yield

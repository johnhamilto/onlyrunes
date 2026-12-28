"""Signs before a special attack and the answers to them, and the turn all raid bosses share."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import paint, say, session
from onlyrunes.systems.combat.attacks import hurt, lands, soften, wound
from onlyrunes.systems.raids.scenes import LANE_THINGS, lane_frames, layer_frames
from onlyrunes.systems.raids.state import raid_of


@dataclass(frozen=True)
class RaidBoss:
    """What makes a raid boss: its turn, what happens at each share of its health, and what
    it does to your hits: (player, monster, damage) -> what gets through."""

    turn: Callable[..., Any]
    gates: list[tuple[float, Callable[..., Any]]] = field(default_factory=list)
    hit: Callable[[Player, Monster, int], int] | None = None


RAID_BOSSES: dict[str, RaidBoss] = {}


def big_hit(p: Player, m: Monster, share: float, text: str) -> None:
    """Damage from a special you did not avoid: a share of your hitpoints."""
    kind = raid_of(p)
    scale = kind.big_hit_scale(p) if kind else 1.0
    dmg = max(1, int(p.max_hp * share * scale * random.uniform(0.85, 1.15)))
    hurt(p, dmg, f"{text} for {dmg}!", "bred", "bold")


def raid_strike(p: Player, m: Monster, style: str, mult: float, text: str, *frames: Any) -> int:
    """An ordinary attack: rolls to hit, and protection prayers help."""
    if frames:
        layer_frames(*frames)
    if not lands(p, m, "crush" if style == "melee" else style):
        print("  " + paint(f"{text}. It misses.", "grey"))
        return 0
    dmg = random.randint(1, max(1, int(m["max_hit"] * mult)))
    if p.prayer_protects(style):
        kind = raid_of(p)
        dmg = int(dmg * (kind.prayer_lets_through(p) if kind else 0.5))
    dmg = soften(p, style, dmg)
    wound(p, m, dmg, f"{text}: {dmg}.")
    return dmg


def show_sign(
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


def _answer_given(p: Player, m: Monster, tell: dict[str, Any]) -> str:
    """What the player did about the sign. An auto-fight gets it right 85% of the
    time."""
    if p.combat is m:
        return str(m.pop("answer", ""))
    wrong = [c for _l, c in tell["choices"] if c not in tell["safe"]] + (
        [] if "" in tell["safe"] else [""]
    )
    return str(random.choice(list(tell["safe"]) if random.random() < 0.85 else wrong))


def drop_signs(m: Monster) -> None:
    """Forget what it was about to do, for when a new part of the fight begins."""
    for key in ("tell", "count", "path"):
        m.pop(key, None)


def settle_sign(p: Player, m: Monster) -> bool:
    """Settle the sign shown last turn. True if there was one."""
    tell = m.pop("tell", None)
    if not tell:
        return False
    if _answer_given(p, m, tell) in tell["safe"]:
        say(tell["good"], "bgreen")
    else:
        tell["bad"](p, m)
    return True


def cue_style(m: Monster, style: str, text: str) -> None:
    """Say which style comes next, so that a prayer can be ready."""
    if m.get("hun_style") != style:
        m["hun_style"] = style
        say(text, "byellow")
    m["cue"] = style  # told, so it may be shown


def raid_turn(p: Player, m: Monster) -> None:
    """The turn of every raid boss, with what the raid adds to it."""
    before = p.hp
    RAID_BOSSES[m["name"]].turn(p, m)
    if m.get("bleed") and p.hp > 0:
        m["bleed"] -= 1
        p.hp -= 3
        print("  " + paint("You bleed for 3.", "bred"))
    kind = raid_of(p)
    if kind:
        kind.after_turn(p, max(0, before - p.hp))


def raise_ward(m: Monster, share: float, name: str, ends: Callable[..., Any]) -> None:
    m.update(ward=max(8, int(m["hp"] * share)), ward_name=name, ward_ends=ends)


def lanes_sign(
    p: Player, m: Monster, lanes: int, thing: str, share: float, text: str, good: str
) -> None:
    safe = random.randint(1, lanes)
    color = LANE_THINGS[thing][1]
    layer_frames(*[(f, color, "bold") for f in lane_frames(lanes, safe, thing)], delay=0.22)
    show_sign(
        m,
        "Which lane is open?",
        [(f"Lane {n}", f"lane {n}") for n in range(1, lanes + 1)],
        {f"lane {safe}"},
        lambda p, m: big_hit(p, m, share, text),
        good,
    )


# --- signs that take several turns ------------------------------------------------
@dataclass
class Count:
    """Do something a number of times before the turns run out."""

    ask: str  # "Crawlers left"
    label: str
    word: str
    turns: int
    need: int
    each: str  # said for every one that you do
    done: str
    fail: Callable[[Player, Monster], Any]
    new: bool = True  # it begins during your hit: the first turn only shows it


def start_count(m: Monster, count: Count) -> None:
    m["count"] = count
    _ask_count(m, count)


def _ask_count(m: Monster, count: Count) -> None:
    show_sign(
        m,
        f"{count.ask}: {count.need} to go, {count.turns} turn{'s' * (count.turns != 1)} left",
        [(count.label, count.word)],
        {count.word},
        count.fail,
        "",
    )


def count_turn(p: Player, m: Monster) -> bool:
    """One turn of the countdown, if there is one: True means that it was his whole turn."""
    count: Count | None = m.get("count")
    if not count:
        return False
    if count.new:
        count.new = False
        return True
    tell = m.pop("tell")
    count.turns -= 1
    if _answer_given(p, m, tell) == count.word:
        count.need -= 1
        say(count.each, "bcyan")
    if count.need <= 0:
        m["count"] = None
        say(count.done, "bgreen", "bold")
    elif count.turns <= 0:
        m["count"] = None
        count.fail(p, m)
    else:
        _ask_count(m, count)
    return True


PATH_TILES = ("left", "middle", "right")


def _path_frame(rows: int, lit: int, tile: str) -> str:
    """The floor of a maze, with one tile of one row alight."""
    edge = "+" + "-----+" * len(PATH_TILES)
    lines = [edge]
    for row in range(rows, 0, -1):
        cells = ["#####" if row == lit and name == tile else "     " for name in PATH_TILES]
        lines += ["|" + "|".join(cells) + f"| {row}", edge]
    return "\n".join(lines)


def start_path(m: Monster, rows: int, share: float, text: str) -> None:
    """A path lights up row by row, and goes dark. Then you walk it from memory."""
    tiles = [random.choice(PATH_TILES) for _ in range(rows)]
    pairs: list[Any] = []
    for row, tile in enumerate(tiles, 1):
        pairs += [
            (_path_frame(rows, row, tile), "bred", "bold"),
            (_path_frame(rows, 0, ""), "grey"),
        ]
    layer_frames(*pairs, delay=0.55, still="  The path: " + ", ".join(tiles))
    if not session.web:  # no moving pictures here: spell it out
        say("  " + ", ".join(tiles), "byellow")
    m["path"] = {"tiles": tiles, "at": 0, "share": share, "text": text, "new": True}
    _ask_path(m)


def _ask_path(m: Monster) -> None:
    path = m["path"]
    show_sign(
        m,
        f"Row {path['at'] + 1} of {len(path['tiles'])}. Which tile was lit?",
        [(f"Step {tile}", f"step {tile}") for tile in PATH_TILES],
        {f"step {path['tiles'][path['at']]}"},
        lambda p, m: big_hit(p, m, path["share"], path["text"]),
        "The tile holds.",
    )


def path_turn(p: Player, m: Monster) -> bool:
    """One row of the maze, if you are in one: True means that it was his whole turn."""
    path = m.get("path")
    if not path:
        return False
    if path.pop("new", False):
        return True
    settle_sign(p, m)
    path["at"] += 1
    if path["at"] < len(path["tiles"]):
        _ask_path(m)
    else:
        m["path"] = None
        say("You are out of the maze.", "bgreen", "bold")
    return True

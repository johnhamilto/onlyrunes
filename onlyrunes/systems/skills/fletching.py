"""Fletching: bows from logs, and arrows and bolts at the bench in your house."""

from __future__ import annotations

import random
from collections.abc import Callable

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, house_perk
from onlyrunes.core.tables import command
from onlyrunes.core.term import an, say
from onlyrunes.systems.house.upgrades import need_home

# logs: [(unstrung bow, level, xp)]
FLETCH_CUT: dict[str, list[tuple[str, int, float]]] = {
    # a plain shortbow is the level-1 entry point (like arrow shafts in OSRS) —
    # without it Fletching would be unstartable, no xp source below level 5
    "logs": [("shortbow (u)", 1, 5), ("longbow (u)", 10, 10)],
    "oak logs": [("oak shortbow (u)", 20, 16), ("oak longbow (u)", 25, 25)],
    "willow logs": [("willow shortbow (u)", 35, 33), ("willow longbow (u)", 40, 42)],
    "maple logs": [("maple shortbow (u)", 50, 50), ("maple longbow (u)", 55, 58)],
}
# unstrung bow: (bow, level, xp)
FLETCH_STRING: dict[str, tuple[str, int, float]] = {
    "shortbow (u)": ("shortbow", 1, 5),
    "longbow (u)": ("longbow", 10, 10),
    "oak shortbow (u)": ("oak shortbow", 20, 16),
    "oak longbow (u)": ("oak longbow", 25, 25),
    "willow shortbow (u)": ("willow shortbow", 35, 33),
    "willow longbow (u)": ("willow longbow", 40, 42),
    "maple shortbow (u)": ("maple shortbow", 50, 50),
    "maple longbow (u)": ("maple longbow", 55, 58),
}


def _say_bows(p: Player) -> None:
    """The bows that the materials and level at hand allow."""
    level = p.lvl("fletching")
    bows = [
        unstrung
        for logs, cuts in FLETCH_CUT.items()
        for unstrung, lvl, _xp in cuts
        if p.has("knife") and p.has(logs) and level >= lvl
    ]
    bows += [
        bow
        for unstrung, (bow, lvl, _xp) in FLETCH_STRING.items()
        if p.has(unstrung) and p.has("bow string") and level >= lvl
    ]
    say(
        "Fletch what? You can make: "
        + (", ".join(bows) or "(need a knife + logs, or an unstrung bow + a bow string)"),
        "bcyan",
    )


def _string_bow(p: Player, unstrung: str) -> bool | None:
    bow, lvl, xp = FLETCH_STRING[unstrung]
    if not p.has(unstrung):
        say(f"You need {an(unstrung)} first - fletch one from logs.", "byellow")
        return None
    if not p.has("bow string"):
        say("You need a bow string (spin flax on a spinning wheel).", "byellow")
        return None
    if p.lvl("fletching") < lvl:
        say(f"You need Fletching level {lvl} to make {an(bow)}.", "byellow")
        return None
    p.take(unstrung)
    p.take("bow string")
    p.add(bow)
    say(f"You string the {unstrung} into {an(bow)}.", "bcyan")
    p.gain_xp("fletching", xp)
    return True


def _cut_bow(p: Player, unstrung: str, logs: str, lvl: int, xp: float) -> bool | None:
    if not p.has("knife"):
        say("You need a knife to fletch.", "byellow")
        return None
    if not p.has(logs):
        say(f"You need {logs} to fletch {an(unstrung)}.", "byellow")
        return None
    if p.lvl("fletching") < lvl:
        say(f"You need Fletching level {lvl} to fletch {an(unstrung)}.", "byellow")
        return None
    p.take(logs)
    p.add(unstrung)
    say(f"You carve the {logs} into {an(unstrung)}.", "bcyan")
    p.gain_xp("fletching", xp)
    return True


@command("fletch", "string", repeats=True)
@extensible
def cmd_fletch(p: Player, arg: str) -> bool | None:
    if not p.members:
        say("Fletching is members-only. Type 'membership' to unlock it.", "bmagenta")
        return None
    name = arg.strip().lower()
    if not name:
        _say_bows(p)
        return None
    for unstrung, (bow, _lvl, _xp) in FLETCH_STRING.items():
        if name == bow:
            return _string_bow(p, unstrung)
    for logs, cuts in FLETCH_CUT.items():
        for unstrung, lvl, xp in cuts:
            if name == unstrung:
                return _cut_bow(p, unstrung, logs, lvl, xp)
    say("You can't fletch that. Type 'fletch' to see options.", "grey")
    return None


# --- fletching bench ------------------------------------------------------------
# ammo: (level, bar, how many it makes, xp for the lot). Arrows also take one
# log for the shafts; each piece takes a feather. XP is Old School's, with the
# shafts and headless arrows included.
FLETCH_AMMO: dict[str, tuple[int, str, int, float]] = {
    "bronze arrow": (1, "bronze bar", 15, 40),
    "iron arrow": (15, "iron bar", 15, 57.5),
    "steel arrow": (30, "steel bar", 15, 95),
    "mithril arrow": (45, "mithril bar", 15, 132.5),
    "adamant arrow": (60, "adamant bar", 15, 170),
    "rune arrow": (75, "rune bar", 15, 207.5),
    "adamant bolts": (61, "adamant bar", 10, 70),
    "runite bolts": (69, "rune bar", 10, 100),
}


def ammo_mats(ammo: str) -> dict[str, int]:
    _lvl, bar, n, _xp = FLETCH_AMMO[ammo]
    return {
        bar: n if bar.endswith("tips") else 1,
        "feather": n,
        **({"logs": 1} if "arrow" in ammo else {}),
    }


def _fletch_ammo(p: Player, ammo: str) -> bool | None:
    if need_home(p, "fletching bench"):
        return None
    lvl, _bar, n, xp = FLETCH_AMMO[ammo]
    if p.lvl("fletching") < lvl:
        say(f"You need Fletching level {lvl} to make {ammo}.", "byellow")
        return None
    mats = ammo_mats(ammo)
    short = [f"{q - p.count(i)} more {i}" for i, q in mats.items() if not p.has(i, q)]
    if short:
        say(f"For {n} {ammo} you still need: " + ", ".join(short) + ".", "byellow")
        return None
    for i, q in mats.items():
        p.take(i, q)
    p.add(ammo, n)
    say(f"You make {n} {ammo}.", "bcyan")
    p.gain_xp("fletching", xp)
    return True


@cmd_fletch.around
def _fletch_at_bench(
    inner: Callable[[Player, str], bool | None], p: Player, arg: str
) -> bool | None:
    """The bench makes ammunition, and sometimes saves the materials of a bow."""
    name = arg.strip().lower()
    name = name[:-1] if name.endswith("arrows") else name
    if name in FLETCH_AMMO:
        return _fletch_ammo(p, name)
    before = dict(p.inventory)
    made = inner(p, arg)
    if made and house_perk(p, "fletching bench") and random.random() < 0.10:
        for i, q in before.items():
            if p.count(i) < q:
                p.add(i, q - p.count(i))
        say("The bench wastes nothing: your materials are intact.", "bgreen")
    if not name and house_perk(p, "fletching bench"):
        say("At the bench: " + ", ".join(FLETCH_AMMO) + ".", "bcyan")
    return made

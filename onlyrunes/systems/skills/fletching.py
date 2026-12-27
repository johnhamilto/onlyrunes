"""Fletching."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, house_perk
from onlyrunes.core.tables import command
from onlyrunes.core.term import say
from onlyrunes.systems.house.upgrades import need_home

FLETCH_CUT = {
    # a plain shortbow is the level-1 entry point (like arrow shafts in OSRS) —
    # without it Fletching would be unstartable, no xp source below level 5
    "logs": [("shortbow (u)", 1, 5), ("longbow (u)", 10, 10)],
    "oak logs": [("oak shortbow (u)", 20, 16), ("oak longbow (u)", 25, 25)],
    "willow logs": [("willow shortbow (u)", 35, 33), ("willow longbow (u)", 40, 42)],
    "maple logs": [("maple shortbow (u)", 50, 50), ("maple longbow (u)", 55, 58)],
}
FLETCH_STRING = {
    "shortbow (u)": ("shortbow", 1, 5),
    "longbow (u)": ("longbow", 10, 10),
    "oak shortbow (u)": ("oak shortbow", 20, 16),
    "oak longbow (u)": ("oak longbow", 25, 25),
    "willow shortbow (u)": ("willow shortbow", 35, 33),
    "willow longbow (u)": ("willow longbow", 40, 42),
    "maple shortbow (u)": ("maple shortbow", 50, 50),
    "maple longbow (u)": ("maple longbow", 55, 58),
}


@command("fletch", "string", repeats=True)
@extensible
def cmd_fletch(p: Player, arg: str) -> bool | None:
    if not p.members:
        say("Fletching is members-only. Type 'membership' to unlock it.", "bmagenta")
        return None
    name = arg.strip().lower()
    cut = {u: (log, lvl, xp) for log, opts in FLETCH_CUT.items() for u, lvl, xp in opts}
    if not name:
        opts = []
        if p.has("knife"):
            for u, (log, lvl, xp) in cut.items():
                if p.has(log) and p.lvl("fletching") >= lvl:
                    opts.append(u)
        for u, (bow, lvl, xp) in FLETCH_STRING.items():
            if p.has(u) and p.has("bow string") and p.lvl("fletching") >= lvl:
                opts.append(bow)
        say(
            "Fletch what? You can make: "
            + (
                ", ".join(opts)
                if opts
                else "(need a knife + logs, or an unstrung bow + a bow string)"
            ),
            "bcyan",
        )
        return None
    for u, (bow, lvl, xp) in FLETCH_STRING.items():
        if name == bow:
            if not p.has(u):
                say(f"You need a {u} first - fletch one from logs.", "byellow")
                return None
            if not p.has("bow string"):
                say("You need a bow string (spin flax on a spinning wheel).", "byellow")
                return None
            if p.lvl("fletching") < lvl:
                say(f"You need Fletching level {lvl} to make a {bow}.", "byellow")
                return None
            p.take(u)
            p.take("bow string")
            p.add(bow)
            say(f"You string the {u} into a {bow}.", "bcyan")
            p.gain_xp("fletching", xp)
            return True
    if name in cut:
        log, lvl, xp = cut[name]
        if not p.has("knife"):
            say("You need a knife to fletch.", "byellow")
            return None
        if not p.has(log):
            say(f"You need {log} to fletch a {name}.", "byellow")
            return None
        if p.lvl("fletching") < lvl:
            say(f"You need Fletching level {lvl} to fletch a {name}.", "byellow")
            return None
        p.take(log)
        p.add(name)
        say(f"You carve the {log} into a {name}.", "bcyan")
        p.gain_xp("fletching", xp)
        return True
    say("You can't fletch that. Type 'fletch' to see options.", "grey")
    return None


# --- fletching bench ------------------------------------------------------------
# ammo: (level, bar, how many it makes, xp for the lot). Arrows also take one
# log for the shafts; each piece takes a feather. XP is Old School's, with the
# shafts and headless arrows included.
FLETCH_AMMO = {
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
    return {bar: 1, "feather": n, **({"logs": 1} if "arrow" in ammo else {})}


@cmd_fletch.around
def _workshop_fletch(inner: Callable[..., Any], p: Player, arg: str) -> bool | None:
    name = arg.strip().lower()
    name = name[:-1] if name.endswith("arrows") else name
    if name in FLETCH_AMMO:
        if need_home(p, "fletching bench"):
            return None
        lvl, _bar, n, xp = FLETCH_AMMO[name]
        if p.lvl("fletching") < lvl:
            say(f"You need Fletching level {lvl} to make {name}.", "byellow")
            return None
        mats = ammo_mats(name)
        short = [f"{q - p.count(i)} more {i}" for i, q in mats.items() if not p.has(i, q)]
        if short:
            say(f"For {n} {name} you still need: " + ", ".join(short) + ".", "byellow")
            return None
        for i, q in mats.items():
            p.take(i, q)
        p.add(name, n)
        say(f"You make {n} {name}.", "bcyan")
        p.gain_xp("fletching", xp)
        return True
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

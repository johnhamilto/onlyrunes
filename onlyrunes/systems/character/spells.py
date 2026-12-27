"""The spellbook: every spell, the runes it needs, and which of them you are short of."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.core.gear import equip_stats
from onlyrunes.core.player import Player, cape_perk
from onlyrunes.core.tables import ITEMS, ROOMS, SPELLS, command
from onlyrunes.core.term import banner, col, link, paint, say, session

Runes = dict[str, int]
#: spell type -> the heading of its part of the book
_PARTS = {
    "combat": "Combat, cast when you fight with magic",
    "tele": "Teleports",
    "alch": "Alchemy, turns an item into coins",
    "lunar": "Lunar",
}


def staff_runes(p: Player) -> set[str]:
    """The runes that what you wear supplies without end."""
    worn = [ITEMS.get(item or "", {}) for item in p.equipment.values()]
    return {facts["provides"] for facts in worn if "provides" in facts}


def runes_to_pay(p: Player, runes: Runes) -> Runes:
    free = staff_runes(p)
    return {rune: n for rune, n in runes.items() if rune not in free}


def runes_short(p: Player, runes: Runes) -> Runes:
    """What is missing for one cast: rune -> how many more."""
    return {r: n - p.count(r) for r, n in runes_to_pay(p, runes).items() if p.count(r) < n}


def rune_saver(p: Player) -> tuple[str, float]:
    """The cape that can make a cast free, and how often. The magic cape works as a god cape."""
    cape = p.equipment.get("cape") or ""
    keep = equip_stats(cape).get("rune_save", 0)
    if cape_perk(p, "magic"):
        perk = ITEMS["god cape"]["equip"]["rune_save"]
        if perk > keep:
            return "magic cape", perk
    return cape, keep


def pay_runes(p: Player, runes: Runes) -> bool:
    """Take the runes for one cast, unless a cape saves them. False if some are missing."""
    if runes_short(p, runes):
        return False
    needed = runes_to_pay(p, runes)
    _cape, keep = rune_saver(p)
    if needed and keep and random.random() < keep:
        return True
    for rune, n in needed.items():
        p.take(rune, n)
    return True


def casts_left(p: Player, runes: Runes) -> tuple[int, str] | None:
    """(how many casts the runes pay for, the rune that runs out first); None if no limit."""
    left = [(p.count(rune) // n, rune) for rune, n in runes_to_pay(p, runes).items()]
    return min(left) if left else None


def casts_said(p: Player, spell: str, runes: Runes) -> str:
    """'You have runes for 37 casts of fire bolt. Chaos runes run out first.'"""
    left = casts_left(p, runes)
    if left is None:
        return f"{spell.capitalize()} costs you no runes: your staff supplies them."
    casts, rune = left
    cape, keep = rune_saver(p)
    many = f"{casts:,} cast{'s' * (casts != 1)} of {spell}"
    if keep and casts:
        many += f", or about {round(casts / (1 - keep)):,} with your {cape}"
    return f"You have runes for {many}." + (
        f" {rune.capitalize()}s run out first." if casts else ""
    )


def warn_when_few(p: Player, spell: str, runes: Runes, before: int | None) -> None:
    """Said after a cast that used up runes, when few casts are left."""
    left = casts_left(p, runes)
    if left and left[0] in (10, 5, 3, 1) and left[0] != before:
        casts, rune = left
        say(
            f"{casts} cast{'s' * (casts != 1)} of {spell} left: {p.count(rune)} {rune}s.", "byellow"
        )
    elif left and not left[0] and before:
        say(
            f"That was your last cast of {spell}: you are out of {_tap(left[1], left[1] + 's')}.",
            "bred",
        )


def _short_name(rune: str) -> str:
    return rune.removesuffix(" rune")


def _tap(rune: str, words: str) -> str:
    return link(words, "item", f"item:{rune}")


def say_short(p: Player, spell: str, needs: Runes | None = None) -> None:
    """'You are out of law runes. Varrock teleport needs 3 air and 1 law, and you have ...'"""
    runes = needs or SPELLS[spell]["runes"]
    short = runes_short(p, runes)
    out = [_tap(r, f"{r}s") for r in short if not p.count(r)]
    low = [f"{_tap(r, f'{r}s')} (you have {p.count(r)})" for r in short if p.count(r)]
    said = [f"are out of {' and '.join(out)}"] if out else []
    said += [f"need more {' and '.join(low)}"] if low else []
    cost = ", ".join(f"{n} {_short_name(r)}" for r, n in runes.items())
    say(f"You {', and you '.join(said)}. {spell.capitalize()} costs {cost}.", "bred")


def in_your_book(p: Player) -> dict[str, dict[str, Any]]:
    return {n: s for n, s in SPELLS.items() if s.get("book", "standard") == p.spellbook}


def _needs(p: Player, runes: Runes) -> str:
    """The runes of a spell: what you lack stands out and can be tapped."""
    short, free = runes_short(p, runes), staff_runes(p)
    cells = []
    for rune, n in runes.items():
        words = f"{n} {_short_name(rune)}"
        if rune in short:
            cells.append(_tap(rune, words) if session.web else paint(words, "bred"))
        else:
            cells.append(paint(words + (" (staff)" if rune in free else ""), "grey"))
    return ", ".join(cells)


def _state(p: Player, spell: dict[str, Any]) -> str:
    if p.lvl("magic") < spell["lvl"]:
        return paint(f"level\u00a0{spell['lvl']}", "grey")
    left = casts_left(p, spell["runes"])
    if left is None:
        return paint("no\u00a0limit", "bgreen")
    casts, _rune = left
    keep = rune_saver(p)[1]
    about = "~" if keep and casts else ""
    casts = round(casts / (1 - keep))
    return paint(f"{about}{casts:,}\u00a0cast{'s' * (casts != 1)}", "bgreen" if casts else "bred")


def show_spells(p: Player, kinds: tuple[str, ...] = (), want: str = "", missing: str = "") -> None:
    """Your spellbook, or the part of it that was asked for."""
    if missing:
        say(f"There is no such spell as '{missing}'.")
    book = in_your_book(p)
    named = {n: s for n, s in book.items() if want in n or f"{want} rune" in s["runes"]}
    banner(f"Spells: {p.spellbook} book, magic level {p.lvl('magic')}", color="bmagenta")
    if not named:
        say(f"No spell or rune in this book is called '{want}'.")
        return
    say(
        "A rune that you can tap is one you are short of; tapping it shows where to get it. "
        "A staff of air, water, earth or fire supplies that rune without end.",
        "grey",
    )
    cape, keep = rune_saver(p)
    if keep:
        say(f"Your {cape} makes {keep:.0%} of your casts free.", "bgreen")
    else:
        say("A god cape from the Mage Arena makes most casts free.", "grey")
    for kind, title in _PARTS.items():
        rows = {n: s for n, s in named.items() if s["type"] == kind}
        if not rows or (kinds and kind not in kinds):
            continue
        print()
        say(title, "white", "bold")
        for name, spell in sorted(rows.items(), key=lambda row: row[1]["lvl"]):
            chosen = " *" if name == p.autocast and p.style == "magic" else ""
            print(
                "  "
                + col(
                    link(
                        name.removesuffix(" teleport") if session.web else name,
                        "go",
                        f"spell:{name}",
                    )
                    + chosen,
                    21,
                )
                + col(_needs(p, spell["runes"]), 0 if session.web else 46)
                + _state(p, spell)
            )


def _does(p: Player, spell: dict[str, Any]) -> str:
    """What a cast does, in a sentence."""
    if spell["type"] == "combat":
        geared = int(spell["max"] * (p.equip_bonus("mdmg") / 100 + p.prayer_mult("mdmg")))
        more = f", {geared} with what you wear and pray" if geared != spell["max"] else ""
        return f"Max hit {spell['max']}{more}."
    if spell["type"] == "tele":
        return f"Takes you to {ROOMS[spell['dest']]['name']}."
    if spell["type"] == "alch":
        return f"Turns an item into {spell['ratio']:.0%} of its value in coins."
    return ""


def examine_spell(p: Player, name: str) -> None:
    """One spell: what it does, what it costs, and how often you can cast it."""
    spell = SPELLS[name]
    book = spell.get("book", "standard")
    banner(f"{name.capitalize()}, magic level {spell['lvl']}", color="bmagenta")
    say(_does(p, spell), "white")
    if spell.get("note"):
        say(f"Effect: {spell['note']}.", "bmagenta")
    print("  Runes for each cast: " + _needs(p, spell["runes"]))
    if book != p.spellbook:
        say(f"It belongs to the {book} spellbook, and yours is the {p.spellbook} one.", "byellow")
    elif p.lvl("magic") < spell["lvl"]:
        say(f"Your magic level is {p.lvl('magic')}.", "byellow")
    if runes_short(p, spell["runes"]):
        say_short(p, name)
    else:
        say(casts_said(p, name, spell["runes"]), "grey")
    say(
        f"XP for each cast: {spell['xp'] // 2 if spell['type'] == 'combat' else spell['xp']:g}.",
        "grey",
    )


@command("spells", "spellbook")
def cmd_spells(p: Player, arg: str) -> None:
    show_spells(p, want=arg.strip().lower().removesuffix(" rune"))

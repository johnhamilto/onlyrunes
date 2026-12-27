"""Casting spells outside a fight: teleports, lunar spells and alchemy."""

from __future__ import annotations

from onlyrunes.core.parsing import ASKED, resolve_named
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, ROOMS, SPELLS, command
from onlyrunes.core.term import say
from onlyrunes.systems.character.equipment import cmd_autocast
from onlyrunes.systems.character.spells import (
    casts_said,
    pay_runes,
    runes_short,
    say_short,
    show_spells,
)
from onlyrunes.systems.world.look import cmd_look


@command("cast")
def cmd_cast(p: Player, arg: str) -> None:
    spell = arg.strip().lower()
    if spell not in SPELLS:
        show_spells(p, missing=spell)
        return
    s = SPELLS[spell]
    if s.get("book", "standard") != p.spellbook:
        say(
            f"{spell.title()} belongs to the {s.get('book')} spellbook — swap books at its altar.",
            "byellow",
        )
        return
    if p.lvl("magic") < s["lvl"]:
        say(f"You need magic level {s['lvl']} to cast {spell}.")
        return
    if s["type"] == "lunar":  # moonclan utility magic
        if not pay_runes(p, s["runes"]):
            say_short(p, spell)
            return
        s["effect"](p)
        say(casts_said(p, spell, s["runes"]), "grey")
        p.gain_xp("magic", s["xp"])
        return
    if s["type"] == "combat":
        cmd_autocast(p, spell)
        return
    if s["type"] == "tele":
        if ROOMS[s["dest"]].get("members") and not p.members:
            say(f"{ROOMS[s['dest']]['name']} is in members' lands.", "bmagenta")
            return
        if s["dest"] == "trollheim" and "trollheim" not in p.seen:
            say("You have to climb Trollheim once before you can teleport there.", "byellow")
            return
        if not pay_runes(p, s["runes"]):
            say_short(p, spell)
            return
        p.location = s["dest"]
        p.gain_xp("magic", s["xp"])
        say("You teleport in a flash of light.")
        say(casts_said(p, spell, s["runes"]), "grey")
        cmd_look(p, "")
        return
    if s["type"] == "alch":
        say(
            f"Cast it on what? For example 'cast {spell} steel bar'. It never picks an "
            "item for you.",
            "byellow",
        )


@command("alch", repeats=True)
def cmd_alch(p: Player, arg: str) -> bool | None:
    """'alch <item>': high alchemy if you can cast it, else low. A first word of
    'high' or 'low' picks the spell."""
    words = arg.strip().lower().split()
    spells = ["high alchemy", "low alchemy"]
    if words and words[0] in ("high", "low"):
        spells = [words.pop(0) + " alchemy"]
    item = " ".join(words)
    if p.spellbook != "standard":
        say("Alchemy belongs to the standard spellbook. Swap books at your altar.", "byellow")
        return None
    spell = next((n for n in spells if p.lvl("magic") >= SPELLS[n]["lvl"]), None)
    if not spell:
        say(f"You need magic level {SPELLS[spells[-1]]['lvl']} to cast {spells[-1]}.")
        return None
    if not item:
        say(
            f"Cast it on what? For example 'cast {spell} steel bar'. It never picks an "
            "item for you.",
            "byellow",
        )
        return None
    if item not in p.inventory:
        found = resolve_named(item, p.inventory)
        if found is ASKED:
            return None
        if not found:
            say(f"You don't have any {item}.")
            return None
        item = found
    if item == "coins" or not ITEMS.get(item, {}).get("value"):
        say(f"Alchemy does nothing to {item}.", "byellow")
        return None
    s = SPELLS[spell]
    spare = p.count(item) - s["runes"].get(item, 0)
    if spare < 1 or not pay_runes(p, s["runes"]):
        if runes_short(p, s["runes"]):
            say_short(p, spell)
        else:
            say(f"Your last {item} would pay for the spell itself.")
        return None
    gold = max(1, int(ITEMS[item]["value"] * s["ratio"]))
    p.take(item)
    p.add("coins", gold)
    say(f"You turn the {item} into {gold:,} coins.")
    say(casts_said(p, spell, s["runes"]), "grey")
    p.gain_xp("magic", s["xp"])
    return True

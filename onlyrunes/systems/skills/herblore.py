"""Herblore."""

from __future__ import annotations

import random

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import house_perk
from onlyrunes.core.tables import HERBS, POTIONS, command
from onlyrunes.core.term import say
from onlyrunes.systems.skills.potions import brew_needs


# --- Herblore: clean grimy herbs, brew potions, drink them -----------------
def _herblore_gate(p):
    if not p.members:
        say("Herblore is members-only. Type 'membership' to unlock it.", "bmagenta")
        return False
    return True


@command("clean", repeats=True)
def cmd_clean(p, arg):
    if not _herblore_gate(p):
        return
    name = arg.strip().lower()
    grimies = [g for g in HERBS if p.has(g)]
    if not name:
        if not grimies:
            say(
                "You have no grimy herbs to clean. Buy some in Edgeville, or "
                "get them as monster drops.",
                "grey",
            )
            return
        name = grimies[0]
    if name not in HERBS:  # accept "clean guam" / "clean ranarr"
        match = [g for g in HERBS if name in g]
        if match:
            name = match[0]
    if name not in HERBS:
        say("That isn't a grimy herb.", "grey")
        return
    if not p.has(name):
        say(f"You have no {name}.", "grey")
        return
    clean, lvl, xp = HERBS[name]
    if p.lvl("herblore") < lvl:
        say(f"You need Herblore level {lvl} to clean {name}.", "byellow")
        return
    p.take(name)
    p.add(clean)
    say(f"You clean the {name} into a {clean}.", "lime")
    p.gain_xp("herblore", xp)
    return True


@command("brew", "mix", repeats=True)
@extensible
def cmd_brew(p, arg):
    if not _herblore_gate(p):
        return
    name = arg.strip().lower()
    if not name:
        say("Brew which potion? You know: " + ", ".join(POTIONS), "lime")
        say("Each needs a clean herb + a vial of water + a secondary ingredient.", "grey")
        return
    if name not in POTIONS:
        match = [pn for pn in POTIONS if pn.startswith(name)]
        if len(match) == 1:
            name = match[0]
    if name not in POTIONS:
        say("You don't know how to brew that.", "grey")
        return
    rec = POTIONS[name]
    if p.lvl("herblore") < rec["lvl"]:
        say(f"You need Herblore level {rec['lvl']} to brew {name}.", "byellow")
        return
    need = brew_needs(name)
    missing = [i for i, q in need.items() if not p.has(i, q)]
    if missing:
        say("You still need: " + ", ".join(missing), "byellow")
        return
    for i, q in need.items():
        p.take(i, q)
    p.add(name, rec.get("makes", 1))
    if house_perk(p, "brewing bench") and random.random() < 0.10:
        p.add(name)
        say("There is enough left for a second bottle.", "bgreen")
    p.potions_made = p.potions_made + 1
    article = "an" if name[:1] in "aeiou" else "a"
    say(
        f"You mix {rec['makes']} {name}s." if rec.get("makes") else f"You mix {article} {name}.",
        "lime",
        "bold",
    )
    p.gain_xp("herblore", rec["xp"])
    return True

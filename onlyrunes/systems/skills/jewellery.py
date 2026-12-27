"""Cutting gems, making jewellery at a furnace, and enchanting it."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import an, say
from onlyrunes.systems.combat.formulas import consume_runes
from onlyrunes.systems.house.upgrades import room_view

# --- Gem cutting (mining rocks can strike gems; cut them with a chisel) -----
# uncut gem -> (cut gem, crafting level, xp). Order matters: mining strike
# weights (8/5/2/1) follow this order, common -> rare.
GEM_CUT: dict[str, tuple[str, int, float]] = {
    "uncut sapphire": ("sapphire", 20, 50),
    "uncut emerald": ("emerald", 27, 67),
    "uncut ruby": ("ruby", 34, 85),
    "uncut diamond": ("diamond", 43, 107),
}


def gem_uncut(name: str) -> str | None:
    if name in GEM_CUT:
        return name
    if "uncut " + name in GEM_CUT:
        return "uncut " + name
    return None


@extensible
def cmd_cutgem(p: Player, arg: str) -> bool | None:
    name = arg.strip().lower()
    uncut = gem_uncut(name) if name else next((g for g in GEM_CUT if p.has(g)), None)
    if not uncut:
        say("Cut what? You have no uncut gems. (Mining sometimes strikes them.)", "grey")
        return None
    if not p.has(uncut):
        say(f"You have no {uncut}.")
        return None
    if not p.find_tool("chisel"):
        say("You need a chisel (general or crafting shop).")
        return None
    cut, lvl, xp = GEM_CUT[uncut]
    if p.lvl("crafting") < lvl:
        say(f"You need crafting level {lvl} to cut {an(uncut)}.")
        return None
    p.take(uncut)
    p.add(cut)
    say(f"You carefully chisel the {uncut} into a sparkling {cut}.", "bcyan")
    p.gain_xp("crafting", xp)
    return True


# --- Jewellery (furnace + gold bar [+ gem] -> rings and amulets) ------------
# product -> (gem or None, crafting level, xp)
JEWELLERY: dict[str, tuple[str | None, int, float]] = {
    "gold ring": (None, 5, 15),
    "sapphire ring": ("sapphire", 20, 40),
    "emerald ring": ("emerald", 27, 55),
    "ruby ring": ("ruby", 34, 70),
    "diamond ring": ("diamond", 43, 85),
    "gold amulet": (None, 8, 30),
    "sapphire amulet": ("sapphire", 24, 65),
    "emerald amulet": ("emerald", 31, 70),
    "ruby amulet": ("ruby", 50, 85),
    "diamond amulet": ("diamond", 70, 100),
}


def craft_jewellery(p: Player, name: str) -> bool | None:
    gem, lvl, xp = JEWELLERY[name]
    if not room_view(p).get("furnace"):
        say("You need a furnace to work gold (Lumbridge, Falador, Al Kharid, Edgeville).")
        return None
    if p.lvl("crafting") < lvl:
        say(f"You need crafting level {lvl} to make {an(name)}.")
        return None
    if not p.has("gold bar"):
        say("You need a gold bar (smelt gold ore).")
        return None
    if gem and not p.has(gem):
        say(f"You need {an(gem)} (cut an uncut {gem} with a chisel).")
        return None
    p.take("gold bar")
    if gem:
        p.take(gem)
    p.add(name)
    say(f"You pour the gold into a mould and set it — {an(name)}!", "byellow")
    p.gain_xp("crafting", xp)
    return True


# ring or amulet -> (what it becomes, magic level, xp, runes)
ENCHANT: dict[str, tuple[str, int, float, dict[str, int]]] = {
    "sapphire ring": ("ring of recoil", 7, 17, {"cosmic rune": 1, "water rune": 1}),
    "emerald ring": ("ring of life", 27, 37, {"cosmic rune": 1, "air rune": 3}),
    "ruby ring": ("ring of forging", 49, 59, {"cosmic rune": 1, "fire rune": 5}),
    "diamond ring": ("ring of wealth", 57, 67, {"cosmic rune": 1, "earth rune": 10}),
}


@command("enchant", repeats=True)
def cmd_enchant(p: Player, arg: str) -> bool | None:
    name = arg.strip().lower()
    if not name:
        say(
            "Enchant what? "
            + ", ".join(f"{base} → {e[0]} (magic {e[1]})" for base, e in ENCHANT.items()),
            "bcyan",
        )
        say("  Each needs cosmic + elemental runes (rune shop, or craft them).", "grey")
        return None
    base = (
        name
        if name in ENCHANT
        else next((b for b, e in ENCHANT.items() if name in b or name in e[0]), None)
    )
    if not base:
        say("You can't enchant that. ('enchant' lists them.)", "grey")
        return None
    enchanted, lvl, xp, runes = ENCHANT[base]
    if not p.has(base):
        say(f"You have no {base} (craft one at a furnace).", "byellow")
        return None
    if p.lvl("magic") < lvl:
        say(f"You need magic level {lvl} to enchant {an(base)}.", "byellow")
        return None
    if not consume_runes(p, runes):
        say("You need: " + ", ".join(f"{q}x {r}" for r, q in runes.items()) + ".", "byellow")
        return None
    p.take(base)
    p.add(enchanted)
    say(f"The gem flares with power — your {base} is now {an(enchanted)}!", "bmagenta", "bold")
    p.gain_xp("magic", xp)
    return True

"""Test commands, which only work in the beta: 'maxme', 'spawn' and 'god'."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, ITEMS, SPELLS, command
from onlyrunes.core.term import banner, say, session
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.character.sheets import cmd_equipment


def _wear_the_best(p: Player) -> None:
    """Take everything off, then put on the best item in the game for each slot."""
    p.equipment = dict.fromkeys(p.equipment)
    for item in best_gear_for_style(p.style).values():
        p.add(item)
        p.equip_item(item, silent=True)
    ammo = p.equipment.get("ammo")
    if p.style == "ranged" and ammo:
        p.add(ammo, 100000)  # a full quiver


@command("maxme", "devmax", "dev")
def cmd_devmax(p: Player, arg: str) -> None:
    """[beta only] Max all skills + equip best gear for the current style."""
    if not session.beta:
        say("You don't know how to do that. Type 'help'.")
        return
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.members = True
    p.quests = {k: "complete" for k in ALL_QUESTS}  # unlocks quest-gated gear
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    p.run_energy = 100
    # stock every rune so magic always works
    runes = set()
    for sp in SPELLS.values():
        runes.update(sp.get("runes", {}))
    for r in runes:
        if r in ITEMS:
            p.add(r, 100000)
    p.add("giant key")  # so you can reach Obor's lair to test bosses
    _wear_the_best(p)
    if p.style == "magic":
        book = p.spellbook
        combat = [
            s
            for s, d in SPELLS.items()
            if d.get("type") == "combat" and d.get("book", "standard") == book
        ]
        if combat:
            p.autocast = max(combat, key=lambda s: SPELLS[s]["max"])
    banner("DEV MODE", color="bmagenta", line_color="purple")
    say(
        f"All skills set to 99, members unlocked, all quests complete, best "
        f"{p.style} gear equipped.",
        "bmagenta",
        "bold",
    )
    if p.style == "magic":
        say(f"Autocasting {p.autocast}; runes stocked.", "grey")
    elif p.style == "ranged":
        say("Quiver stocked with arrows.", "grey")
    say("Tip: change style with 'style', then run 'maxme' again to re-gear.", "grey")
    cmd_equipment(p, "")


@command("spawn")
def cmd_spawn(p: Player, arg: str) -> None:
    """[beta only] Spawn any item: 'spawn <item> [qty]'."""
    if not session.beta:
        say("You don't know how to do that. Type 'help'.")
        return
    words = arg.strip().lower().split()
    qty = 1
    if words and words[-1].isdigit():
        qty = max(1, int(words[-1]))
        words = words[:-1]
    name = " ".join(words)
    if not name:
        say("Spawn what? 'spawn <item> [qty]' — any item in the game.", "grey")
        return
    if name not in ITEMS:
        near = [i for i in ITEMS if name in i][:6]
        if len(near) == 1:
            name = near[0]
        elif near:
            say("Which one? " + ", ".join(near), "grey")
            return
        else:
            say(f"No item called '{name}'.", "grey")
            return
    p.add(name, qty)
    say(f"[dev] Spawned {qty} x {name}.", "bmagenta", "bold")


@command("god", "godmode")
def cmd_god(p: Player, arg: str) -> None:
    """[beta only] Toggle god mode: hp pinned to full, death refused."""
    if not session.beta:
        say("You don't know how to do that. Type 'help'.")
        return
    p.god = not p.god
    if p.god:
        p.hp = p.max_hp
        say(
            "[dev] GOD MODE ON — your hp is pinned to full and death cannot take you.",
            "bmagenta",
            "bold",
        )
    else:
        say("[dev] God mode off. Mortality restored.", "bmagenta")

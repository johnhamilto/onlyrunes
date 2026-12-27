"""What a kill gives: records, XP, drops and a little health."""

from __future__ import annotations

import random

from onlyrunes.core.hooks import Event, extensible
from onlyrunes.core.player import Player, cape_perk, wears_ring
from onlyrunes.core.tables import ITEMS, SPELLS, Monster
from onlyrunes.core.term import link, paint, say, session
from onlyrunes.systems.character.consumables import potions_wear_off
from onlyrunes.systems.combat.boss_access import BOSS_AUTO_KILLS, has_unlock
from onlyrunes.systems.combat.foes import the
from onlyrunes.systems.combat.showcase import play_boss_death
from onlyrunes.systems.records.collection_log import log_loot
from onlyrunes.systems.skills.firemaking import bonfire_burns

on_kill: Event[[Player, str]] = Event()  # a monster has died (player, monster)


@extensible
def victory(p: Player, m: Monster) -> None:
    if m.get("boss"):
        play_boss_death(m["name"])
    say(f"You have defeated {the(m)}!", "bgreen", "bold")
    p.kills += 1
    log = p.kill_log
    log[m["name"]] = log.get(m["name"], 0) + 1
    if log[m["name"]] in (10, 50, 100, 500, 1000):
        say(f"  Bestiary: {log[m['name']]} {m['name']} kills!", "bcyan")
    if m.get("boss"):
        if m["name"] not in p.bosses:
            p.bosses.append(m["name"])
        if log[m["name"]] == BOSS_AUTO_KILLS:
            say(
                f"  You know its ways now: {the(m)} can be auto-fought"
                + (
                    "!"
                    if has_unlock(p, "auto boss")
                    else " once you have the 'auto boss' slayer unlock."
                ),
                "bmagenta",
                "bold",
            )
    session.xp_tally = {}
    _award_combat_xp(p, m["hp"])
    _say_xp(session.xp_tally)
    session.xp_tally = None
    potions_wear_off(p)
    bonfire_burns(p)
    if p.blessed > 0:  # the restoration pool wears off
        p.blessed -= 1
    _roll_drops(p, m)
    if p.hp < p.max_hp:  # a kill restores some HP (scales with level)
        heal = max(1, p.max_hp // 12) * (2 if cape_perk(p, "hitpoints") else 1)
        p.hp = max(p.hp, min(p.max_hp, p.hp + heal))
        print("  " + paint(f"You recover {heal} HP from the victory.", "grey"))


def _award_combat_xp(p: Player, mhp: int) -> None:
    cxp = mhp * 4
    if p.style == "melee":
        focus = p.train
        if focus in ("attack", "strength", "defence"):
            p.gain_xp(focus, cxp)  # aimed training
        else:
            for s in ("attack", "strength", "defence"):
                p.gain_xp(s, cxp / 3)
    elif p.style == "ranged":
        p.gain_xp("ranged", cxp)
    elif p.style == "magic":
        spell = SPELLS.get(p.autocast)
        if spell:
            p.gain_xp("magic", spell["xp"] * 2)
    p.gain_xp("hitpoints", cxp / 3)


def _say_xp(gained: dict[str, int]) -> None:
    """All of it on one line."""
    if session.quiet or not gained:
        return
    if len(gained) > 1 and len(set(gained.values())) == 1:
        *most, last = gained
        text = f"+{next(iter(gained.values()))} xp in {', '.join(most)} and {last}"
    else:
        text = ", ".join(f"+{amount} {skill} xp" for skill, amount in gained.items())
    print(paint("  " + text, "bcyan"))


def _roll_drops(p: Player, m: Monster) -> None:
    got: list[str] = []
    total = 0
    for item, lo, hi, chance in m["drops"]:
        if random.random() < chance:
            qty = random.randint(lo, hi)
            if item == "coins" and wears_ring(p, "ring of wealth"):
                qty = int(qty * 1.25)  # the rich get richer
            if qty > 0:
                p.add(item, qty)
                log_loot(p, item, qty, m.get("name", ""))
                value = ITEMS.get(item, {}).get("value", 0) * qty
                total += value
                if item != "coins" and value >= 5000:  # rare/valuable highlight
                    print("  " + paint(f"✦ Valuable drop: {item} x{qty}!", "gold", "bold"))
                got.append(link(item, "item", f"item:{item}") + (f" x{qty:,}" if qty > 1 else ""))
    if not got:
        say("  No loot this time.", "grey")
    else:
        worth = paint(f"  ({total:,} gp)", "grey") if total else ""
        print("  Loot: " + ", ".join(got) + worth)


AFTER_SLAYER = 20  # for listeners that speak after the slayer count

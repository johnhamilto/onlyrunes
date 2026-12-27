"""The monster's turn, and the rings that answer it."""

from __future__ import annotations

import random

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, cape_perk, spend_ring, wears_ring
from onlyrunes.core.tables import BOSS_TURN, MONSTER_EFFECTS, Monster
from onlyrunes.core.term import banner, bar_meter, paint, say
from onlyrunes.systems.combat.foes import the
from onlyrunes.systems.combat.formulas import (
    accuracy,
    dragonfire_adjust,
    monster_atk_type,
    player_def_roll,
)
from onlyrunes.systems.combat.status import clear_status, end_monster_turn


# monsters with a signature move register it here: name -> fn(p, m, dmg),
# fired after the monster lands a successful hit (dmg may be 0)
def player_recoil(p: Player, m: Monster, dmg: int) -> None:
    """Ring of recoil: bite back 1 damage when you take a hit (can't kill)."""
    if dmg > 0 and wears_ring(p, "ring of recoil") and m["cur"] > 1:
        m["cur"] -= 1
        print("  " + paint("Your ring of recoil bites back for 1.", "teal"))


@extensible
def ring_of_life(p: Player) -> bool:
    """At a tenth of your health, a ring of life whisks you to safety."""
    cape = cape_perk(p, "defence")
    if not cape and not wears_ring(p, "ring of life"):
        return False
    if p.hp <= 0 or p.hp > max(1, p.max_hp // 10):
        return False
    if not cape:
        spend_ring(p, "ring of life")
    p.combat = None
    clear_status(p)
    banner("RING OF LIFE", color="bgreen", line_color="green")
    say(
        ("Your defence cape" if cape else "The ring flares, crumbles to dust — and")
        + " whisks you to Lumbridge, "
        "alive.",
        "bgreen",
        "bold",
    )
    p.location = "lumbridge_castle"
    return True


@extensible
def resolve_monster_hit(p: Player, m: Monster) -> str | None:
    """Monster swings at the player. Prints, drains prayer. Returns 'died' or None."""
    if m.pop("stunned", None):  # dazed by Torag's hammers etc.
        print("  " + paint(f"The {m['name']} reels, dazed — it misses its turn!", "teal"))
        return end_monster_turn(p)
    if m.get("boss"):
        handler = BOSS_TURN.get(m["name"])
        if handler:
            return handler(p, m)  # varied boss attacks (e.g. KBD breaths)
    if m.get("dragonfire") and random.random() < 0.30:
        say(f"The {m['name']} rears back and BREATHES FIRE!", "orange", "bold")
        dmg = dragonfire_adjust(p, random.randint(5, 18))
        p.hp -= dmg
        print(
            "  "
            + paint(f"The flames wash over you for {dmg}.", "bred")
            + "  "
            + paint("HP ", "white")
            + bar_meter(max(p.hp, 0), p.max_hp, 18)
        )
        return end_monster_turn(p)
    atype = monster_atk_type(m)
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    p_def_roll = player_def_roll(p, atype)
    if random.random() < accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, m["max_hit"])
        prot = "magic" if atype == "magic" else ("ranged" if atype == "ranged" else "melee")
        if p.prayer_protects(prot):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        hpbar = "  " + paint("HP ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 18)
        if dmg == 0:
            print("  " + paint(f"The {m['name']}'s blow grazes you. (0)", "grey") + hpbar)
        else:
            print("  " + paint(f"The {m['name']} hits you for {dmg}.", "bred") + hpbar)
        if p.hp > 0:
            player_recoil(p, m, dmg)
            if dmg > 0 and p.venge and m["cur"] > 0:
                p.venge = False  # Vengeance: one rebound per cast
                vd = max(1, int(dmg * 0.75))
                m["cur"] -= vd
                print(
                    "  " + paint(f'"Taste vengeance!" — {vd} damage rebounds!', "bmagenta", "bold")
                )
            eff = MONSTER_EFFECTS.get(m["name"])
            if eff:
                eff(p, m, dmg)
    else:
        print("  " + paint(f"You block {the(m)}.", "grey"))
    return end_monster_turn(p)

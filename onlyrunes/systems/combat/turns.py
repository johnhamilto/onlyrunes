"""The order of a turn, the same for every enemy.

    1. Poison bites                         `poison_bites`
    2. You act                              fight.py by hand, quickfight.py on its own
    3. The enemy acts, unless it is dazed   `monster_turn`, with an action from MONSTER_TURNS
    4. Prayers cost their points, once
    5. Somebody has won, or died, or the fight goes on
    6. A ring of life may save you          `ring_of_life`

An enemy only decides what happens in step 3. An action returns nothing: it does damage,
and step 5 reads the result. `m["turn"]` counts the turns the enemy has acted, from 1."""

from __future__ import annotations

import random
from typing import Literal

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, cape_perk, spend_ring, wears_ring
from onlyrunes.core.tables import MONSTER_EFFECTS, MONSTER_TURNS, Monster
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.attacks import Attack, make_attack, struck, wound
from onlyrunes.systems.combat.foes import foe_loses, the
from onlyrunes.systems.combat.formulas import dragonfire_adjust, monster_atk_type
from onlyrunes.systems.combat.status import clear_status, drain_prayer, tick_poison

Outcome = Literal["won", "died"] | None  # None: the fight goes on


def poison_bites(p: Player) -> bool:
    """Poison acts before you do. Did it kill you?"""
    if p.poison > 0:
        tick_poison(p)
    return p.hp <= 0


@extensible
def monster_turn(p: Player, m: Monster) -> Outcome:
    """Everything between your action and your next one."""
    if m.pop("stunned", None):  # dazed by Torag's hammers etc.
        print(
            "  "
            + paint(f"{the(m)[0].upper()}{the(m)[1:]} reels, dazed — it misses its turn!", "teal")
        )
    else:
        m["turn"] = m.get("turn", 0) + 1
        MONSTER_TURNS.get(m["name"], ordinary_turn)(p, m)
    drain_prayer(p)
    if p.hp <= 0:
        return "died"
    return "won" if m["cur"] <= 0 else None


def ordinary_turn(p: Player, m: Monster) -> None:
    """What an enemy does that registered nothing: hit you, or breathe fire if it can."""
    name = m["name"]
    if m.get("dragonfire") and random.random() < 0.30:
        say(f"The {name} rears back and BREATHES FIRE!", "orange", "bold")
        dmg = dragonfire_adjust(p, random.randint(5, 18))
        wound(p, m, dmg, f"The flames wash over you for {dmg}.")
        return
    make_attack(
        p,
        m,
        Attack(
            style=monster_atk_type(m),
            effect=MONSTER_EFFECTS.get(name),
            always=True,
            hit=f"The {name} hits you",
            graze=f"The {name}'s blow grazes you. (0)",
            miss=f"You block {the(m)}.",
        ),
    )


@struck.listen(order=1)
def _ring_of_recoil(p: Player, m: Monster, dmg: int) -> None:
    """It bites back for 1 when you take a hit, but never kills."""
    if wears_ring(p, "ring of recoil") and m["cur"] > 1:
        foe_loses(p, m, 1)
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
    banner("RING OF LIFE", color="bgreen")
    say(
        ("Your defence cape" if cape else "The ring flares, crumbles to dust — and")
        + " whisks you to Lumbridge, "
        "alive.",
        "bgreen",
        "bold",
    )
    p.location = "lumbridge_castle"
    return True

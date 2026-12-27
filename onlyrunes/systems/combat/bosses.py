"""The turn of a boss that picks from a list of attacks."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.core.animation import animate
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import bar_meter, paint, say
from onlyrunes.systems.combat.auto_care import note_threat
from onlyrunes.systems.combat.formulas import accuracy, dragonfire_adjust, player_def_roll
from onlyrunes.systems.combat.monster_turn import player_recoil
from onlyrunes.systems.combat.status import end_monster_turn


def boss_take_turn(p: Player, m: Monster, attacks: list[dict[str, Any]]) -> str | None:
    """Generic varied-moveset turn: pick a weighted attack, animate, hit, apply
    its effect. Used by bosses other than the KBD (which has bespoke logic)."""
    atk = random.choices(attacks, weights=[a["w"] for a in attacks])[0]
    animate(atk["builder"](), delay=0.12, center=True)
    say(f"{m['name'].title()} {atk['verb']} {atk['label']}!", *atk["color"])
    atype = atk.get("atype", "crush")
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    p_def_roll = player_def_roll(p, atype)
    if random.random() < accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, max(1, int(m["max_hit"] * atk["mult"])))
        if atk.get("dragonfire"):
            dmg = dragonfire_adjust(p, dmg)
        prot = "magic" if atype == "magic" else ("ranged" if atype == "ranged" else "melee")
        note_threat(m, prot, atk["mult"])
        if p.prayer_protects(prot):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        hpbar = "  " + paint("HP ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 18)
        if dmg == 0:
            print("  " + paint("Its blow grazes you. (0)", "grey") + hpbar)
        else:
            print("  " + paint(f"It hits you for {dmg}.", "bred") + hpbar)
            if p.hp > 0:
                player_recoil(p, m, dmg)
                if p.venge and m["cur"] > 0:
                    p.venge = False  # Vengeance works on bosses too
                    vd = max(1, int(dmg * 0.75))
                    m["cur"] -= vd
                    print(
                        "  "
                        + paint(f'"Taste vengeance!" — {vd} damage rebounds!', "bmagenta", "bold")
                    )
                if atk.get("effect"):
                    atk["effect"](p, m, dmg)
    else:
        print("  " + paint("You weather the blow.", "grey"))
    return end_monster_turn(p)

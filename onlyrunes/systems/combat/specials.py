"""Special attacks: which weapon has which, their cost, and using one."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, cape_perk
from onlyrunes.core.tables import Monster, command
from onlyrunes.core.term import bar_meter, paint, say
from onlyrunes.systems.combat.player_turn import resolve_player_hit

# --- Weapon special attacks (OSRS-style) -----------------------------------
# weapon -> its special: energy cost (%), number of hits, accuracy/damage
# multipliers, and an optional extra effect.
SPECIAL_ATTACKS: dict[str, dict[str, Any]] = {
    "dragon dagger": {
        "name": "Puncture",
        "cost": 25,
        "hits": 2,
        "acc": 1.15,
        "dmg": 1.15,
        "desc": "two lightning-fast stabs, +15% accuracy & damage",
    },
    "dragon mace": {
        "name": "Shatter",
        "cost": 25,
        "hits": 1,
        "acc": 1.25,
        "dmg": 1.5,
        "desc": "a colossal blow, +25% accuracy, +50% max hit",
    },
    "dragon longsword": {
        "name": "Cleave",
        "cost": 25,
        "hits": 1,
        "acc": 1.0,
        "dmg": 1.25,
        "desc": "a mighty cleave, +25% max hit",
    },
    "dragon scimitar": {
        "name": "Sever",
        "cost": 55,
        "hits": 1,
        "acc": 1.25,
        "dmg": 1.1,
        "desc": "a vicious slice, +25% accuracy, +10% max hit",
    },
    "granite maul": {
        "name": "Quick Smash",
        "cost": 50,
        "hits": 2,
        "acc": 1.0,
        "dmg": 1.0,
        "desc": "an instant second smash — two full hits",
    },
    "abyssal whip": {
        "name": "Energy Drain",
        "cost": 50,
        "hits": 1,
        "acc": 1.25,
        "dmg": 1.0,
        "energy": 25,
        "desc": "an accurate lash that restores 25 run energy",
    },
    "magic shortbow": {
        "name": "Snapshot",
        "cost": 55,
        "hits": 2,
        "acc": 0.9,
        "dmg": 1.0,
        "desc": "two arrows loosed at once, -10% accuracy",
    },
    "hill giant club": {
        "name": "Bone Crunch",
        "cost": 50,
        "hits": 1,
        "acc": 1.1,
        "dmg": 1.4,
        "desc": "a skull-rattling crunch, +10% accuracy, +40% max hit",
    },
}


@extensible
def spec_cost(p: Player, sp: dict[str, Any]) -> int:
    cost: int = sp["cost"]
    return round(cost * (0.9 if cape_perk(p, "attack") else 1))


@command("spec", "special")
def cmd_spec(p: Player, _a: str) -> None:
    """Show your weapon's special attack + energy (use 'spec' in combat)."""
    w = p.equipment.get("weapon")
    sp = SPECIAL_ATTACKS.get(w or "")
    e = int(p.spec_energy)
    print(
        "  "
        + paint("Special energy: ", "white")
        + bar_meter(e, 100, 20, fill_color="teal")
        + paint(f" {e}%", "teal")
    )
    if sp:
        say(f"  {w} — {sp['name']} ({spec_cost(p, sp)}%): {sp['desc']}", "bcyan")
        say("  Use 'spec' during combat to unleash it.", "grey")
    elif w:
        say(f"  Your {w} has no special attack.", "grey")
    else:
        say("  You have no weapon equipped.", "grey")
        say("  Weapons with specials: " + ", ".join(sorted(SPECIAL_ATTACKS)), "grey")


def do_special(p: Player, m: Monster) -> str | None:
    """Unleash the equipped weapon's special attack. Returns like an attack:
    'won', 'noattack' (turn not spent), or None."""
    w = p.equipment.get("weapon")
    sp = SPECIAL_ATTACKS.get(w or "")
    if not sp:
        say("Your weapon has no special attack. ('spec' lists them.)", "grey")
        return "noattack"
    if p.spec_energy < spec_cost(p, sp):
        say(
            f"Not enough special energy ({int(p.spec_energy)}%, need "
            f"{spec_cost(p, sp)}%). It recharges out of combat.",
            "byellow",
        )
        return "noattack"
    p.spec_energy -= spec_cost(p, sp)
    say(
        f"⚡ SPECIAL — {sp['name'].upper()}! " + paint(f"(-{spec_cost(p, sp)}% energy)", "grey"),
        "teal",
        "bold",
    )
    result = None
    for _ in range(sp["hits"]):
        r = resolve_player_hit(p, m, sp.get("acc", 1.0), sp.get("dmg", 1.0))
        if r == "noattack":  # e.g. out of ammo: refund, no turn
            p.spec_energy += spec_cost(p, sp)
            return "noattack"
        if r == "won":
            result = "won"
            break
    if sp.get("energy") and p.run_energy < 100:
        gain = min(100 - p.run_energy, sp["energy"])
        p.run_energy += gain
        print("  " + paint(f"You feel invigorated! (+{int(gain)} run energy)", "lime"))
    if result != "won" and sp.get("after"):  # godsword-style side effects
        sp["after"](p, m)
    return result

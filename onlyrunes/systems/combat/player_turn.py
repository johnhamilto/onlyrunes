"""Player turn."""

from __future__ import annotations

import random

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, trophy
from onlyrunes.core.tables import ITEMS, SPELLS, Monster
from onlyrunes.core.term import bar_meter, paint, say, session
from onlyrunes.systems.combat.foes import the
from onlyrunes.systems.combat.formulas import accuracy, player_attack
from onlyrunes.systems.combat.gear_effects import barrows_set, barrows_set_proc

VERB = {"stab": "stab", "slash": "slash", "crush": "crush", "ranged": "shoot", "magic": "blast"}


def attack_mods(p: Player, m: Monster, kind: str, att_roll: int, max_hit: int) -> tuple[int, int]:
    """Gear and task bonuses that depend on who you are fighting."""
    if barrows_set(p) == "dharok" and p.max_hp:  # the lower your hp, the harder you hit
        max_hit = int(max_hit * (1 + (1 - p.hp / p.max_hp)))
    task = p.slayer_task  # slayer helm/black mask ferocity
    if (
        task
        and task.get("remaining", 0) > 0
        and m["name"] == task.get("monster")
        and p.equipment.get("head") in ("slayer helmet", "black mask")
    ):
        att_roll = int(att_roll * 1.15)
        max_hit = max(1, int(max_hit * 1.15))
    wpn = p.equipment.get("weapon")  # dragon-hunter gear vs dragons
    if m.get("dragon") and ITEMS.get(wpn, {}).get("equip", {}).get("dragon_bane"):
        att_roll = int(att_roll * 1.2)
        max_hit = max(1, int(max_hit * 1.25))
    if m.get("flying") and kind == "melee":  # airborne foes shrug off melee
        max_hit = max(1, max_hit // 2)
    return att_roll, max_hit


@extensible
def resolve_player_hit(
    p: Player, m: Monster, acc_mult: float = 1.0, dmg_mult: float = 1.0
) -> str | None:
    """One player swing at m. Prints. Returns 'won', 'noattack', or None.
    acc_mult/dmg_mult let special attacks boost the roll (default: normal)."""
    atk = player_attack(p, m)
    if atk is None:
        return "noattack"
    kind, atype, att_roll, max_hit = atk
    if acc_mult != 1.0:
        att_roll = int(att_roll * acc_mult)
    if dmg_mult != 1.0:
        max_hit = max(1, int(max_hit * dmg_mult))
    barrows = barrows_set(p)
    att_roll, max_hit = attack_mods(p, m, kind, att_roll, max_hit)
    def_bonus = m.get("dbonus", {}).get(atype, 0)  # monster's defence vs this type
    def_roll = (m["defence"] + 9) * (def_bonus + 64)
    hit = random.random() < accuracy(att_roll, def_roll)
    fang = kind == "melee" and p.equipment.get("weapon") == "osmumten's fang"
    if fang and not hit and atype == "stab":  # a second try to hit
        hit = random.random() < accuracy(att_roll, def_roll)
    if not hit and barrows == "verac" and random.random() < 0.25:
        hit = True
        print("  " + paint("Verac's aura pierces its guard!", "bmagenta"))
    if hit:
        dmg = (
            random.randint(0, max_hit)
            if not fang
            else random.randint(
                int(max_hit * 0.15), max_hit if acc_mult > 1 else int(max_hit * 0.85)
            )
        )
        if dmg and trophy(p, m):  # +3% on average
            dmg += int(dmg * 0.03 + random.random())
        m["cur"] -= dmg
        if m.get("carapace") and not m.get("phase2") and atype != "crush" and dmg > 1:
            dmg = max(1, dmg // 2)
            m["cur"] += dmg  # give back the halved portion
            print("  " + paint("Her carapace turns the blow — only CRUSH bites deep!", "byellow"))
        if m.get("corporeal") and dmg > 1 and "spear" not in (p.equipment.get("weapon") or ""):
            m["cur"] += dmg - max(1, dmg // 2)
            dmg = max(1, dmg // 2)
            print(
                "  "
                + paint(
                    "Its hide swallows the blow — only SPEARS pierce the Corporeal Beast!",
                    "byellow",
                )
            )
        if m.get("pick_only") and dmg > 1 and not p.find_tool("pickaxe"):
            m["cur"] += dmg - max(1, dmg // 2)
            dmg = max(1, dmg // 2)
            print(
                "  "
                + paint("Stone shrugs off steel — bring a PICKAXE to crack Zalcano!", "byellow")
            )
        if m.get("needs_water") and dmg > 1 and not p.has("bucket of water"):
            m["cur"] += dmg - max(1, dmg // 2)
            dmg = max(1, dmg // 2)
            print(
                "  "
                + paint(
                    "His heat softens your blade mid-swing — a BUCKET OF WATER would keep it cool!",
                    "orange",
                )
            )
        if m.get("mage_only") and kind != "magic" and dmg > 0:
            m["cur"] += dmg
            dmg = 0
            print("  " + paint('Kolodion swats it aside: "MAGIC, in MY arena!"', "bmagenta"))
        if m["cur"] <= 0 and m.get("transform") and not m.get("phase2"):
            m["phase2"] = True
            m["cur"] = m["hp"]
            if m.get("transform_flies"):
                m["flying"] = True
            say(
                m.get(
                    "transform_msg",
                    "The carapace SPLITS — the Kalphite Queen sheds her "
                    "shell and takes wing, reborn!",
                ),
                "bmagenta",
                "bold",
            )
        if m["cur"] <= 0 and m.get("finisher") and not p.has(m["finisher"]):
            m["cur"] = max(1, int(m["hp"] * 0.3))
            print(
                "  "
                + paint(
                    f"The {m['name']} starts to crumble \u2014 "
                    f"then its stone knits back together! "
                    f"(finish it with a {m['finisher']})",
                    "byellow",
                )
            )
        if dmg > 0 and kind == "magic" and m["cur"] > 0 and session.spell_cast:
            _sp = SPELLS.get(session.spell_cast)
            if _sp and _sp.get("effect"):
                _sp["effect"](p, m, dmg)  # ancient magicks bite twice
        if dmg > 0 and barrows and m["cur"] > 0:
            barrows_set_proc(p, m, barrows, kind, dmg)
        bar = bar_meter(max(m["cur"], 0), m["hp"], 18, fill_color="bred")
        if dmg == 0:
            print(
                "  "
                + paint(f"Your {VERB[atype]} glances off the {m['name']}. (0)", "grey")
                + "  "
                + bar
            )
        elif max_hit and dmg >= max_hit:
            print(
                "  "
                + paint(f"★ MAX HIT! You {VERB[atype]} {the(m)} for {dmg}!", "byellow", "bold")
                + "  "
                + bar
            )
        else:
            print("  " + paint(f"You {VERB[atype]} {the(m)} for {dmg}!", "bgreen") + "  " + bar)
        if dmg > 0 and m.get("recoil"):  # spiky hide bites back (never lethal)
            hurt = min(m["recoil"], p.hp - 1)
            if hurt > 0:
                p.hp -= hurt
                print("  " + paint(f"Its spiked hide recoils — you take {hurt}!", "orange"))
    else:
        miss = "splash on" if kind == "magic" else "fail to hit"
        print("  " + paint(f"You {miss} {the(m)}.", "grey"))
    return "won" if m["cur"] <= 0 else None

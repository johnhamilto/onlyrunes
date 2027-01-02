"""The player's swing: does it hit, for how much, and what follows from it."""

from __future__ import annotations

import random
from collections.abc import Callable

from onlyrunes.core.gear import equip_stats
from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, on_task, trophy
from onlyrunes.core.tables import SPELLS, Monster
from onlyrunes.core.term import live_meter, paint, session
from onlyrunes.systems.combat.foes import refuses_to_die, the
from onlyrunes.systems.combat.formulas import accuracy, player_attack
from onlyrunes.systems.combat.gear_effects import barrows_set, barrows_set_proc

VERB = {"stab": "stab", "slash": "slash", "crush": "crush", "ranged": "shoot", "magic": "blast"}


def attack_mods(p: Player, m: Monster, kind: str, att_roll: int, max_hit: int) -> tuple[int, int]:
    """Gear and task bonuses that depend on who you are fighting."""
    if barrows_set(p) == "dharok" and p.max_hp:  # the lower your hp, the harder you hit
        max_hit = int(max_hit * (1 + (1 - p.hp / p.max_hp)))
    if on_task(p, m["name"]) and p.equipment.get("head") in ("slayer helmet", "black mask"):
        att_roll = int(att_roll * 1.15)
        max_hit = max(1, int(max_hit * 1.15))
    if m.get("dragon") and equip_stats(p.equipment.get("weapon")).get("dragon_bane"):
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
    att_roll, max_hit = attack_mods(p, m, kind, att_roll, max_hit)
    fang = kind == "melee" and p.equipment.get("weapon") == "osmumten's fang"
    if not _lands(p, m, atype, att_roll, fang):
        miss = "splash on" if kind == "magic" else "fail to hit"
        print("  " + paint(f"You {miss} {the(m)}.", "grey"))
        return "won" if m["cur"] <= 0 else None
    low, high = 0, max_hit
    if fang:  # its damage stays away from both ends, except on a special
        low, high = int(max_hit * 0.15), max_hit if acc_mult > 1 else int(max_hit * 0.85)
    dmg = random.randint(low, high)
    if dmg and trophy(p, m):  # +3% on average
        dmg += int(dmg * 0.03 + random.random())
    m["cur"] -= dmg
    dmg = _resisted(p, m, kind, atype, dmg)
    refuses_to_die(p, m)
    _hit_effects(p, m, kind, dmg)
    _say_hit(m, atype, dmg, max_hit)
    if dmg > 0 and m.get("recoil"):  # spiky hide bites back (never lethal)
        hurt = min(m["recoil"], p.hp - 1)
        if hurt > 0:
            p.hp -= hurt
            print("  " + paint(f"Its spiked hide recoils — you take {hurt}!", "orange"))
    return "won" if m["cur"] <= 0 else None


def _lands(p: Player, m: Monster, atype: str, att_roll: int, fang: bool) -> bool:
    """Roll to hit, with the second chances some weapons give."""
    def_bonus = m.get("dbonus", {}).get(atype, 0)  # monster's defence vs this type
    chance = accuracy(att_roll, (m["defence"] + 9) * (def_bonus + 64))
    if random.random() < chance:
        return True
    if fang and atype == "stab" and random.random() < chance:
        return True
    if barrows_set(p) == "verac" and random.random() < 0.25:
        print("  " + paint("Verac's aura pierces its guard!", "bmagenta"))
        return True
    return False


#: monsters that take half damage: (their flag, do you have the answer?, what is said, colour)
_HALVED: list[tuple[str, Callable[[Player], bool], str, str]] = [
    (
        "corporeal",
        lambda p: "spear" in (p.equipment.get("weapon") or ""),
        "Its hide swallows the blow — only SPEARS pierce the Corporeal Beast!",
        "byellow",
    ),
    (
        "pick_only",
        lambda p: bool(p.find_tool("pickaxe")),
        "Stone shrugs off steel — bring a PICKAXE to crack Zalcano!",
        "byellow",
    ),
    (
        "needs_water",
        lambda p: p.has("bucket of water"),
        "His heat softens your blade mid-swing — a BUCKET OF WATER would keep it cool!",
        "orange",
    ),
]


def _resisted(p: Player, m: Monster, kind: str, atype: str, dmg: int) -> int:
    """Give back the damage that this monster shrugs off; returns what is left of it."""
    if m.get("carapace") and not m.get("phase2") and atype != "crush" and dmg > 1:
        dmg = max(1, dmg // 2)
        m["cur"] += dmg
        print("  " + paint("Her carapace turns the blow — only CRUSH bites deep!", "byellow"))
    for flag, answered, text, color in _HALVED:
        if m.get(flag) and dmg > 1 and not answered(p):
            m["cur"] += dmg - max(1, dmg // 2)
            dmg = max(1, dmg // 2)
            print("  " + paint(text, color))
    if m.get("mage_only") and kind != "magic" and dmg > 0:
        m["cur"] += dmg
        dmg = 0
        print(
            "  "
            + paint(
                f"{the(m)[0].upper()}{the(m)[1:]} swats it aside. Only magic hurts in the arena.",
                "bmagenta",
            )
        )
    return dmg


def _leech(p: Player, m: Monster, kind: str, dmg: int) -> None:
    """The Sanguinesti staff: one hit in five does 8 more, and heals half of the damage."""
    staff = equip_stats(p.equipment.get("weapon")).get("leech")
    if not staff or kind != "magic" or dmg <= 0 or random.random() >= staff:
        return
    m["cur"] -= 8
    healed = min((dmg + 8) // 2, max(0, p.max_hp - p.hp))
    p.hp += healed
    print("  " + paint(f"The staff drinks: 8 more damage, and you heal {healed}.", "bred"))


def _blood_fury(p: Player, kind: str, dmg: int) -> None:
    """The amulet of blood fury: one melee hit in five heals you for 30% of it."""
    share = equip_stats(p.equipment.get("amulet")).get("blood")
    if not share or kind != "melee" or dmg <= 0 or p.hp >= p.max_hp or random.random() >= 0.2:
        return
    healed = min(max(1, int(dmg * share)), p.max_hp - p.hp)
    p.hp += healed
    print("  " + paint(f"Your amulet drinks, and you heal {healed}.", "bred"))


def _hit_effects(p: Player, m: Monster, kind: str, dmg: int) -> None:
    """What the spell or the armour set adds to a hit that did damage."""
    if dmg > 0 and kind == "magic" and m["cur"] > 0 and session.spell_cast:
        effect = SPELLS.get(session.spell_cast, {}).get("effect")
        if effect:
            effect(p, m, dmg)  # ancient magicks bite twice
    _leech(p, m, kind, dmg)
    _blood_fury(p, kind, dmg)
    barrows = barrows_set(p)
    if dmg > 0 and barrows and m["cur"] > 0:
        barrows_set_proc(p, m, barrows, kind, dmg)


def _say_hit(m: Monster, atype: str, dmg: int, max_hit: int) -> None:
    if dmg == 0:
        text = paint(f"Your {VERB[atype]} glances off {the(m)}. (0)", "grey")
    elif max_hit and dmg >= max_hit:
        text = paint(f"★ MAX HIT! You {VERB[atype]} {the(m)} for {dmg}!", "byellow", "bold")
    else:
        text = paint(f"You {VERB[atype]} {the(m)} for {dmg}!", "bgreen")
    print("  " + text + live_meter("", m["cur"], m["hp"], 18, "bred"))

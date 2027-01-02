"""Attack rolls, maximum hits, accuracy and defence rolls."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.core.gear import AKEY, DKEY, ammo_fits, ammo_need, equip_stats
from onlyrunes.core.player import Player, best_ammo, cape_perk
from onlyrunes.core.tables import ITEMS, SPELLS, Monster
from onlyrunes.core.term import paint, say, session
from onlyrunes.systems.character.consumables import potion_on
from onlyrunes.systems.character.spells import (
    casts_left,
    casts_said,
    pay_runes,
    say_short,
    warn_when_few,
)
from onlyrunes.systems.raids.state import raid_of


def accuracy(att_roll: float, def_roll: float) -> float:
    # clamp rolls so heavy off-style gear (very negative bonuses) can't push the
    # probability below 0 / above 1 — keeps the result a sane [0,1] chance.
    att_roll = max(0, att_roll)
    def_roll = max(0, def_roll)
    if att_roll > def_roll:
        return 1 - (def_roll + 2) / (2 * (att_roll + 1))
    return att_roll / (2 * (def_roll + 1))


def style_atk_bonus(p: Player) -> int:
    """The player's offensive accuracy bonus for their current combat style."""
    if p.style == "ranged":
        return p.equip_bonus("arange")
    if p.style == "magic":
        return p.equip_bonus("amagic")
    atype = p.attack_type
    return p.equip_bonus(AKEY.get(atype, "aslash"))


Attack = tuple[str, str, int, int]  # (kind, attack type, attack roll, max hit)


def player_attack(p: Player, m: Monster) -> Attack | None:
    """One player attack, or None (and says why) when it cannot be made."""
    if p.style == "ranged":
        return _ranged_attack(p)
    if p.style == "magic":
        return _magic_attack(p)
    return melee_attack(p)


def melee_attack(p: Player) -> Attack:
    """Accuracy uses the chosen attack type; damage uses the strength bonus."""
    atype = p.attack_type
    if atype not in ("stab", "slash", "crush"):
        atype = "slash"
    atk_bonus = p.equip_bonus(AKEY[atype])
    str_bonus = p.equip_bonus("str")
    att_lvl = int(p.lvl("attack") * p.prayer_mult("attack"))
    str_lvl = int(p.lvl("strength") * p.prayer_mult("strength"))
    att_roll = (att_lvl + 9) * (atk_bonus + 64)
    max_hit = int(0.5 + (str_lvl + 9) * (str_bonus + 64) / 640) + cape_perk(p, "strength")
    return ("melee", atype, att_roll, max_hit)


def _ranged_attack(p: Player) -> Attack | None:
    bow = p.equipment["weapon"]
    if not bow or "arange" not in equip_stats(bow):
        say("You need a bow equipped to use ranged.")
        return None
    ammo = None
    if equip_stats(bow).get("thrown"):
        if not p.take(bow):
            p.equipment["weapon"] = None  # that was the last one
    elif not equip_stats(bow).get("self_ammo"):  # the blowpipe feeds itself
        ammo = _loaded_ammo(p, bow)
        if not ammo:
            return None
    acc, rstr = p.equip_bonus("arange"), p.equip_bonus("rstr")
    if p.equipment["weapon"] is None:  # the last one thrown still counts
        acc += equip_stats(bow)["arange"]
        rstr += equip_stats(bow)["rstr"]
    eff = p.lvl("ranged") + 9
    att_roll = int(eff * p.prayer_mult("ranged")) * (acc + 64)
    max_hit = int(
        0.5 + int(eff * max(p.prayer_mult("ranged"), p.prayer_mult("rstr"))) * (rstr + 64) / 640
    )
    if ammo:
        _use_ammo(p, ammo)
    return ("ranged", "ranged", att_roll, max_hit)


def _loaded_ammo(p: Player, bow: str) -> str | None:
    """The ammo worn, or the best carried when that is none or the wrong kind."""
    ammo = p.equipment["ammo"]
    if ammo_fits(bow, ammo):
        return ammo
    ammo = best_ammo(p, bow)
    if not ammo:
        say(f"You have nothing your {bow} can fire. {ammo_need(bow)}", "byellow")
        return None
    p.equip_item(ammo, silent=True)
    say(f"You load your {bow} with {ammo}.", "grey")
    return ammo


def _use_ammo(p: Player, ammo: str) -> None:
    keep = equip_stats(p.equipment.get("cape")).get("ammo_save", 0)  # Ava's devices
    if cape_perk(p, "ranged"):
        keep = max(keep, ITEMS["ava's accumulator"]["equip"]["ammo_save"])
    if keep and random.random() < keep:
        return
    if not p.take(ammo):
        p.equipment["ammo"] = None  # that was the last one


def _magic_roll(p: Player, bonus: int) -> int:
    return (int(p.lvl("magic") * p.prayer_mult("magic")) + 9) * (bonus + 64)


def _magic_attack(p: Player) -> Attack | None:
    weapon = equip_stats(p.equipment.get("weapon"))
    bonus, damage = p.equip_bonus("amagic"), p.equip_bonus("mdmg")
    fed = weapon.get("rune_fed")
    if fed and not pay_runes(p, fed):
        say_short(p, str(p.equipment["weapon"]), fed)
        return None
    if weapon.get("multiplies"):  # Tumeken's shadow multiplies the magic gear you wear
        kind = raid_of(p)
        times = kind.magic_times if kind else 3
        more = min(1.0, damage * times / 100)
        max_hit = int((p.lvl("magic") // 3 + 1) * (more + p.prayer_mult("mdmg")))
        return ("magic", "magic", _magic_roll(p, bonus * times), max_hit)
    if weapon.get("powered"):  # trident-class: casts its own magic
        top = max(weapon["powered"], p.lvl("magic") // 3 if fed else 0)
    else:
        spell = _cast_autocast(p)
        if not spell:
            return None
        top = spell["max"]
    # magic-damage gear (ahrim's, nightmare staff) raises the cap
    max_hit = int(top * (damage / 100 + p.prayer_mult("mdmg")))
    return ("magic", "magic", _magic_roll(p, bonus), max_hit)


def say_magic_ready(p: Player) -> None:
    """As a fight begins: how many casts the runes are good for."""
    weapon = p.equipment.get("weapon") or ""
    fed, spell = equip_stats(weapon).get("rune_fed"), SPELLS.get(p.autocast)
    if fed:
        say(casts_said(p, weapon, fed), "grey")
    elif spell and not equip_stats(weapon).get("powered"):
        say(casts_said(p, p.autocast, spell["runes"]), "grey")


def _cast_autocast(p: Player) -> dict[str, Any] | None:
    """Pay for the chosen combat spell and return it, or say what is missing."""
    spell = SPELLS.get(p.autocast)
    if not spell or spell["type"] != "combat":
        say("Set a combat spell with 'autocast <spell>'.")
        return None
    book = spell.get("book", "standard")
    if book != p.spellbook:
        say(f"{p.autocast.title()} belongs to the {book} spellbook — swap books at its altar.")
        return None
    if p.lvl("magic") < spell["lvl"]:
        say(f"You need magic level {spell['lvl']} to cast {p.autocast}.")
        return None
    had = casts_left(p, spell["runes"])
    if not pay_runes(p, spell["runes"]):
        say_short(p, p.autocast)
        return None
    warn_when_few(p, p.autocast, spell["runes"], had and had[0])
    p.gain_xp("magic", max(1, spell["xp"] // 2))  # xp per cast, OSRS-style
    session.spell_cast = p.autocast
    return spell


def dragonfire_adjust(p: Player, dmg: int) -> int:
    """Dragonfire burns through armour — unless a dragon shield soaks it."""
    shield = p.equipment.get("shield")
    shielded = shield in ("anti-dragon shield", "dragonfire ward")
    if potion_on(p, "superfire") or (shielded and potion_on(p, "fire")):
        print("  " + paint("The flames roll off you.", "bcyan"))
        return 0
    if potion_on(p, "fire"):
        print("  " + paint("Your antifire takes the worst of the flames.", "bcyan"))
        return dmg // 3
    if shielded:
        print("  " + paint(f"Your {shield} deflects the worst of the flames!", "bcyan"))
        return dmg // 3
    print(
        "  "
        + paint("The dragonfire sears you — an anti-dragon shield would protect you!", "orange")
    )
    return int(dmg * 1.5)


def monster_atk_type(m: Monster) -> str:
    """The damage type a monster attacks with (stab/slash/crush/magic/ranged)."""
    kinds: list[str] = m.get("atktype") or []
    for kind in kinds:
        if kind in DKEY:
            return kind
    return "crush"  # 'melee'/'dragonfire'/unknown -> crush


def player_def_roll(p: Player, atype: str) -> int:
    """Player's defence roll against an incoming attack of the given type."""
    def_lvl = int(p.lvl("defence") * p.prayer_mult("defence"))
    return (def_lvl + 9) * (p.equip_bonus(DKEY[atype]) + 64)

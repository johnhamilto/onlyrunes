"""Combat."""

from __future__ import annotations

import random

from onlyrunes.core.gear import AKEY, DKEY, ammo_fits, ammo_need
from onlyrunes.core.player import Player, best_ammo, cape_perk
from onlyrunes.core.tables import ITEMS, SPELLS, Monster
from onlyrunes.core.term import paint, say, session
from onlyrunes.systems.character.consumables import potion_on


def accuracy(att_roll: int, def_roll: int) -> float:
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


def player_attack(p: Player, m: Monster) -> tuple[str, str, int, int] | None:
    """Return (kind, atype, att_roll, max_hit) for one player attack, or None."""
    if p.style == "ranged":
        bow = p.equipment["weapon"]
        ammo = p.equipment["ammo"]
        if not bow or "arange" not in ITEMS[bow].get("equip", {}):
            say("You need a bow equipped to use ranged.")
            return None
        self_ammo = ITEMS[bow].get("equip", {}).get("self_ammo")
        if not self_ammo and not ammo_fits(bow, ammo):  # empty, or the wrong kind
            ammo = best_ammo(p, bow)
            if not ammo:
                say(f"You have nothing your {bow} can fire. {ammo_need(bow)}", "byellow")
                return None
            p.equip_item(ammo, silent=True)
            say(f"You load your {bow} with {ammo}.", "grey")
        acc = p.equip_bonus("arange")
        rstr = p.equip_bonus("rstr")
        eff = p.lvl("ranged") + 9
        att_roll = int(eff * p.prayer_mult("ranged")) * (acc + 64)
        max_hit = int(
            0.5 + int(eff * max(p.prayer_mult("ranged"), p.prayer_mult("rstr"))) * (rstr + 64) / 640
        )
        if not self_ammo:  # the blowpipe feeds itself
            keep = (
                ITEMS.get(p.equipment.get("cape"), {}).get("equip", {}).get("ammo_save", 0)
            )  # Ava's devices
            if cape_perk(p, "ranged"):
                keep = max(keep, ITEMS["ava's accumulator"]["equip"]["ammo_save"])
            if keep and random.random() < keep:
                pass
            elif p.has(ammo):
                p.take(ammo)  # consume one arrow
            else:
                p.equipment["ammo"] = None  # that was the last one
        return ("ranged", "ranged", att_roll, max_hit)
    if p.style == "magic":
        wpn = p.equipment.get("weapon")
        powered = ITEMS.get(wpn, {}).get("equip", {}).get("powered") if wpn else None
        fed = ITEMS.get(wpn, {}).get("equip", {}).get("rune_fed")
        if fed:  # Tumeken's shadow multiplies the magic gear you wear
            if not consume_runes(p, fed):
                say("Tumeken's shadow needs 2 soul runes and 5 chaos runes a cast.")
                return None
            times = 4 if p.raid else 3
            att_roll = (int(p.lvl("magic") * p.prayer_mult("magic")) + 9) * (
                p.equip_bonus("amagic") * times + 64
            )
            more = min(1.0, p.equip_bonus("mdmg") * times / 100)
            max_hit = int((p.lvl("magic") // 3 + 1) * (more + p.prayer_mult("mdmg")))
            return ("magic", "magic", att_roll, max_hit)
        if powered:  # trident-class: casts its own magic
            att_roll = (int(p.lvl("magic") * p.prayer_mult("magic")) + 9) * (
                p.equip_bonus("amagic") + 64
            )
            max_hit = int(powered * (p.equip_bonus("mdmg") / 100 + p.prayer_mult("mdmg")))
            return ("magic", "magic", att_roll, max_hit)
        spell = SPELLS.get(p.autocast)
        if not spell or spell["type"] != "combat":
            say("Set a combat spell with 'autocast <spell>'.")
            return None
        if spell.get("book", "standard") != p.spellbook:
            say(
                f"{p.autocast.title()} belongs to the "
                f"{spell.get('book', 'standard')} spellbook — swap books "
                "at its altar."
            )
            return None
        if p.lvl("magic") < spell["lvl"]:
            say(f"You need magic level {spell['lvl']} to cast {p.autocast}.")
            return None
        if not consume_runes(p, spell["runes"]):
            say(f"You don't have the runes for {p.autocast}.")
            return None
        p.gain_xp("magic", max(1, spell["xp"] // 2))  # xp per cast, OSRS-style
        session.spell_cast = p.autocast
        att_roll = (int(p.lvl("magic") * p.prayer_mult("magic")) + 9) * (
            p.equip_bonus("amagic") + 64
        )
        # magic-damage gear (ahrim's, nightmare staff) raises the spell cap
        max_hit = int(spell["max"] * (p.equip_bonus("mdmg") / 100 + p.prayer_mult("mdmg")))
        return ("magic", "magic", att_roll, max_hit)
    # melee: accuracy uses the chosen attack type; damage uses strength bonus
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
    for t in m.get("atktype") or []:
        if t in DKEY:
            return t
    return "crush"  # 'melee'/'dragonfire'/unknown -> crush


def player_def_roll(p: Player, atype: str) -> int:
    """Player's defence roll against an incoming attack of the given type."""
    def_lvl = int(p.lvl("defence") * p.prayer_mult("defence"))
    return (def_lvl + 9) * (p.equip_bonus(DKEY[atype]) + 64)


def consume_runes(p: Player, runes: dict[str, int]) -> bool:
    # staves provide unlimited runes of their element
    provided = set()
    for slot, item in p.equipment.items():
        if item and "provides" in ITEMS.get(item, {}):
            provided.add(ITEMS[item]["provides"])
    needed = {r: q for r, q in runes.items() if r not in provided}
    for r, q in needed.items():
        if not p.has(r, q):
            return False
    if needed and cape_perk(p, "magic") and random.random() < 0.10:
        return True
    for r, q in needed.items():
        p.take(r, q)
    return True

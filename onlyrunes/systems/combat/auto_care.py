"""Auto-fight helpers that choose a protection prayer and drink potions."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import BROTHERS, POTIONS, PRAYERS, Monster
from onlyrunes.core.term import say
from onlyrunes.systems.character.consumables import potion_on
from onlyrunes.systems.combat.boss_access import auto_on
from onlyrunes.systems.combat.formulas import monster_atk_type
from onlyrunes.systems.skills.potions import cmd_drink
from onlyrunes.systems.skills.prayer import in_book, overhead
from onlyrunes.systems.skills.slayer_unlocks import AUTO_RESTORE_AT


def _worth_it(p: Player, m: Monster) -> bool:
    """Weak monsters are not worth prayer points or potions."""
    return bool(m.get("boss")) or m["max_hit"] * 10 >= p.max_hp


def note_threat(m: Monster, kind: str, weight: float) -> None:
    """Remember which attack styles a boss has shown in this fight."""
    seen = m.setdefault("threat", {})
    seen[kind] = seen.get(kind, 0) + weight


def threat(m: Monster) -> str | None:
    """The attack style to protect against, from what a player could see."""
    if m["name"].startswith("verac"):
        return None  # his flail goes through prayer
    if m["name"] in BROTHERS:
        t = BROTHERS[m["name"]]
    elif m.get("shows"):  # a boss that changes how it attacks
        t = m["shows"]
    elif m.get("threat"):
        t = max(m["threat"], key=m["threat"].get)
    else:
        t = m.get("hun_style") or monster_atk_type(m)
    return t if t in ("magic", "ranged") else "melee"


def auto_pray(p: Player, m: Monster) -> None:
    if not auto_on(p, "auto prayer") or p.prayer_points <= 0 or not _worth_it(p, m):
        return
    want = next(
        (
            n
            for n, (lvl, _d, _b, prot) in PRAYERS.items()
            if prot and prot == threat(m) and p.lvl("prayer") >= lvl and in_book(p, n)
        ),
        None,
    )
    if "soul split" in p.active_prayers:  # your choice over a deflect curse
        return
    keep = [n for n in p.active_prayers if not overhead(n) or not want]
    keep = [n for n in keep if not PRAYERS[n][3]]
    p.active_prayers = keep + ([want] if want else [])


def _auto_drink(p: Player, pot: str) -> None:
    cmd_drink(p, pot)
    drank = p.auto_drank
    if drank is not None:
        drank[pot] = drank.get(pot, 0) + 1


def auto_boost(p: Player, m: Monster) -> None:
    """Before the fight: one boost per combat skill that has none."""
    if not auto_on(p, "auto potions"):
        return
    if m.get("fiery") and not potion_on(p, "fire") and not potion_on(p, "superfire"):
        pot = next((n for n in ("super antifire", "antifire") if p.has(n)), None)
        if pot:
            _auto_drink(p, pot)
    if not _worth_it(p, m):
        return
    skills = {"ranged": ("ranged", "defence"), "magic": ("magic", "defence")}.get(
        p.style, ("attack", "strength", "defence")
    )
    if p.stat_boost.get(skills[0], 0) <= 0:
        pot = next(
            (
                n
                for n in ("overload", "super combat")
                if p.has(n) and skills[0] in POTIONS[n]["effect"][1]
            ),
            None,
        )
        if pot:
            _auto_drink(p, pot)
    for skill in skills:
        if p.stat_boost.get(skill, 0) <= 0:
            pot = next(
                (
                    n
                    for n in (
                        f"super {skill}",
                        f"{skill} potion",
                        {"ranged": "ranging potion"}.get(skill, ""),
                    )
                    if p.has(n)
                ),
                None,
            )
            if pot:
                _auto_drink(p, pot)


def _sip_prayer(p: Player) -> bool:
    """A prayer potion, or else a super restore, once a quarter of your prayer is left."""
    pot = next((n for n in ("prayer potion", "super restore") if p.has(n)), None)
    if not pot or p.prayer_points > p.prayer_max() * 0.25:
        return False
    held = p.count(pot)
    _auto_drink(p, pot)
    return p.count(pot) < held  # a raid can forbid it


def sip_by_reflex(p: Player) -> bool:
    """In a fight that you play yourself, for as long as a prayer is on."""
    if not p.active_prayers or not auto_on(p, "auto potions") or not _sip_prayer(p):
        return False
    say("  (auto potions: you drank as your prayer ran low. 'auto potions off' stops it)", "grey")
    return True


def auto_sip(p: Player, m: Monster) -> bool:
    """During the fight. True if the turn went on a drink, as it does when you
    drink by hand."""
    if not auto_on(p, "auto potions"):
        return False
    praying = p.active_prayers or (
        auto_on(p, "auto prayer") and _worth_it(p, m) and threat(m) and p.lvl("prayer") >= 37
    )
    if praying and _sip_prayer(p):
        return True
    if max(p.stat_drain.values(), default=0) >= AUTO_RESTORE_AT:
        pot = next((n for n in ("restore potion", "super restore") if p.has(n)), None)
        if pot:
            _auto_drink(p, pot)
            return True
    if p.poison >= 4:
        pot = next((n for n in ("superantipoison", "antipoison") if p.has(n)), None)
        if pot:
            _auto_drink(p, pot)
            return True
    return False

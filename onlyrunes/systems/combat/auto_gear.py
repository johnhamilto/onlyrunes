"""Auto-fight helper that swaps carried gear to suit the monster."""

from __future__ import annotations

from onlyrunes.core.gear import equip_stats
from onlyrunes.core.player import Player, best_ammo, on_task
from onlyrunes.core.tables import Monster
from onlyrunes.core.term import say
from onlyrunes.systems.character.outfits import can_wear
from onlyrunes.systems.combat.boss_access import auto_on
from onlyrunes.systems.combat.formulas import accuracy, melee_attack


def _two_handed(item: str | None) -> bool:
    return bool(equip_stats(item).get("two_handed"))


def _melee_value(p: Player, m: Monster, weapon: str | None) -> tuple[float, str]:
    """(average damage per swing before misses are rolled, best stance)"""
    worn, stance = p.equipment, p.attack_type
    p.equipment = dict(worn, weapon=weapon)
    best = (-1.0, stance)
    for t in ("stab", "slash", "crush"):
        p.attack_type = t
        _kind, _type, roll, top = melee_attack(p)
        att, hit = float(roll), float(top)
        if m.get("dragon") and equip_stats(weapon).get("dragon_bane"):
            att, hit = att * 1.2, hit * 1.25
        if m.get("carapace") and t != "crush":
            hit /= 2
        if m.get("corporeal") and "spear" not in (weapon or ""):
            hit /= 2
        foe = (m["defence"] + 9) * (m.get("dbonus", {}).get(t, 0) + 64)
        best = max(best, (accuracy(att, foe) * hit, t), key=lambda b: b[0])
    p.equipment, p.attack_type = worn, stance
    return best


def _first(pool: list[str], *names: str) -> str | None:
    return next((n for n in names if n in pool), None)


def _suited_helm(p: Player, m: Monster, pool: list[str]) -> str | None:
    name, task = m["name"], on_task(p, m["name"])
    helm = None
    if name in ("banshee", "aberrant spectre") or task:
        helm = _first(pool, "slayer helmet")
    if not helm and name == "banshee":
        helm = _first(pool, "earmuffs")
    if not helm and task:
        helm = _first(pool, "black mask")
    return helm


def _suited_shield(m: Monster, pool: list[str]) -> str | None:
    if m.get("fiery"):
        return _first(pool, "dragonfire ward", "anti-dragon shield")
    return _first(pool, "mirror shield") if m["name"] == "basilisk" else None


def _suited_blade(
    p: Player, m: Monster, arms: list[str], now: str | None, shield: str | None
) -> str | None:
    """The melee weapon for this monster: the one in hand, unless another has an edge."""

    def value(w: str | None) -> float:
        return _melee_value(p, m, w)[0]

    arms = [w for w in arms if "arange" not in equip_stats(w)]
    special = [
        w
        for w in arms
        if (m.get("dragon") and equip_stats(w).get("dragon_bane"))
        or (m.get("corporeal") and "spear" in w)
        or m.get("carapace")
    ]
    best = max([now, *special], key=value)
    if shield and _two_handed(best):  # is a free hand worth the swap?
        one = max((w for w in arms if not _two_handed(w)), key=value, default=None)
        if one and value(one) >= value(best) * 0.6:
            best = one
    return best


def _suited_gear(
    p: Player, m: Monster, base: dict[str, str | None], stance: str
) -> tuple[dict[str, str | None], str]:
    """The base outfit with pieces swapped for this monster, and the stance."""
    want = dict(base)
    pool = [
        i
        for i in sorted(set(p.inventory) | set(filter(None, p.equipment.values())))
        if can_wear(p, i)
    ]
    arms = [i for i in pool if equip_stats(i)["slot"] == "weapon"]
    helm, shield = _suited_helm(p, m, pool), _suited_shield(m, pool)
    if helm:
        want["head"] = helm
    now = want.get("weapon")
    if p.style == "melee":
        best = _suited_blade(p, m, arms, now, shield)
        if best != now or m.get("carapace"):
            want["weapon"], stance = best, _melee_value(p, m, best)[1]
    elif p.style == "ranged" and m.get("dragon"):
        bows = [i for i in arms if "arange" in equip_stats(i) and equip_stats(i).get("dragon_bane")]
        want["weapon"] = next((i for i in bows if best_ammo(p, i)), now)
    if _two_handed(want.get("weapon")):
        want["shield"] = None
    elif shield:
        want["shield"] = shield
    return want, stance


def auto_kit(p: Player, m: Monster) -> None:
    """Before a fight: undo the last swap, then swap for this monster. Your own
    outfit is remembered, so it comes back at the next fight."""
    if not auto_on(p, "auto gear") or p.duel:
        return
    worn, stance = dict(p.equipment), p.attack_type
    base = dict(worn)
    last = p.kit_base or {}
    for slot, (mine, swapped) in last.get("slots", {}).items():
        # a slot you changed yourself since then is left alone
        if worn.get(slot) == swapped and (mine is None or p.has(mine)):
            base[slot] = mine
            if slot == "weapon":
                stance = last["stance"]
    if _two_handed(base.get("weapon")) and base.get("shield"):
        base["shield"] = None
    want, new_stance = _suited_gear(p, m, base, stance)
    p.kit_base = {
        "stance": stance,
        "slots": {s: [base.get(s), want.get(s)] for s in want if want.get(s) != base.get(s)},
    }
    changed = [s for s in want if want.get(s) != worn.get(s)]
    for s in changed:
        off = worn.get(s)
        if off:
            p.add(off)
    for s in changed:
        on = want.get(s)
        if on:
            p.take(on)
        p.equipment[s] = on
    p.attack_type = new_stance
    if changed:
        say(
            "  (auto gear: "
            + (", ".join(filter(None, (want[s] for s in changed))) or "back to your own kit")
            + ")",
            "teal",
        )

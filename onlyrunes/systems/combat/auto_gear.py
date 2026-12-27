"""Auto gear."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.player import Player, best_ammo
from onlyrunes.core.tables import ITEMS, Monster
from onlyrunes.core.term import say
from onlyrunes.systems.combat.boss_access import auto_on
from onlyrunes.systems.combat.formulas import accuracy, player_attack


# --- auto gear --------------------------------------------------------------
def _can_wear(p: Player, item: str) -> bool:
    info = ITEMS.get(item, {})
    eq = info.get("equip")
    return (
        bool(eq)
        and not (info.get("members") and not p.members)
        and all(p.lvl(s) >= n for s, n in eq.get("req", {}).items())
        and (not eq.get("quest") or p.quests.get(eq["quest"]) == "complete")
    )


def _two_handed(item: str) -> bool:
    return bool(item and ITEMS[item]["equip"].get("two_handed"))


def _melee_value(p: Player, m: Monster, weapon: str) -> tuple[float, str]:
    """(average damage per swing before misses are rolled, best stance)"""
    worn, stance = p.equipment, p.attack_type
    p.equipment = dict(worn, weapon=weapon)
    best = (-1, stance)
    for t in ("stab", "slash", "crush"):
        p.attack_type = t
        _k, _t, att, hit = player_attack(p, m)
        if m.get("dragon") and weapon and ITEMS[weapon]["equip"].get("dragon_bane"):
            att, hit = att * 1.2, hit * 1.25
        if m.get("carapace") and t != "crush":
            hit /= 2
        if m.get("corporeal") and "spear" not in (weapon or ""):
            hit /= 2
        foe = (m["defence"] + 9) * (m.get("dbonus", {}).get(t, 0) + 64)
        best = max(best, (accuracy(att, foe) * hit, t), key=lambda b: b[0])
    p.equipment, p.attack_type = worn, stance
    return best


def _suited_gear(
    p: Player, m: Monster, base: dict[str, Any], stance: str
) -> tuple[dict[str, Any], str]:
    """The base outfit with pieces swapped for this monster, and the stance."""
    want = dict(base)
    pool = [
        i
        for i in sorted(set(p.inventory) | set(filter(None, p.equipment.values())))
        if _can_wear(p, i)
    ]
    have = lambda *names: next((n for n in names if n in pool), None)
    slot_of = lambda i: ITEMS[i]["equip"]["slot"]
    name = m["name"]
    task = p.slayer_task or {}
    on_task = task.get("remaining", 0) > 0 and task.get("monster") == name
    helm = None
    if name in ("banshee", "aberrant spectre") or on_task:
        helm = have("slayer helmet")
    if not helm and name == "banshee":
        helm = have("earmuffs")
    if not helm and on_task:
        helm = have("black mask")
    if helm:
        want["head"] = helm
    shield = (
        have("dragonfire ward", "anti-dragon shield")
        if m.get("fiery")
        else have("mirror shield")
        if name == "basilisk"
        else None
    )
    if p.style == "melee":

        def value(w: str) -> float:
            return _melee_value(p, m, w)[0]

        arms = [i for i in pool if slot_of(i) == "weapon" and "arange" not in ITEMS[i]["equip"]]
        special = [
            w
            for w in arms
            if (m.get("dragon") and ITEMS[w]["equip"].get("dragon_bane"))
            or (m.get("corporeal") and "spear" in w)
            or m.get("carapace")
        ]
        now = want.get("weapon")
        best = max([now] + special, key=value)
        if shield and _two_handed(best):  # is a free hand worth the swap?
            one = max((w for w in arms if not _two_handed(w)), key=value, default=None)
            if one and value(one) >= value(best) * 0.6:
                best = one
        if best != now or m.get("carapace"):
            want["weapon"], stance = best, _melee_value(p, m, best)[1]
    elif p.style == "ranged" and m.get("dragon"):
        bow = next(
            (
                i
                for i in pool
                if slot_of(i) == "weapon"
                and "arange" in ITEMS[i]["equip"]
                and ITEMS[i]["equip"].get("dragon_bane")
                and best_ammo(p, i)
            ),
            None,
        )
        want["weapon"] = bow or want.get("weapon")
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
        if worn.get(s):
            p.add(worn[s])
    for s in changed:
        if want.get(s):
            p.take(want[s])
        p.equipment[s] = want.get(s)
    p.attack_type = new_stance
    if changed:
        say(
            "  (auto gear: "
            + (", ".join(want[s] for s in changed if want[s]) or "back to your own kit")
            + ")",
            "teal",
        )

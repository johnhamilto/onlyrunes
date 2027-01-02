"""Picks the best gear for a combat style ('gear'), and what melee trains ('train')."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.gear import AMMO, EQUIP_SLOTS, ammo_fits, equip_stats, launcher, ranged_value
from onlyrunes.core.player import Player, best_ammo
from onlyrunes.core.tables import ITEMS, command
from onlyrunes.core.term import say
from onlyrunes.systems.character.equipment import cmd_style


def _gear_score(eq: dict[str, Any], style: str) -> float:
    """How much an equip block helps a combat style (bigger = better)."""
    defsum = sum(eq.get(k, 0) for k in ("dstab", "dslash", "dcrush", "dmagic", "drange"))
    score: float
    if style == "ranged":
        score = (
            eq.get("arange", 0) * 2
            + eq.get("rstr", 0) * 3
            + defsum * 0.05
            + eq.get("ammo_save", 0) * 10
        )
    elif style == "magic":
        score = (
            eq.get("amagic", 0) * 3
            + eq.get("mdmg", 0) * 2
            + defsum * 0.05
            + eq.get("rune_save", 0) * 10
        )
    else:
        best_atk = max(eq.get("astab", 0), eq.get("aslash", 0), eq.get("acrush", 0))
        score = best_atk + eq.get("str", 0) * 2 + defsum * 0.05
    return score


def best_gear_for_style(style: str) -> dict[str, str]:
    """Best-in-slot item per equipment slot for a combat style (ignores reqs)."""
    best: dict[str, str] = {}
    best_score: dict[str, float] = {}
    for name in ITEMS:
        eq = equip_stats(name)
        slot = eq.get("slot")
        if not slot or eq.get("thrown"):  # chinchompas are for you to choose
            continue
        sc = 0 if eq.get("rune_fed") else _gear_score(eq, style)
        if sc <= 0:  # irrelevant to this style
            continue
        if slot not in best_score or sc > best_score[slot]:
            best_score[slot], best[slot] = sc, name
    if style == "ranged":  # weapon and ammo are chosen as a pair
        pairs = [
            (w, a)
            for w in ITEMS
            if launcher(w) and not equip_stats(w).get("thrown")
            for a in ([None] if launcher(w) == "self" else AMMO)
            if a is None or ammo_fits(w, a)
        ]
        best["weapon"], ammo = max(pairs, key=lambda x: ranged_value(*x))
        best.pop("ammo", None)
        if ammo:
            best["ammo"] = ammo
    # a two-handed weapon leaves no hand for a shield
    w = best.get("weapon")
    if equip_stats(w).get("two_handed"):
        best.pop("shield", None)
    return best


def can_wear(p: Player, item: str) -> bool:
    """Wearable, and the player meets every requirement."""
    eq = equip_stats(item)
    return (
        bool(eq)
        and not (ITEMS[item].get("members") and not p.members)
        and all(p.lvl(s) >= n for s, n in eq.get("req", {}).items())
        and (not eq.get("quest") or p.quests.get(eq["quest"]) == "complete")
    )


def _useful(p: Player, item: str) -> bool:
    """Wearable now, and with the runes it needs, if any."""
    runes = equip_stats(item).get("rune_fed") or {}
    return can_wear(p, item) and all(p.has(r, n) for r, n in runes.items())


def _best_kit(p: Player, style: str) -> dict[str, str]:
    """slot -> the best item carried or worn for this style."""
    pool = [
        i
        for i in sorted(set(p.inventory) | set(filter(None, p.equipment.values())))
        if _useful(p, i) and not equip_stats(i).get("thrown")
    ]
    best: dict[str, str] = {}
    best_score: dict[str, float] = {}
    for item in pool:
        slot, score = equip_stats(item)["slot"], _gear_score(equip_stats(item), style)
        if score > best_score.get(slot, 0):
            best[slot], best_score[slot] = item, score
    if style == "ranged":  # weapon and ammo are chosen as a pair
        best.pop("ammo", None)
        pairs = [(w, best_ammo(p, w)) for w in pool if launcher(w)]
        pairs = [x for x in pairs if x[1] or launcher(x[0]) == "self"] or pairs
        if pairs:
            best["weapon"], ammo = max(pairs, key=lambda x: ranged_value(*x))
            if ammo:
                best["ammo"] = ammo
    if equip_stats(best.get("weapon")).get("two_handed"):
        best.pop("shield", None)  # both hands on the big one
    return best


_STYLE_NAMES = {
    "mage": "magic",
    "range": "ranged",
    "ranging": "ranged",
    "melee": "melee",
    "ranged": "ranged",
    "magic": "magic",
}


@command("gear", "loadout", "outfit")
def cmd_gear(p: Player, arg: str) -> None:
    """Equip the best kit you're carrying for a style, and switch to it:
    'gear magic'. The one-command loadout swap (free mid-fight, as in OSRS)."""
    want = arg.strip().lower()
    if want and want not in _STYLE_NAMES:
        say(
            "'gear melee', 'gear ranged' or 'gear magic' — equips the best "
            "kit in your pack and switches style.",
            "grey",
        )
        return
    style = _STYLE_NAMES[want] if want else p.style
    best = _best_kit(p, style)
    changes = []
    for slot in EQUIP_SLOTS:  # weapon first: settles 2H/shield
        pick = best.get(slot)
        if not pick or p.equipment.get(slot) == pick:
            continue
        if slot == "ring" and p.equipment.get(slot) == "fused ring":
            continue  # worth more than any single ring
        if p.equip_item(pick, silent=True):
            changes.append(pick)
    if changes:
        say("You kit up: " + ", ".join(changes) + ".", "bcyan")
    else:
        say(f"You're already wearing your best {style} kit.", "grey")
    cmd_style(p, style)


# --- melee training focus ----------------------------------------------------
@command("train", "focus")
def cmd_train(p: Player, arg: str) -> None:
    """Aim your melee xp: attack (accurate), strength (aggressive),
    defence (defensive), or shared."""
    want = arg.strip().lower()
    names = {
        "attack": "attack",
        "accurate": "attack",
        "strength": "strength",
        "aggressive": "strength",
        "str": "strength",
        "defence": "defence",
        "defensive": "defence",
        "def": "defence",
        "shared": "shared",
        "controlled": "shared",
        "all": "shared",
    }
    if not want:
        cur = p.train
        say(
            f"Melee training focus: {cur}. "
            "('train attack|strength|defence|shared' \u2014 ranged and magic "
            "train themselves)",
            "bcyan",
        )
        return
    focus = names.get(want)
    if not focus:
        say(
            "Train what? attack (accurate), strength (aggressive), defence (defensive), or shared.",
            "grey",
        )
        return
    p.train = focus
    if focus == "shared":
        say(
            "You balance your technique \u2014 melee xp is shared across "
            "attack, strength and defence.",
            "bcyan",
        )
    else:
        say(f"You focus your technique \u2014 melee kills now train {focus}.", "bcyan")

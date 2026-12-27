"""The world pushes back  (ambushes, training focus, nests, ambience)."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.gear import AMMO, EQUIP_SLOTS, ammo_fits, launcher, ranged_value
from onlyrunes.core.player import Player, best_ammo
from onlyrunes.core.tables import ITEMS, command
from onlyrunes.core.term import say
from onlyrunes.systems.character.equipment import cmd_style


def _gear_score(eq: dict[str, Any], style: str) -> float:
    """How much an equip block helps a combat style (bigger = better)."""
    defsum = sum(eq.get(k, 0) for k in ("dstab", "dslash", "dcrush", "dmagic", "drange"))
    if style == "ranged":
        return (
            eq.get("arange", 0) * 2
            + eq.get("rstr", 0) * 3
            + defsum * 0.05
            + eq.get("ammo_save", 0) * 10
        )
    if style == "magic":
        return eq.get("amagic", 0) * 3 + eq.get("mdmg", 0) * 2 + defsum * 0.05
    best_atk = max(eq.get("astab", 0), eq.get("aslash", 0), eq.get("acrush", 0))
    return best_atk + eq.get("str", 0) * 2 + defsum * 0.05


def best_gear_for_style(style: str) -> dict[str, str]:
    """Best-in-slot item per equipment slot for a combat style (ignores reqs)."""
    best, best_score = {}, {}
    for name, info in ITEMS.items():
        eq = info.get("equip")
        slot = eq.get("slot") if eq else None
        if not slot:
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
            if launcher(w)
            for a in ([None] if launcher(w) == "self" else AMMO)
            if a is None or ammo_fits(w, a)
        ]
        best["weapon"], ammo = max(pairs, key=lambda x: ranged_value(*x))
        best.pop("ammo", None)
        if ammo:
            best["ammo"] = ammo
    # a two-handed weapon leaves no hand for a shield
    w = best.get("weapon")
    if w and ITEMS[w].get("equip", {}).get("two_handed"):
        best.pop("shield", None)
    return best


@command("gear", "loadout", "outfit")
def cmd_gear(p: Player, arg: str) -> None:
    """Equip the best kit you're carrying for a style, and switch to it:
    'gear magic'. The one-command loadout swap (free mid-fight, as in OSRS)."""
    want = arg.strip().lower()
    style = {
        "mage": "magic",
        "range": "ranged",
        "ranging": "ranged",
        "melee": "melee",
        "ranged": "ranged",
        "magic": "magic",
    }.get(want)
    if want and not style:
        say(
            "'gear melee', 'gear ranged' or 'gear magic' — equips the best "
            "kit in your pack and switches style.",
            "grey",
        )
        return
    style = style or p.style

    def wearable(item: str) -> dict[str, Any] | None:
        info = ITEMS.get(item, {})
        eq = info.get("equip")
        if not eq:
            return None
        if eq.get("rune_fed") and not all(p.has(r, n) for r, n in eq["rune_fed"].items()):
            return None
        if info.get("members") and not p.members:
            return None
        if any(p.lvl(sk) < req for sk, req in eq.get("req", {}).items()):
            return None
        q = eq.get("quest")
        if q and p.quests.get(q) != "complete":
            return None
        return eq

    pool = sorted(set(p.inventory) | set(filter(None, p.equipment.values())))
    best = {}
    for item in pool:
        eq = wearable(item)
        if not eq:
            continue
        sc = _gear_score(eq, style)
        if sc <= 0:
            continue
        slot = eq["slot"]
        if slot not in best or sc > best[slot][1]:
            best[slot] = (item, sc)
    if style == "ranged":  # weapon and ammo are chosen as a pair
        best.pop("ammo", None)
        bows = [w for w in pool if launcher(w) and wearable(w)]
        pairs = [(w, best_ammo(p, w)) for w in bows]
        pairs = [x for x in pairs if x[1] or launcher(x[0]) == "self"] or pairs
        if pairs:
            w, ammo = max(pairs, key=lambda x: ranged_value(*x))
            best["weapon"] = (w, 1)
            if ammo:
                best["ammo"] = (ammo, 1)
    if "weapon" in best and ITEMS[best["weapon"][0]]["equip"].get("two_handed"):
        best.pop("shield", None)  # both hands on the big one
    changes = []
    for slot in EQUIP_SLOTS:  # weapon first: settles 2H/shield
        pick = best.get(slot)
        if not pick or p.equipment.get(slot) == pick[0]:
            continue
        if slot == "ring" and p.equipment.get(slot) == "fused ring":
            continue  # worth more than any single ring
        if p.equip_item(pick[0], silent=True):
            changes.append(pick[0])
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

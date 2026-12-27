"""What can follow the commands for what you own, wear, eat and trade."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.completions import Offer, completes
from onlyrunes.core.player import Player
from onlyrunes.core.tables import EFFECT_NOTES, ITEMS, MONSTERS, SHOPS, SPELLS
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.economy.shops import resale
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.collection_log import LOG_SECTIONS, log_count, log_pages
from onlyrunes.systems.skills.farming import SEEDS
from onlyrunes.web.completions.wording import have, monster_note


def alch_pool(p: Player, name: str | None = None) -> list[Offer]:
    """What you could turn into coins, and for how much each."""
    s = SPELLS[name or ("high alchemy" if p.lvl("magic") >= 55 else "low alchemy")]
    return [
        (
            f"{name} {i}" if name else i,
            f"{max(1, int(ITEMS[i]['value'] * s['ratio'])):,} coins each. You have {p.count(i):,}",
            p.lvl("magic") >= s["lvl"],
        )
        for i in sorted(p.inventory)
        if i != "coins" and i in ITEMS
    ]


@completes("inventory", "drop", "deposit")
def _inventory(p: Player, verb: str) -> list[Offer]:
    return (
        [("seeds", "All your seeds, for the gardeners", True)]
        if verb == "deposit" and any(i in SEEDS for i in p.inventory)
        else []
    ) + have(
        p,
        p.inventory,
        lambda i: (
            f"You have {p.count(i):,}, worth {ITEMS.get(i, {}).get('value', 0) * p.count(i):,}"
        ),
    )


@completes("sell")
def _sell(p: Player, _verb: str) -> list[Offer]:
    return have(
        p,
        [i for i in p.inventory if i != "coins"],
        lambda i: (
            f"The shop pays {max(1, int(ITEMS.get(i, {}).get('value', 1) * 0.4)):,}"
            f" each. You have {p.count(i):,}"
        ),
    )


@completes("withdraw")
def _withdraw(p: Player, _verb: str) -> list[Offer]:
    return [(i, f"{q:,} in the bank", True) for i, q in sorted(p.bank.items()) if q > 0]


@completes("buy")
def _buy(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    stock = SHOPS.get(r.get("shop", ""), {})
    return [(i, f"Costs {c:,}", p.coins >= c) for i, c in stock.items()]


@completes("ge")
def _ge(p: Player, _verb: str) -> list[Offer]:
    return [("buy", "ge buy <item> [n]", True), ("sell", "ge sell <item> [n|all]", True)]


@completes("ge buy")
def _ge_buy(p: Player, _verb: str) -> list[Offer]:
    return [
        (i, f"Costs {d['value']:,}", p.coins >= d["value"])
        for i, d in sorted(ITEMS.items())
        if i in p.owned and i != "coins" and not d.get("no_ge")
    ]


@completes("alch")
def _alch(p: Player, _verb: str) -> list[Offer]:
    return alch_pool(p)


@completes("ge sell")
def _ge_sell(p: Player, _verb: str) -> list[Offer]:
    return have(
        p,
        [i for i in p.inventory if i != "coins" and i in ITEMS],
        lambda i: f"Sells for {resale(i):,} each. You have {p.count(i):,}",
    )


@completes("log")
def _log(p: Player, _verb: str) -> list[Offer]:
    def done(items: dict[str, Any] | set[str]) -> str:
        return f"{log_count(p, items)}/{len(items)} found"

    return (
        [
            (
                s,
                done({i for g in log_pages().values() if g["section"] == s for i in g["items"]}),
                True,
            )
            for s in LOG_SECTIONS
        ]
        + [("missing", "Pages closest to done", True), ("recent", "Your latest finds", True)]
        + [(n, done(g["items"]), True) for n, g in log_pages().items()]
    )


@completes("use")
def _use(p: Player, _verb: str) -> list[Offer]:
    return have(p, p.inventory)


@completes("examine")
def _examine(p: Player, _verb: str) -> list[Offer]:
    near = [m for m in room_monsters(p) if m in MONSTERS]
    return (
        [(m, monster_note(m), True) for m in near]
        + have(p, p.inventory)
        + [
            (i, f"Worth {d['value']:,}", True)
            for i, d in sorted(ITEMS.items())
            if i not in p.inventory
        ]
        + [(n, f"Spell, magic level {s['lvl']}", True) for n, s in SPELLS.items()]
    )


@completes("equip")
def _equip(p: Player, _verb: str) -> list[Offer]:
    out = []
    for i in sorted(p.inventory):
        eq = ITEMS.get(i, {}).get("equip")
        if eq:
            need = [f"{n} {s}" for s, n in (eq.get("req") or {}).items() if p.lvl(s) < n]
            out.append(
                (
                    i,
                    "Needs " + ", ".join(need) if need else f"Goes in your {eq['slot']} slot",
                    not need,
                )
            )
    return out


@completes("unequip")
def _unequip(p: Player, _verb: str) -> list[Offer]:
    return [(s, i, True) for s, i in p.equipment.items() if i]


@completes("eat")
def _eat(p: Player, _verb: str) -> list[Offer]:
    full = p.hp >= p.max_hp
    return [
        (
            i,
            "You are at full health"
            if full
            else f"Heals {ITEMS[i]['heal']}. You have {p.count(i):,}",
            not full,
        )
        for i in foods_carried(p)
    ]


@completes("drink")
def _drink(p: Player, _verb: str) -> list[Offer]:
    return have(
        p,
        [i for i in p.inventory if ITEMS.get(i, {}).get("potion")],
        lambda i: (
            f"You have {p.count(i):,}" + (f": {EFFECT_NOTES[i]}" if i in EFFECT_NOTES else "")
        ),
    )

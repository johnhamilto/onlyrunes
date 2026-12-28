"""What the curses prayer book does during a fight."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.player import Player
from onlyrunes.core.tables import CURSES, PRAYERS, Monster
from onlyrunes.core.term import paint
from onlyrunes.systems.combat.auto_care import threat
from onlyrunes.systems.combat.conditions import Condition, foe_conditions
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.turns import Outcome, monster_turn

# what each one takes from the monster: up to 10%, 1% more every hit you land
_FOE = {
    "sap warrior": "melee",
    "sap ranger": "ranged",
    "sap mage": "magic",
    "sap defence": "defence",
    "leech attack": "attack",
    "leech ranged": "attack",
    "leech magic": "attack",
    "leech defence": "defence",
    "leech strength": "max_hit",
    "turmoil": "defence",
    "anguish": "defence",
    "torment": "defence",
}


def _foe_cut(p: Player, m: Monster, key: str | None) -> float:
    """The share of one of the monster's stats your curses have taken."""
    on = key is not None and any(_FOE.get(n) == key for n in p.active_prayers)
    return min(0.10, 0.01 * m.get("cursed", 0)) if on else 0


@foe_conditions.listen(order=20)
def _cursed(p: Player, m: Monster, out: list[Condition]) -> None:
    share = max(_foe_cut(p, m, stat) for stat in set(_FOE.values()))
    if share:
        out.append((f"cursed -{share:.0%}", "bad"))


@resolve_player_hit.around
def _curses_resolve_player_hit(
    inner: Callable[..., str | None],
    p: Player,
    m: Monster,
    acc_mult: float = 1.0,
    dmg_mult: float = 1.0,
) -> str | None:
    if p.prayer_book != "curses" or not p.active_prayers:
        return inner(p, m, acc_mult, dmg_mult)
    p.leeched = min(5, m.get("cursed", 0)) / 100
    guard, before = m["defence"], m["cur"]
    m["defence"] = low = int(guard * (1 - _foe_cut(p, m, "defence")))
    r = inner(p, m, acc_mult, dmg_mult)
    if m["defence"] == low:  # a boss that changes form keeps its new one
        m["defence"] = guard
    dealt = min(before, before - m["cur"])
    if dealt > 0:
        m["cursed"] = m.get("cursed", 0) + 1
        if "soul split" in p.active_prayers and 0 < p.hp < p.max_hp:
            heal = min(p.max_hp - p.hp, max(1, dealt // 4))
            p.hp += heal
            print("  " + paint(f"Soul Split heals you for {heal}.", "bmagenta"))
        if "leech energy" in p.active_prayers:
            p.run_energy = min(100, p.run_energy + 1)
        if "leech special" in p.active_prayers:
            p.spec_energy = min(100, p.spec_energy + 2)
    return r


@monster_turn.around
def _curses_monster_turn(inner: Callable[..., Outcome], p: Player, m: Monster) -> Outcome:
    if not p.active_prayers:
        return inner(p, m)
    p.leeched = min(5, m.get("cursed", 0)) / 100
    was, hp, on = (m["attack"], m["max_hit"]), p.hp, list(p.active_prayers)
    style = threat(m)  # None: his attacks go through prayer
    cut = max(_foe_cut(p, m, "attack"), _foe_cut(p, m, style))
    now = (int(was[0] * (1 - cut)), int(was[1] * (1 - _foe_cut(p, m, "max_hit"))))
    m["attack"], m["max_hit"] = now
    r = inner(p, m)
    if (m["attack"], m["max_hit"]) == now:
        m["attack"], m["max_hit"] = was
    lost = hp - p.hp
    deflects = style and any(n in CURSES and PRAYERS[n][3] == style for n in on)
    if deflects and lost >= 5 and m["cur"] > 1:
        back = min(m["cur"] - 1, lost // 5)  # a tenth, before it was halved
        m["cur"] -= back
        print("  " + paint(f"Your curse sends {back} back.", "bmagenta"))
    if "redemption" in p.active_prayers and 0 < p.hp < p.max_hp * 0.10:
        heal = p.base_lvl("prayer") // 4
        p.hp = min(p.max_hp, p.hp + heal)
        p.prayer_points, p.active_prayers = 0, []
        print(
            "  "
            + paint(f"Redemption heals you for {heal}. Your prayer is spent.", "bmagenta", "bold")
        )
    return r

"""Quickfight."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.core.banners import ART_SWORDS
from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTER_ART, MONSTERS
from onlyrunes.core.term import banner, bar_meter, paint, show_art
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.character.food import autoeat_bite
from onlyrunes.systems.combat.auto_care import auto_boost, auto_pray, auto_sip
from onlyrunes.systems.combat.boss_access import AUTO_BOSS_DRAIN, auto_on
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit, ring_of_life
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.showcase import fallback_art
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS, do_special, spec_cost
from onlyrunes.systems.combat.status import clear_status, tick_poison
from onlyrunes.systems.combat.victory import victory


@extensible
def fight_auto(p: Player, mname: str, ate: dict[str, Any] | None = None) -> str:
    """_fight_auto, with the auto-fight prayer rules around it: bosses drain
    prayer faster, and your own choice of prayers comes back afterwards."""
    prayers = list(p.active_prayers)
    if MONSTERS[mname].get("boss"):
        p.drain_mult = AUTO_BOSS_DRAIN
    try:
        return _fight_auto(p, mname, ate)
    finally:
        p.drain_mult = 1
        if auto_on(p, "auto prayer"):
            p.active_prayers = prayers if p.prayer_points > 0 else []


def _fight_auto(p: Player, mname: str, ate: dict[str, Any] | None = None) -> str:
    """Auto-resolve a whole fight, eating when badly hurt unless autoeat is
    off, and praying or drinking if those unlocks are on. Food eaten is counted in `ate`, if given.
    Bosses poison and freeze you here just as they do in a manual fight.

    Returns 'won', 'died', 'noattack', 'fled' or 'nofood'."""
    m = new_monster(p, mname)
    if mname in MONSTER_ART:
        show_art(MONSTER_ART[mname], "bred")
    else:
        fam = fallback_art(mname)
        show_art(fam or ART_SWORDS, "bred" if fam else "grey")
    lvl = m.get("level")
    lbl = f"{mname.upper()}" + (f"  (lvl {lvl})" if lvl else "") + "  (auto)"
    banner(lbl, color="bred", line_color="red")
    print("  " + paint(f"{mname}: ", "white") + bar_meter(m["cur"], m["hp"], 18, fill_color="bred"))
    boss = m.get("boss")
    if boss:
        p.poison, p.frozen = 0, False
    auto_boost(p, m)
    auto_pray(p, m)
    sp = SPECIAL_ATTACKS.get(p.equipment.get("weapon"))
    if sp and p.spec_energy >= spec_cost(p, sp):
        r = do_special(p, m)  # open with your special, like a pro
        if r == "won":
            if boss:
                clear_status(p)
            victory(p, m)
            return "won"
    rounds = 0
    while m["cur"] > 0 and p.hp > 0:
        rounds += 1
        if rounds > 3000:  # neither side can finish this
            print("You can't seem to finish it off.")
            return "noattack"
        r = None
        auto_pray(p, m)
        if boss and p.poison > 0:
            tick_poison(p)
            if p.hp <= 0:
                return "died"
        if boss and p.frozen:
            p.frozen = False  # one wasted attack, then you thaw
        elif ate and p.hp <= p.max_hp * 0.4 and not foods_carried(p):
            # out of food and badly hurt: run, with the odds of a manual 'flee'
            if random.random() < 0.55:
                if boss:
                    clear_status(p)
                return "nofood"
        elif p.autoeat and p.hp <= p.max_hp * 0.4 and (food := autoeat_bite(p)):  # so does a meal
            if ate is not None:
                ate[food] = ate.get(food, 0) + 1
        elif not auto_sip(p, m):  # a drink takes the turn
            r = resolve_player_hit(p, m)
        if r == "noattack":
            return "noattack"
        if r == "won":
            break
        if resolve_monster_hit(p, m) == "died":
            return "died"
        if ring_of_life(p):
            return "fled"
    if p.hp <= 0:
        return "died"
    if boss:
        clear_status(p)
    p.stat_drain = {}  # drained stats recover after a kill, as they
    victory(p, m)  # do in a manual fight
    return "won"

"""The manual fight: one command, one turn."""

from __future__ import annotations

import random
from collections.abc import Callable

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import HANDLERS, ITEMS, PRAYERS, Monster
from onlyrunes.core.term import bar_meter, paint, say, session
from onlyrunes.systems.character.consumables import foods_carried, heal_top
from onlyrunes.systems.character.food import autoeat_bite
from onlyrunes.systems.combat.auto_care import sip_by_reflex
from onlyrunes.systems.combat.auto_gear import auto_kit
from onlyrunes.systems.combat.defeat import duel_loss, handle_death
from onlyrunes.systems.combat.foes import new_monster, the
from onlyrunes.systems.combat.formulas import say_magic_ready, style_atk_bonus
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.showcase import play_boss_intro, show_portrait
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS, do_special, spec_cost
from onlyrunes.systems.combat.status import clear_status
from onlyrunes.systems.combat.turns import monster_turn, poison_bites, ring_of_life
from onlyrunes.systems.combat.victory import on_kill, victory
from onlyrunes.systems.skills.potions import handy_potion


def _foe(p: Player) -> Monster:
    """The monster in this fight, for code that only runs during one."""
    if p.combat is None:
        raise RuntimeError("no fight is in progress")
    return p.combat


@extensible
def combat_prompt(p: Player) -> None:
    if session.web:  # the page shows all of this beside the text
        return
    m = _foe(p)
    print()
    print(
        "  "
        + paint(f"{m['name']}: ", "white")
        + bar_meter(max(m["cur"], 0), m["hp"], 18, fill_color="bred")
        + paint("    You: ", "white")
        + bar_meter(max(p.hp, 0), p.max_hp, 14)
        + paint(f"  Pray {int(p.prayer_points)}/{int(p.prayer_max())}", "bmagenta")
    )
    status = []
    if p.poison > 0:
        status.append(paint(f"poisoned ({p.poison})", "bgreen"))
    if p.frozen:
        status.append(paint("frozen", "bcyan"))
    if p.stat_drain:
        status.append(paint(f"-{max(p.stat_drain.values())} stats", "bblue"))
    for k, n in p.potion_kills.items():
        status.append(paint({"poison": "no poison"}.get(k, "antifire") + f" ({n})", "orange"))
    if p.stat_boost:
        status.append(paint(f"+{max(p.stat_boost.values())} boost", "lime"))
    if status:
        print("  " + paint("Status: ", "grey") + ", ".join(status))
    foods = foods_carried(p)
    pots = [i for i in [handy_potion(p, m)] if i]
    if p.max_hp and p.hp / p.max_hp <= 0.30 and p.hp > 0:
        warn = "⚠ Low HP! "
        warn += "Eat to heal, or flee!" if foods else "No food left — flee!"
        print("  " + paint(warn, "bred", "bold"))
    food_hint = f" ({foods[0]})" if foods else ""
    drink_hint = f" ({pots[0]})" if pots else ""
    pray_hint = f" [{', '.join(p.active_prayers)}]" if p.active_prayers else ""
    sp = SPECIAL_ATTACKS.get(p.equipment.get("weapon") or "")
    spec_hint = ""
    if sp:
        e = int(p.spec_energy)
        spec_hint = f" · spec {sp['name']} ({e}%/{spec_cost(p, sp)}%)"
    print(
        "  "
        + paint("Your move: ", "bcyan")
        + paint(
            f"attack{spec_hint} · eat{food_hint} · drink{drink_hint} · pray{pray_hint} · flee",
            "grey",
        )
    )


def _could_use(p: Player, weak: str | None) -> bool:
    """Is another way to swing the same weapon better here?"""
    return p.style == "melee" and weak in ("stab", "slash", "crush") and weak != p.attack_type


@extensible
def start_combat(p: Player, mname: str) -> None:
    m = p.combat = new_monster(p, mname)
    auto_kit(p, m)
    if m.get("boss"):
        play_boss_intro(mname)
    elif not p.kill_log.get(mname):
        show_portrait(mname)
    level = f" (level {m['level']})" if m.get("level") else ""
    weak = m.get("weakness")
    print()
    say(
        f"{the(m)[0].upper()}{the(m)[1:]}{level} turns on you."
        + (f" It is weak to {weak}." if weak else "")
        + (f" 'style {weak}'" if _could_use(p, weak) else ""),
        "white",
        "bold",
    )
    if p.style == "magic":
        say_magic_ready(p)
    if style_atk_bonus(p) < 0:  # off-style gear sabotages accuracy
        say(f"Your gear is poor for {p.style}: expect misses. 'gear {p.style}'", "byellow")
    combat_prompt(p)


def _end_combat_victory(p: Player) -> None:
    m = _foe(p)
    p.combat = None
    clear_status(p)
    victory(p, m)
    on_kill(p, m["name"])


@extensible
def takes_answer(p: Player, m: Monster, raw: str) -> bool:
    """Is this a reply that the monster is waiting for? Then it takes the turn."""
    return False


_FIGHT_WORDS = {
    "1": "attack",
    "2": "eat",
    "3": "pray",
    "4": "flee",
    "5": "spec",
    "a": "attack",
    "hit": "attack",
    "run": "flee",
    "escape": "flee",
    "special": "spec",
    "": "attack",
}
#: what costs no turn: the word -> the command it runs, and whether it takes your argument
_FREE = {
    "style": ("style", True),
    "autocast": ("autocast", True),
    "gear": ("gear", True),
    "loadout": ("gear", True),
    "outfit": ("gear", True),
    "autoeat": ("autoeat", True),
    "quests": ("quests", False),
    "goal": ("goal", False),
    "goals": ("goal", False),
    "task": ("task", False),
    "stats": ("stats", False),
    "skills": ("stats", False),
    "inventory": ("inventory", True),
    "inv": ("inventory", True),
    "i": ("inventory", True),
    "equipment": ("equipment", False),
    "worn": ("equipment", False),
    "examine": ("examine", True),
    "spells": ("spells", True),
    "spellbook": ("spells", True),
}


def combat_action(p: Player, raw: str) -> None:
    """Handle one command while the player is in interactive combat."""
    verb, _space, arg = raw.strip().partition(" ")
    verb, arg = _FIGHT_WORDS.get(verb.lower(), verb.lower()), arg.strip()
    if verb in _FREE:
        name, takes = _FREE[verb]
        HANDLERS[name](p, arg if takes else "")
    elif verb in ("look", "l"):
        combat_prompt(p)
    elif verb in ("help", "?", "commands"):
        say(
            "In combat: attack · spec · eat [food] · pray [name] · "
            "flee. (style/gear/stats/inventory are free to check "
            "or switch.)",
            "grey",
        )
    elif verb == "pray" and not arg:
        HANDLERS["pray"](p, "")  # checking prayers is free
    else:
        _take_turn(p, verb, arg, raw)


def _take_turn(p: Player, verb: str, arg: str, raw: str) -> None:
    """An action that costs your turn; then the monster has its own."""
    m = _foe(p)
    if verb in _TURNS and poison_bites(p):
        _lose_fight(p)
        return
    if verb in _TURNS:
        spent = _TURNS[verb](p, m, arg)
    else:
        spent = takes_answer(p, m, raw)
        if not spent:
            say("You're locked in combat! Use: attack, spec, eat, pray, or flee.", "bred")
    if spent and p.combat is m:
        _monster_answers(p, m)


def _bites(p: Player) -> bool:
    return p.autoeat and p.hp <= p.max_hp * 0.4 and bool(autoeat_bite(p))


def _monster_answers(p: Player, m: Monster) -> None:
    outcome = monster_turn(p, m)
    # A reflex takes a turn, like eating or drinking by hand. It waits while the enemy
    # shows a sign, or it would use up the turn in which you answer.
    if not outcome and not m.get("tell") and (_bites(p) or sip_by_reflex(p)):
        outcome = monster_turn(p, m)
    if outcome == "died":
        _lose_fight(p)
    elif outcome == "won":
        _end_combat_victory(p)
    elif not ring_of_life(p):  # emergency escape at low hp
        combat_prompt(p)


def _lose_fight(p: Player) -> None:
    p.combat = None
    if p.duel:
        duel_loss(p)
        return
    clear_status(p)
    handle_death(p)


# --- what each action does: (player, monster, argument) -> was the turn spent? -------
def _duel_forbids(p: Player, rule: str, why: str) -> bool:
    if p.duel and p.duel["rule"] == rule:
        say(why, "bred")
        return True
    return False


def _swing(
    p: Player, m: Monster, resolve: Callable[[Player, Monster], str | None], frozen: str
) -> bool:
    """An attack or a special: frozen solid, it only breaks the ice."""
    if p.frozen:
        p.frozen = False  # one wasted attack, then you thaw
        say(frozen, "bcyan")
        return True
    result = resolve(p, m)
    if result == "won":
        _end_combat_victory(p)
    return result not in ("won", "noattack")  # no ammo, runes or energy: no turn lost


def _turn_attack(p: Player, m: Monster, _arg: str) -> bool:
    return _swing(
        p, m, resolve_player_hit, "You are frozen solid — your strike fails! You shatter the ice."
    )


def _turn_spec(p: Player, m: Monster, _arg: str) -> bool:
    if _duel_forbids(p, "no specials", "Duel rules: NO SPECIALS. Win with plain steel."):
        return False
    return _swing(
        p, m, do_special, "You are frozen solid — your special fails! You shatter the ice."
    )


def _turn_eat(p: Player, _m: Monster, arg: str) -> bool:
    if _duel_forbids(p, "no food", "Duel rules: NO FOOD. The crowd would riot."):
        return False
    foods = foods_carried(p)
    food = arg or (foods[0] if foods else "")
    if food and not p.has(food):  # 'eat trout' finds cooked trout
        food = next((f for f in foods if food in f), food)
    if not food or not p.has(food):
        say("You have no food to eat!", "grey")
        return False
    if p.hp >= heal_top(p, food):
        say("You're already at full health — save the food.", "grey")
        return False
    HANDLERS["eat"](p, food)
    return True


def _turn_drink(p: Player, _m: Monster, arg: str) -> bool:
    if not arg and not any(ITEMS.get(i, {}).get("potion") for i in p.inventory):
        say("You have no potions to drink!", "grey")
        return False
    held = dict(p.inventory)
    HANDLERS["drink"](p, arg)
    return p.inventory != held  # nothing drunk: no turn lost


def _turn_pray(p: Player, _m: Monster, arg: str) -> bool:
    if _duel_forbids(p, "no prayer", "Duel rules: NO PRAYER. The gods are not invited."):
        return False
    before = list(p.active_prayers)
    HANDLERS["pray"](p, arg)
    return p.active_prayers != before or arg in PRAYERS  # a wrong name costs no turn


def _turn_flee(p: Player, _m: Monster, _arg: str) -> bool:
    if p.frozen:
        say("You can't flee — you're frozen solid!", "bcyan")
        return True
    if random.random() >= 0.55:
        say("You fail to escape!", "grey")
        return True
    p.combat = None
    clear_status(p)
    if p.duel:
        say("You yield the duel!", "byellow")
        duel_loss(p)
    else:
        say("You break off and flee the battle!", "byellow")
    return False


_TURNS: dict[str, Callable[[Player, Monster, str], bool]] = {
    "attack": _turn_attack,
    "spec": _turn_spec,
    "eat": _turn_eat,
    "drink": _turn_drink,
    "pray": _turn_pray,
    "flee": _turn_flee,
}

"""How raid fights differ: guards, wards, answers to signs, raid levels, food rules and deaths."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.content.toa.state import (
    TOA_AUTO_CLEARS,
    end_raid,
    invoked,
    path_level,
    raid,
    raid_level,
    toa,
)
from onlyrunes.content.toa.tells import RAID_BOSSES
from onlyrunes.core.banners import ART_DEATH
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, Monster
from onlyrunes.core.term import banner, paint, say, show_art
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.character.food import cmd_eat
from onlyrunes.systems.combat.boss_access import boss_auto_block, has_unlock
from onlyrunes.systems.combat.defeat import handle_death
from onlyrunes.systems.combat.fight import combat_prompt, takes_answer
from onlyrunes.systems.combat.foes import foe_loses, new_monster
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.specials import spec_cost
from onlyrunes.systems.combat.status import clear_status
from onlyrunes.systems.combat.turns import ring_of_life
from onlyrunes.systems.skills.potions import cmd_drink


# --- your hits: guards, wards and thresholds -----------------------------------
@resolve_player_hit.around
def _hit_raid_boss(
    inner: Callable[..., Any], p: Player, m: Monster, acc_mult: float = 1.0, dmg_mult: float = 1.0
) -> str | None:
    if not m.get("toa"):
        return inner(p, m, acc_mult, dmg_mult)
    before = m["cur"]
    r = inner(p, m, acc_mult, dmg_mult)
    m.pop("stunned", None)  # nothing here can be frozen
    dealt = before - m["cur"]
    if r == "noattack" or dealt <= 0:
        m["cur"] = min(m["cur"], m["hp"])
        return r if r == "noattack" else None
    m["cur"] = before
    dealt = _damage_through(p, m, dealt)
    if m.get("stand"):
        m["stand"] -= 1
        say(f"  {m['stand']} more hits." if m["stand"] else "  The last hit.", "byellow")
        m["cur"] = 0 if not m["stand"] else m["cur"]
        return "won" if not m["stand"] else None
    if m.get("ward"):
        _hit_ward(p, m, dealt)
        return None
    m["cur"] -= dealt
    gates = m["gates"]
    if gates and m["cur"] <= gates[0][0] * m["hp"]:
        share, event = gates.pop(0)
        m["cur"] = max(1, int(share * m["hp"]))
        event(p, m)
        return None
    return "won" if m["cur"] <= 0 else None


@foe_loses.around
def _answer_raid_boss(inner: Callable[..., Any], p: Player, m: Monster, dmg: int) -> None:
    """Only your own hits break a ward or bring a boss of the Tombs down."""
    if m.get("toa"):
        dmg = 0 if m.get("ward") or m.get("stand") else max(0, min(dmg, m["cur"] - 1))
    inner(p, m, dmg)


def _damage_through(p: Player, m: Monster, dealt: int) -> int:
    """What is left of a hit after guards and weaknesses."""
    if m.get("guard") == p.style and not m.get("ward"):
        dealt = -(-dealt // 4)
        say(f"  {m['name'].title()} guards against {p.style}: only {dealt} gets through.", "grey")
    if m["toa"] == "kephri" and p.style == "magic" and "fire" in p.autocast:
        dealt = int(dealt * 1.4)
        say("  Fire burns through the shell.", "orange")
    return dealt * 2 if m.get("core") else dealt


def _hit_ward(p: Player, m: Monster, dealt: int) -> None:
    m["ward"] = max(0, m["ward"] - dealt)
    say(
        f"  {m['ward_name'].capitalize()}: " + (f"{m['ward']} left." if m["ward"] else "gone."),
        "bcyan",
    )
    if not m["ward"]:
        m["ward_ends"](p, m)


@new_monster.around
def _scale_to_raid(inner: Callable[..., Any], p: Player, mname: str) -> dict[str, Any]:
    m = inner(p, mname)
    if m.get("toa"):
        m["gates"] = list(RAID_BOSSES[m["toa"]].gates)
        lvl = raid_level(p)
        f = 1 + lvl * 0.002  # gentler than Old School, which adds 2% for every 5 levels
        path = 1 + 0.05 * path_level(p) * (mname != "the wardens")
        m["hp"] = m["cur"] = int(m["hp"] * f)
        m["attack"], m["defence"] = int(m["attack"] * f), int(m["defence"] * f)
        m["max_hit"] = int(m["max_hit"] * min(2.5, f) * path)
        m["hun_style"] = "melee" if mname == "ba-ba" else "magic"
        if mname == "akkha":
            m["guard"] = "melee"
    return m


# --- the fight around it: answers, buttons, rules --------------------------------------
@takes_answer.around
def _accept_answer(inner: Callable[..., Any], p: Player, m: Monster, raw: str) -> bool:
    """In a manual fight: is this one of the answers on offer? Remember it."""
    if not m.get("toa"):
        return inner(p, m, raw)
    word = " ".join(raw.lower().split())
    offers = (m.get("tell") or {}).get("choices", []) + (m.get("always") or [])
    if not any(word == c for _l, c in offers):
        return False
    m["answer"] = word
    return True


@combat_prompt.around
def _prompt_with_sign(inner: Callable[..., Any], p: Player) -> None:
    inner(p)
    m = p.combat
    if not m or not m.get("toa"):
        return
    tell = m.get("tell")
    if m.get("ward"):
        print(
            "  "
            + paint(f"{m['ward_name'].capitalize()}: ", "white")
            + paint(f"{m['ward']} hitpoints", "bcyan")
        )
    if m.get("pos"):
        print("  " + paint(f"You are in the {m['pos']}.", "white"))
    if tell:
        print(
            "  "
            + paint(f"» {tell['ask']}: ", "byellow", "bold")
            + paint(" · ".join(c for _l, c in tell["choices"]), "bwhite")
        )
    elif m.get("always"):
        print("  " + paint("Move: " + " · ".join(c for _l, c in m["always"]), "grey"))


@boss_auto_block.around
def _auto_block_until_cleared(inner: Callable[..., Any], p: Player, boss: str) -> str | None:
    if not MONSTERS[boss].get("toa"):
        return inner(p, boss)
    t = toa(p)
    if t["clears"] < TOA_AUTO_CLEARS:
        return (
            f"it can't be auto-fought until you have finished the raid {TOA_AUTO_CLEARS} "
            f"times ({t['clears']}/{TOA_AUTO_CLEARS})"
        )
    if raid_level(p) > t["best"]:
        return f"auto-fights only work up to the raid level you have beaten ({t['best']})"
    if not has_unlock(p, "auto boss"):
        return "it can't be auto-fought without the AUTO BOSS unlock from Vannaka in Edgeville"
    return None


@foods_carried.around
def _foods_allowed(inner: Callable[..., Any], p: Player) -> list[str]:
    food = inner(p)
    if p.raid:
        food = [
            i
            for i in food
            if not invoked(p, "dehydration" if i == "saradomin brew" else "on a diet")
        ]
    return food


@cmd_eat.around
def _eat_in_raid(inner: Callable[..., Any], p: Player, arg: str) -> Any:
    if raid(p) and (invoked(p, "on a diet") or invoked(p, "dehydration")):
        want = arg.strip().lower()
        held = [i for i in foods_carried.base(p) if want in i]
        if held and not [i for i in foods_carried(p) if want in i]:
            say("Your invocations forbid that.", "byellow")
            return None
    ambrosia = p.count("ambrosia")
    r = inner(p, arg)
    if p.count("ambrosia") < ambrosia:
        p.prayer_points, p.poison = p.prayer_max(), 0
        say("The ambrosia clears your head. Prayer is full again.", "bmagenta")
    return r


@cmd_drink.around
def _drink_in_raid(inner: Callable[..., Any], p: Player, arg: str) -> Any:
    if raid(p) and invoked(p, "dehydration") and "brew" in (arg or "").lower():
        say("Your invocations forbid that.", "byellow")
        return None
    return inner(p, arg)


@spec_cost.around
def _spec_cost_in_raid(inner: Callable[..., Any], p: Player, sp: dict[str, Any]) -> int:
    return 100 if invoked(p, "overly draining") else inner(p, sp)


@ring_of_life.around
def _no_ring_of_life(inner: Callable[..., Any], p: Player) -> bool:
    return False if raid(p) else inner(p)


@handle_death.around
def _die_in_raid(inner: Callable[..., Any], p: Player) -> Any:
    r = raid(p)
    if not r or p.god:
        return inner(p)
    p.combat = None
    clear_status(p)
    p.stat_drain = {}
    r["deaths"] += 1
    r["points"] = int(r["points"] * 0.8)
    p.hp, p.prayer_points = p.max_hp, max(p.prayer_points, p.prayer_max() // 2)
    show_art(ART_DEATH, "bred")
    limit = next(
        (
            n
            for i, n in (("persistence", 5), ("softcore run", 3), ("hardcore run", 1))
            if i in r["inv"]
        ),
        None,
    )
    if limit and r["deaths"] >= limit:
        end_raid(p)
        p.location = "toa_lobby"
        banner("THE RAID IS OVER", color="bred", line_color="red")
        say(
            f"{r['deaths']} deaths was your limit. The Tombs put you outside, with your things.",
            "byellow",
        )
    else:
        p.location = "toa_nexus"
        banner("YOU HAVE DIED", color="bred", line_color="red")
        say(
            "You wake in the nexus with your things. What you finished stays finished, and "
            "the boss is whole again. (-20% points"
            + (f", death {r['deaths']} of {limit}" if limit else "")
            + ")",
            "grey",
        )

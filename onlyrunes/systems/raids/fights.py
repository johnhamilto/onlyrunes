"""How raid fights differ from others: guards, wards, gates, answers to signs, and deaths."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.core.banners import ART_DEATH
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, Monster
from onlyrunes.core.term import banner, paint, say, session, show_art
from onlyrunes.systems.combat.boss_access import boss_auto_block, has_unlock
from onlyrunes.systems.combat.conditions import Condition, foe_conditions, your_conditions
from onlyrunes.systems.combat.defeat import handle_death
from onlyrunes.systems.combat.fight import combat_prompt, takes_answer
from onlyrunes.systems.combat.foes import foe_loses, new_monster
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.status import clear_status
from onlyrunes.systems.combat.turns import ring_of_life
from onlyrunes.systems.raids.signs import RAID_BOSSES
from onlyrunes.systems.raids.state import RAIDS, end_raid, raid, raid_level, raid_of, record


# --- your hits: guards, wards and gates ----------------------------------------
@resolve_player_hit.around
def _hit_raid_boss(
    inner: Callable[..., str | None],
    p: Player,
    m: Monster,
    acc_mult: float = 1.0,
    dmg_mult: float = 1.0,
) -> str | None:
    if not m.get("raid"):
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
    """Only your own hits break a ward or bring a raid boss down."""
    if m.get("raid"):
        dmg = 0 if m.get("ward") or m.get("stand") else max(0, min(dmg, m["cur"] - 1))
    inner(p, m, dmg)


def _damage_through(p: Player, m: Monster, dealt: int) -> int:
    """What is left of a hit after guards and weaknesses."""
    if m.get("guard") == p.style and not m.get("ward"):
        dealt = -(-dealt // 4)
        say(f"  {m['name'].title()} guards against {p.style}: only {dealt} gets through.", "grey")
    hit = RAID_BOSSES[m["name"]].hit
    if hit:
        dealt = hit(p, m, dealt)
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
def _fit_to_raid(inner: Callable[..., Monster], p: Player, mname: str) -> Monster:
    m = inner(p, mname)
    if m.get("raid"):
        m["gates"] = list(RAID_BOSSES[mname].gates)
        m["hun_style"] = "magic"
        RAIDS[m["raid"]].scale(p, m)
    return m


# --- the fight around it: answers and what the prompt says ---------------------
@takes_answer.around
def _accept_answer(inner: Callable[..., bool], p: Player, m: Monster, raw: str) -> bool:
    """In a manual fight: is this one of the answers on offer? Remember it."""
    if not m.get("raid"):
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
    if not m or not m.get("raid"):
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
        choices = "" if session.web else ": " + " · ".join(c for _l, c in tell["choices"])
        say(tell["ask"] + choices, "byellow", "bold")
    elif m.get("always") and not session.web:
        print("  " + paint("Move: " + " · ".join(c for _l, c in m["always"]), "grey"))


@foe_conditions.listen(order=0)
def _what_a_raid_boss_shows(p: Player, m: Monster, out: list[Condition]) -> None:
    if m.get("ward"):
        out.append((f"{m['ward_name']}: {m['ward']} left", "good"))
    if m.get("core"):
        out.append(("takes double damage", "bad"))
    if m.get("guard") and not m.get("ward"):
        out.append((f"guards against {m['guard']}", "good"))
    if m.get("cue") and m["cue"] == m.get("hun_style"):
        out.append((f"next attack: {m['cue']}", ""))


@your_conditions.listen(order=5)
def _bleeding(p: Player, out: list[Condition]) -> None:
    if p.combat and p.combat.get("bleed"):
        out.append((f"bleeding ({p.combat['bleed']})", "bad"))


@boss_auto_block.around
def _auto_block_until_cleared(inner: Callable[..., str | None], p: Player, boss: str) -> str | None:
    key = MONSTERS[boss].get("raid")
    if not key:
        return inner(p, boss)
    kind, done = RAIDS[key], record(p, key)
    if done["clears"] < kind.auto_clears:
        return (
            f"it can't be auto-fought until you have finished the raid {kind.auto_clears} "
            f"times ({done['clears']}/{kind.auto_clears})"
        )
    if raid_level(p) > done["best"]:
        return f"auto-fights only work up to the raid level you have beaten ({done['best']})"
    if not has_unlock(p, "auto boss"):
        return "it can't be auto-fought without the AUTO BOSS unlock from Vannaka in Edgeville"
    return None


# --- deaths ---------------------------------------------------------------------
@ring_of_life.around
def _no_ring_of_life(inner: Callable[..., bool], p: Player) -> bool:
    return False if raid(p) else inner(p)


@handle_death.around
def _die_in_raid(inner: Callable[..., Any], p: Player) -> Any:
    run, kind = raid(p), raid_of(p)
    if not run or not kind or p.god:
        return inner(p)
    p.combat = None
    clear_status(p)
    p.stat_drain = {}
    run["deaths"] += 1
    run["points"] = int(run["points"] * (1 - kind.death_cost))
    p.hp, p.prayer_points = p.max_hp, max(p.prayer_points, p.prayer_max() // 2)
    show_art(ART_DEATH, "bred")
    limit = kind.death_limit(run)
    if limit and run["deaths"] >= limit:
        end_raid(p)
        p.location = kind.lobby
        banner("THE RAID IS OVER", color="bred")
        many = "One death was" if limit == 1 else f"{limit} deaths were"
        say(f"{many} your limit. You are put outside, with your things.", "byellow")
        return None
    p.location = kind.death_room(p, run)
    banner("YOU HAVE DIED", color="bred")
    say(
        "You wake with your things. What you finished stays finished, and the boss is whole "
        f"again. (-{kind.death_cost:.0%} points"
        + (f", death {run['deaths']} of {limit}" if limit else "")
        + ")",
        "grey",
    )
    return None

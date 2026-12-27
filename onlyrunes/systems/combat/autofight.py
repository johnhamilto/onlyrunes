"""'fight', and runs of fights that go on by themselves."""

from __future__ import annotations

import contextlib
import copy
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import BROTHERS, MONSTERS, ROOMS, command
from onlyrunes.core.term import banner, paint, say
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.character.consumables import eat_up, foods_carried
from onlyrunes.systems.combat.auto_gear import auto_kit
from onlyrunes.systems.combat.boss_access import boss_auto_block
from onlyrunes.systems.combat.defeat import handle_death
from onlyrunes.systems.combat.fight import start_combat
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.quickfight import fight_auto
from onlyrunes.systems.combat.showcase import RANK_COLOR
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.commands.runs import REPEAT_SECONDS, RUNS, RunKind, current_run, play_run
from onlyrunes.systems.quests.spawns import room_monsters


def start_auto(p: Player, target: str, count: int | None, barrows: bool = False) -> None:
    """Engage the autopilot: the game fights for you, one kill at a time, until you
    give any other command."""
    rank = MONSTERS[target].get("rank", "medium")
    p.auto = {"target": target, "count": count, "done": 0, "xp": {}, "loot": {}, "barrows": barrows}
    name = "Barrows brothers" if barrows else target
    banner(
        f"Auto-fight: {name}" + (f" \u00d7{count}" if count else ""),
        color="gold",
        line_color="brown",
    )
    print(
        "  "
        + paint(f"rank: {rank}", RANK_COLOR.get(rank, "white"))
        + paint("   (the game fights for you \u2014 'stop' breaks it off)", "grey")
    )
    play_run(p, crowded=_auto_stopped if count is None else None)


def _auto_stopped(p: Player) -> None:
    _auto_finish(p, "stopped")


def _break_off(p: Player) -> None:
    p.auto = None
    say("(You break off the auto-fight.)", "byellow")


def _next_foe(p: Player) -> str | None:
    """The monster this run fights next, or None when there is nothing left of it."""
    a = current_run(p)
    if a.get("barrows"):
        left = brothers_left(p)
        if not left or p.location != "barrows_mounds":
            return None
        a["target"] = left[0]
    elif (
        a["done"] and MONSTERS[a["target"]].get("boss") and a["target"] not in room_monsters(p)
    ):  # a one-time quest foe
        return None
    target: str = a["target"]
    return target


def _kill_step(p: Player) -> None:
    """One kill of an auto-fight."""
    a, target = current_run(p), _next_foe(p)
    if not target:
        _auto_finish(p, "stopped")
        return
    if p.hp <= p.max_hp * 0.4:
        eat_up(p)  # retreat only when the pack is empty
    if p.hp <= p.max_hp * 0.4 and a["done"] > 0:
        _auto_finish(p, "retreat")
        return
    auto_kit(p, new_monster(p, target))
    before = copy.copy(p)
    before.skills, before.inventory = dict(p.skills), dict(p.inventory)
    p.auto_drank, p.log_news = {}, []
    ate: dict[str, int] = {}  # eaten during this fight
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res = fight_auto(p, target, ate)
        if res == "won":
            on_kill(p, target)
    if res != "won":
        if res == "noattack":
            print(buf.getvalue().strip()[-200:], end="")
        elif res == "fled":
            print(end="")
        _auto_finish(p, res if res in ("died", "nofood") else "stopped")
        return
    a["done"] += 1
    _say_kill(p, target, before)
    _say_kill_extras(p, before, ate)
    if a["count"] and a["done"] >= a["count"]:
        _auto_finish(p, "done")
    elif ate and not foods_carried(p):  # this foe needs food, and there is none left
        _auto_finish(p, "nofood")
    elif p.hp <= p.max_hp * 0.3:
        _auto_finish(p, "retreat")


def _say_kill(p: Player, target: str, before: Player) -> None:
    """The run's line for this kill; adds it to the run's totals."""
    a = current_run(p)
    n, count = a["done"], a["count"]
    gained = {s: p.skills[s] - before.skills[s] for s in SKILLS}
    loot = {i: q - before.count(i) for i, q in p.inventory.items() if q > before.count(i)}
    for total, new in ((a["xp"], gained), (a["loot"], loot)):
        for key, v in new.items():
            if v:
                total[key] = total.get(key, 0) + v
    share = p.hp / p.max_hp
    print(
        f"  [{n}{f'/{count}' if count else ''}] slew the {target}  "
        + paint(f"+{int(sum(gained.values()))} xp", "bcyan")
        + "  "
        + paint(", ".join(f"{i} x{v}" for i, v in loot.items()) or "no loot", "byellow")
        + "  "
        + paint(
            f"HP {max(p.hp, 0)}/{p.max_hp}",
            "bgreen" if share > 0.5 else "byellow" if share > 0.3 else "bred",
        )
        + (paint(f"  ({count - n:,} left)", "grey") if count else "")
    )


def _say_kill_extras(p: Player, before: Player, ate: dict[str, int]) -> None:
    """What the kill cost and what came of it, a line for each."""

    def line(text: str, *styles: str) -> None:
        print("       " + paint(text, *styles))

    if ate:
        left = sum(p.count(f) for f in foods_carried(p))
        line(
            "ate " + ", ".join(f"{n}x {f}" for f, n in ate.items()) + f" \u2014 {left} food left",
            "lime",
        )
    if p.auto_drank:
        line(
            "drank " + ", ".join(f"{n}x {f} ({p.count(f)} left)" for f, n in p.auto_drank.items()),
            "lime",
        )
    for text, color in p.log_news:
        line(text.strip(), color, "bold")
    if before.slayer_task and p.slayer_task is None:
        line(
            f"SLAYER TASK COMPLETE: +{p.slayer_points - before.slayer_points}"
            f" points (total {p.slayer_points})",
            "teal",
            "bold",
        )
    ups = [s for s in SKILLS if p.lvl(s) > before.lvl(s)]
    if ups:
        line("LEVEL UP: " + ", ".join(f"{s} {p.lvl(s)}" for s in ups), "byellow", "bold")


def _auto_finish(p: Player, outcome: str) -> None:
    """Close out an autopilot run with the totals."""
    a = p.auto
    p.auto = None
    if not a:
        return
    print()
    foes = "Barrows brother" if a.get("barrows") else a["target"]
    print(
        paint(f"  Defeated {a['done']} {foes}(s).", "bgreen", "bold")
        + paint(f"    HP {max(p.hp, 0)}/{p.max_hp}", "white")
    )
    if a["xp"]:
        print(
            "  "
            + paint("Total XP: ", "bcyan")
            + ", ".join(f"{s} +{int(v)}" for s, v in a["xp"].items())
        )
    if a["loot"]:
        print(
            "  "
            + paint("Total loot: ", "byellow")
            + ", ".join(f"{i} x{v}" for i, v in sorted(a["loot"].items()))
        )
    if a.get("barrows") and outcome != "died":
        left = len(brothers_left(p))
        say(
            f"  {left} still to go." if left else "  All six are at rest \u2014 'loot' the chest!",
            "bmagenta",
        )
    if outcome == "retreat":
        say("  You break off, badly wounded \u2014 rest or heal before continuing.", "byellow")
    elif outcome == "nofood":
        say("  You break off \u2014 you are out of food.", "byellow")
    elif outcome == "stopped":
        say("  The auto-fight stopped.", "grey")
    elif outcome == "died":
        say(f"  You were slain after {a['done']} kill(s).", "bred")
        handle_death(p)


RUNS["fight"] = RunKind(_kill_step, _break_off, lambda p: REPEAT_SECONDS)


def _split_order(arg: str) -> tuple[list[str], bool, int | None]:
    """(words of the name, auto-fight?, how many). 'auto', a number or 'all' starts an
    auto-fight; without a number it goes on until something stops it (None)."""
    count = None
    auto = False
    words = []
    for t in arg.strip().lower().split():
        if t == "auto" or t == "all":
            auto = True
        elif t.isdigit():
            auto = True
            count = max(1, int(t))
        else:
            words.append(t)
    return words, auto, count


def _pick_target(p: Player, words: list[str], monsters: list[str]) -> str | None:
    """The monster here that the words mean, or None (and says why)."""
    if words == ["task"]:  # 'fight task all'
        task = p.slayer_task
        if not task or task["remaining"] <= 0:
            say("You have no slayer task.", "byellow")
            return None
        words = [task["monster"]]
    target = " ".join(words) or monsters[0]
    if target in monsters:
        return target
    # 'fight rex' should find dagannoth rex — unique substring match
    near = [m for m in monsters if target in m]
    if len(near) == 1:
        return near[0]
    if near:
        say(f"Which one? {', '.join(near)}")
    else:
        say(f"No {target} here. Monsters: {', '.join(monsters)}")
    return None


@command("fight", "attack", "kill")
def cmd_fight(p: Player, arg: str) -> None:
    monsters = room_monsters(p)
    if not monsters:
        say(
            "The brothers lie under the mounds: 'dig' fights the next one, "
            "'dig auto' fights them all."
            if ROOMS[p.location].get("barrows")
            else "There's nothing to fight here."
        )
        return
    words, auto, count = _split_order(arg)
    target = _pick_target(p, words, monsters)
    if not target:
        return
    sreq = MONSTERS[target].get("slayer_req", 0)
    if sreq and p.lvl("slayer") < sreq:
        say(f"You need slayer level {sreq} to know how to harm a {target}.", "byellow")
        return
    if MONSTERS[target].get("boss"):
        why = boss_auto_block(p, target)
        if auto and why:
            say(f"The {target} is a BOSS — {why}. Face it yourself!", "bmagenta")
            auto = False
    if not auto:
        start_combat(p, target)  # interactive turn-based
        return
    task = p.slayer_task
    if count is None and task and task["monster"] == target:
        count = task["remaining"] or None  # on task: to the end of the task
    start_auto(p, target, count)


# --- Barrows: 'dig auto' ------------------------------------------------------
def brothers_left(p: Player) -> list[str]:
    return [b for b in BROTHERS if b not in set(p.barrows)]

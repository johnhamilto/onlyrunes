"""Slayer tasks: the masters who give them, the points they pay, and the reward shop."""

from __future__ import annotations

import random

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, cape_perk
from onlyrunes.core.tables import MONSTERS, ROOMS, SLAYER_TARGETS, command
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.house.cape_rack import some_more
from onlyrunes.systems.quests.kills import SLAYER_POINTS


def _task_homes(monster: str) -> str:
    """Where a monster lives, up to four places."""
    homes = {r["name"] for r in ROOMS.values() if monster in r.get("monsters", [])}
    return ", ".join(sorted(homes)[:4])


def _give_task(p: Player, master: str, targets: list[str], lo: int, hi: int) -> None:
    mon = random.choice(targets)
    amt = random.randint(lo, hi)
    p.slayer_task = {"monster": mon, "amount": amt, "remaining": amt}
    banner("Slayer Assignment", color="teal", line_color="teal")
    say(f'{master}: "Your task: slay {amt} {mon}s."', "teal")
    homes = _task_homes(mon)
    if homes:
        say("  Find them at: " + homes, "grey")
    say("  (Check progress with 'task'; spend points with 'slayerbuy'.)", "grey")


def talk_slayer_master(p: Player) -> None:
    if not p.members:
        say(
            'Vannaka: "Slayer is a members art, friend. Get membership and I\'ll set you a task."',
            "bmagenta",
        )
        return
    task = p.slayer_task
    if task and task["remaining"] > 0:
        say(
            f"Vannaka: \"You're still on the hunt — {task['remaining']} of "
            f'{task["amount"]} {task["monster"]}s to go. Get to it!"',
            "teal",
        )
        return
    _give_task(p, "Vannaka", SLAYER_TARGETS, 10, 25)


@on_kill.listen(order=10)
def _slayer_kill(p: Player, target: str) -> None:
    task = p.slayer_task
    if not task or target != task["monster"] or task["remaining"] <= 0:
        return
    p.gain_xp("slayer", MONSTERS[target]["hp"])
    task["remaining"] -= 1
    if task["remaining"] > 0:
        print("  " + paint(f"Slayer: {task['remaining']} {target}s to go.", "teal"))
        return
    _complete_task(p, target, task["amount"])
    p.slayer_task = None


def _complete_task(p: Player, target: str, amount: int) -> None:
    pts = SLAYER_POINTS.get(MONSTERS[target].get("rank", "medium"), 5)
    p.task_streak += 1
    mult = 5 if p.task_streak % 10 == 0 else 3 if p.task_streak % 5 == 0 else 1
    pts *= mult
    if cape_perk(p, "slayer"):
        pts += some_more(pts)
    p.slayer_points += pts
    banner("SLAYER TASK COMPLETE", color="teal", line_color="teal")
    say(
        f"You finish your task of {amount} {target}s! "
        f"+{pts} Slayer points (total {p.slayer_points}). See a Slayer "
        "Master for another.",
        "teal",
        "bold",
    )
    if mult > 1:
        say(f"  \u2726 Task streak {p.task_streak} \u2014 \u00d7{mult} points!", "gold", "bold")
    else:
        say(f"  (Task streak: {p.task_streak} \u2014 bonuses at every 5th and 10th.)", "grey")


@command("slayer")
def cmd_task(p: Player, _a: str) -> None:
    if not p.members:
        say("Slayer is members-only. Type 'membership' to unlock it.", "bmagenta")
        return
    banner("Slayer", color="teal", line_color="teal")
    print(
        "  "
        + paint(f"Slayer level {p.lvl('slayer')}", "teal")
        + paint(f"    Points: {p.slayer_points}", "white")
    )
    t = p.slayer_task
    if t and t["remaining"] > 0:
        print("  " + paint(f"Task: slay {t['remaining']}/{t['amount']} {t['monster']}s", "white"))
        homes = _task_homes(t["monster"])
        if homes:
            print("  " + paint("Found at: " + homes, "grey"))
    else:
        print("  " + paint("No active task — see Vannaka, the Slayer Master in Edgeville.", "grey"))
    print(
        "  " + paint(f"Task streak: {p.task_streak} (bonus points at every 5th and 10th)", "teal")
    )
    print(
        "  "
        + paint(
            "Spend points with 'slayerbuy' (helmet, gear, xp, "
            "skips \u2014 skipping resets your streak).",
            "grey",
        )
    )


SLAYER_REWARDS = {
    "slayer helmet": (60, "a snarling helmet: +15% accuracy & damage against your slayer task"),
    "slayer tome": (25, "Vannaka's teachings: +2,500 slayer xp, instantly"),
    "task skip": (8, "abandon your current task and get a fresh one"),
}


def _hand_over(p: Player, reward: str) -> None:
    if reward in ("earmuffs", "mirror shield", "rock hammer"):
        p.add(reward)
        say(f"Vannaka hands over the {reward}. Use it well.", "teal")
    elif reward == "slayer helmet":
        p.add("slayer helmet")
        say(
            "Vannaka hands you a snarling SLAYER HELMET. Wear it on task and strike true.",
            "teal",
            "bold",
        )
    elif reward == "slayer tome":
        say("You absorb Vannaka's hard-won knowledge.", "teal")
        p.gain_xp("slayer", 2500)
    elif reward == "task skip":
        p.slayer_task = None
        p.task_streak = 0
        say("Vannaka waves the task away. 'Talk' to me for a new one.", "teal")


@command("slayerbuy", "rewards")
@extensible
def cmd_slayerbuy(p: Player, arg: str) -> bool | None:
    if not p.members:
        say("Slayer is a members skill. Type 'membership' to unlock it.", "bmagenta")
        return None
    if p.location != "edgeville":
        say("Vannaka trades slayer points in Edgeville.", "grey")
        return None
    want = arg.strip().lower()
    if not want:
        banner("Slayer Rewards", color="teal", line_color="teal")
        print("  " + paint(f"Your points: {p.slayer_points}", "white"))
        for name, (cost, desc) in SLAYER_REWARDS.items():
            print(f"  {name:14} " + paint(f"{cost:>3} pts", "teal") + "  " + paint(desc, "grey"))
        say("  Buy with 'slayerbuy <reward>'.", "grey")
        return None
    reward = next((n for n in SLAYER_REWARDS if want in n), None)
    if not reward:
        say("Vannaka doesn't trade that. ('slayerbuy' lists rewards.)", "grey")
        return None
    cost, _desc = SLAYER_REWARDS[reward]
    if p.slayer_points < cost:
        say(
            f"You need {cost} slayer points ({p.slayer_points} held). Complete tasks to earn more.",
            "byellow",
        )
        return None
    if reward == "task skip" and not p.slayer_task:
        say("You have no task to skip — see Vannaka ('talk').", "grey")
        return None
    p.slayer_points -= cost
    _hand_over(p, reward)
    return None


# --- masters in tiers --------------------------------------------------------------
TURAEL_TARGETS = [
    "chicken",
    "cow",
    "goblin",
    "giant rat",
    "scorpion",
    "giant spider",
    "imp",
    "skeleton",
    "zombie",
]
DURADEL_TARGETS = [
    "bloodveld",
    "basilisk",
    "aberrant spectre",
    "gargoyle",
    "abyssal demon",
    "green dragon",
    "werewolf",
    "ice giant",
    "greater demon",
    "hill giant",
]


def _assign_task(p: Player, master: str, targets: list[str], lo: int, hi: int) -> None:
    task = p.slayer_task
    if task and task["remaining"] > 0:
        say(
            f"{master}: \"You're still on the hunt \u2014 "
            f"{task['remaining']} of {task['amount']} "
            f'{task["monster"]}s to go."',
            "teal",
        )
        return
    pool = [
        t for t in targets if t in MONSTERS and p.lvl("slayer") >= MONSTERS[t].get("slayer_req", 0)
    ]
    if not pool:
        pool = [t for t in targets if t in MONSTERS][:1]
    _give_task(p, master, pool, lo, hi)


@extensible
def talk_turael(p: Player) -> None:
    if not p.members:
        say('Turael: "Slayer is a members art, friend."', "bmagenta")
        return
    _assign_task(p, "Turael", TURAEL_TARGETS, 8, 15)


def talk_duradel(p: Player) -> None:
    if not p.members:
        say('Duradel: "Members only, and I don\'t repeat myself."', "bmagenta")
        return
    if p.combat_level() < 100 or p.lvl("slayer") < 50:
        say(
            "Duradel: \"Come back at combat 100 and slayer 50. I don't "
            'waste my lists on the soft."',
            "byellow",
        )
        return
    _assign_task(p, "Duradel", DURADEL_TARGETS, 15, 35)

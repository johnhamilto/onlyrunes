"""Slayer."""

from __future__ import annotations

import random

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, cape_perk
from onlyrunes.core.tables import MONSTERS, ROOMS, SLAYER_TARGETS, command
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.house.cape_rack import some_more
from onlyrunes.systems.quests.kills import SLAYER_POINTS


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
    mon = random.choice(SLAYER_TARGETS)
    amt = random.randint(10, 25)
    p.slayer_task = {"monster": mon, "amount": amt, "remaining": amt}
    banner("Slayer Assignment", color="teal", line_color="teal")
    say(f'Vannaka: "Your task: slay {amt} {mon}s."', "teal")
    locs = sorted({ROOMS[k]["name"] for k, r in ROOMS.items() if mon in r.get("monsters", [])})
    if locs:
        say("  Find them at: " + ", ".join(locs[:4]), "grey")
    say("  (Check progress with 'task'; spend points with 'slayerbuy'.)", "grey")


@on_kill.listen(order=10)
def _slayer_kill(p: Player, target: str) -> None:
    task = p.slayer_task
    if task and target == task["monster"] and task["remaining"] > 0:
        p.gain_xp("slayer", MONSTERS[target]["hp"])
        task["remaining"] -= 1
        if task["remaining"] <= 0:
            pts = SLAYER_POINTS.get(MONSTERS[target].get("rank", "medium"), 5)
            p.task_streak = p.task_streak + 1
            mult = 5 if p.task_streak % 10 == 0 else 3 if p.task_streak % 5 == 0 else 1
            pts *= mult
            if cape_perk(p, "slayer"):
                pts += some_more(pts)
            p.slayer_points += pts
            banner("SLAYER TASK COMPLETE", color="teal", line_color="teal")
            say(
                f"You finish your task of {task['amount']} {target}s! "
                f"+{pts} Slayer points (total {p.slayer_points}). See a Slayer "
                "Master for another.",
                "teal",
                "bold",
            )
            if mult > 1:
                say(
                    f"  \u2726 Task streak {p.task_streak} \u2014 \u00d7{mult} points!",
                    "gold",
                    "bold",
                )
            else:
                say(
                    f"  (Task streak: {p.task_streak} \u2014 bonuses at every 5th and 10th.)",
                    "grey",
                )
            p.slayer_task = None
        else:
            print("  " + paint(f"Slayer: {task['remaining']} {target}s to go.", "teal"))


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
        locs = sorted(
            {ROOMS[k]["name"] for k, r in ROOMS.items() if t["monster"] in r.get("monsters", [])}
        )
        if locs:
            print("  " + paint("Found at: " + ", ".join(locs[:4]), "grey"))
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


@command("slayerbuy", "rewards")
@extensible
def cmd_slayerbuy(p: Player, arg: str) -> None:
    if not p.members:
        say("Slayer is a members skill. Type 'membership' to unlock it.", "bmagenta")
        return
    if p.location != "edgeville":
        say("Vannaka trades slayer points in Edgeville.", "grey")
        return
    want = arg.strip().lower()
    if not want:
        banner("Slayer Rewards", color="teal", line_color="teal")
        print("  " + paint(f"Your points: {p.slayer_points}", "white"))
        for name, (cost, desc) in SLAYER_REWARDS.items():
            print(f"  {name:14} " + paint(f"{cost:>3} pts", "teal") + "  " + paint(desc, "grey"))
        say("  Buy with 'slayerbuy <reward>'.", "grey")
        return
    name = next((n for n in SLAYER_REWARDS if want in n), None)
    if not name:
        say("Vannaka doesn't trade that. ('slayerbuy' lists rewards.)", "grey")
        return
    cost, _desc = SLAYER_REWARDS[name]
    if p.slayer_points < cost:
        say(
            f"You need {cost} slayer points ({p.slayer_points} held). Complete tasks to earn more.",
            "byellow",
        )
        return
    if name == "task skip" and not p.slayer_task:
        say("You have no task to skip — see Vannaka ('talk').", "grey")
        return
    p.slayer_points -= cost
    if name in ("earmuffs", "mirror shield", "rock hammer"):
        p.add(name)
        say(f"Vannaka hands over the {name}. Use it well.", "teal")
        return
    if name == "slayer helmet":
        p.add("slayer helmet")
        say(
            "Vannaka hands you a snarling SLAYER HELMET. Wear it on task and strike true.",
            "teal",
            "bold",
        )
    elif name == "slayer tome":
        say("You absorb Vannaka's hard-won knowledge.", "teal")
        p.gain_xp("slayer", 2500)
    elif name == "task skip":
        p.slayer_task = None
        p.task_streak = 0
        say("Vannaka waves the task away. 'Talk' to me for a new one.", "teal")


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
    mon = random.choice(pool)
    amt = random.randint(lo, hi)
    p.slayer_task = {"monster": mon, "amount": amt, "remaining": amt}
    banner("Slayer Assignment", color="teal", line_color="teal")
    say(f'{master}: "Your task: slay {amt} {mon}s."', "teal")
    locs = sorted({ROOMS[k]["name"] for k, r in ROOMS.items() if mon in r.get("monsters", [])})
    if locs:
        say("  Find them at: " + ", ".join(locs[:4]), "grey")
    say("  (Check progress with 'task'; spend points with 'slayerbuy'.)", "grey")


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

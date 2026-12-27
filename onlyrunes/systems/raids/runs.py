"""A run from start to chest: the `raid` command, doors, finished steps and the loot."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.core.parsing import DIRECTIONS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, MONSTERS, QUEST_SPAWNS, ROOMS, command
from onlyrunes.core.term import col, paint, say
from onlyrunes.systems.combat.victory import AFTER_SLAYER, on_kill
from onlyrunes.systems.raids.scenes import layer_frames
from onlyrunes.systems.raids.state import (
    RAIDS,
    Raid,
    Run,
    end_raid,
    open_steps,
    raid,
    raid_of,
    record,
    step_in,
)
from onlyrunes.systems.records.collection_log import LOG_PAGES, log_loot, log_pages
from onlyrunes.systems.records.guide import ItemGuide, guide_rows
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.walking import cmd_go

CHEST_SHUT = r"""
      ______________
     /______________\
    |      |==|      |
    |      |__|      |
    |________________|
"""
CHEST_OPEN = r"""
      ______________
     /              \
    /_*__*__**__*__*_\
    |      |==|      |
    |________________|
"""


def add_raid(kind: Raid) -> Raid:
    """Register a raid: its bosses wait in their rooms while a run is at their step."""
    RAIDS[kind.key] = kind
    for name, step in kind.steps.items():
        if step.boss:
            QUEST_SPAWNS.append((step.room, step.boss, _waits(kind, name)))
    return kind


def _waits(kind: Raid, step: str) -> Callable[[Player], bool]:
    def here(p: Player) -> bool:
        run = p.raid if raid_of(p) is kind else None
        return (
            run is not None
            and not run["loot"]
            and step in open_steps(kind, run)
            and kind.ready(p, run, step)
        )

    return here


# --- starting and leaving -------------------------------------------------------
def supplies_carried(p: Player) -> int:
    return sum(
        n
        for i, n in p.inventory.items()
        if "heal" in ITEMS.get(i, {}) or ITEMS.get(i, {}).get("potion")
    )


def _raid_here(p: Player) -> Raid | None:
    return next((kind for kind in RAIDS.values() if kind.lobby == p.location), None)


def start_raid(p: Player, options: list[str] | None = None) -> bool | None:
    """Begin a run with these options, or with the ones chosen last."""
    if raid(p):
        say("You are already in a raid. ('raid leave' ends it)", "byellow")
        return None
    kind = _raid_here(p)
    if not kind:
        lobbies = " and ".join(ROOMS[one.lobby]["name"] for one in RAIDS.values())
        say(f"Raids start in a lobby: {lobbies}.", "grey")
        return None
    chosen = record(p, kind.key)["inv"] if options is None else options
    packed = supplies_carried(p)
    if kind.pack and packed > kind.pack:
        say(
            f"You may bring {kind.pack} pieces of food and potion in all, and you carry "
            f"{packed}. The bank here takes the rest ('deposit').",
            "byellow",
        )
        return None
    refusal = kind.refusal(p, chosen)
    if refusal:
        say(refusal, "byellow")
        return None
    record(p, kind.key)["inv"] = list(chosen)
    p.raid = {
        "raid": kind.key,
        "stages": kind.plan(chosen),
        "inv": list(chosen),
        "level": kind.level_of(chosen),
        "done": [],
        "deaths": 0,
        "points": 0,
        "loot": None,
        **kind.extras(),
    }
    p.location = kind.first
    kind.on_start(p, p.raid)
    cmd_look(p, "")
    return True


def _leave_raid(p: Player) -> bool | None:
    kind = raid_of(p) if raid(p) else None
    if not kind:
        say("You are not in a raid.", "grey")
        return None
    end_raid(p)
    p.location = kind.lobby
    say(f"You leave {kind.name}. The raid is over.", "byellow")
    cmd_look(p, "")
    return True


def _show_records(p: Player) -> None:
    here = _raid_here(p)
    for kind in [here] if here else RAIDS.values():
        done = record(p, kind.key)
        best = f" Best raid level: {done['best']}." if done["best"] >= 0 else ""
        say(f"{kind.name[0].upper()}{kind.name[1:]}: {done['clears']} finished.{best}", "bcyan")
    if here:
        options = record(p, here.key)["inv"]
        nxt = here.words({"inv": options, "level": here.level_of(options)})
        say(f"Next run: {nxt[0].lower()}{nxt[1:]}. 'raid start' begins.", "bcyan")


def _show_progress(p: Player, kind: Raid, run: Run) -> None:
    say(f"{kind.words(run)}. Deaths: {run['deaths']}. Points: {run['points']:,}.", "bcyan")
    now = open_steps(kind, run)
    for steps, _needed in run["stages"]:
        for name in steps:
            done = name in run["done"]
            boss = kind.steps[name].boss
            waits = f"{boss.title()} waits" if boss and kind.ready(p, run, name) else "to do"
            state = "done" if done else waits if name in now else "sealed"
            print(
                "  "
                + paint("✓ " if done else "  ", "bgreen")
                + paint(col(name.capitalize(), 10), "bwhite")
                + paint(state, "grey")
            )
    kind.progress(p, run)


@command("raid")
def cmd_raid(p: Player, arg: str) -> bool | None:
    verb, _space, rest = arg.strip().lower().partition(" ")
    run = raid(p)  # ends one that you walked out of
    if verb in ("start", "begin", "enter"):
        kind = _raid_here(p)
        if not rest or not kind:
            return start_raid(p)
        if rest == "normal":
            return start_raid(p, [])
        if rest not in kind.options:
            choices = ", ".join(["normal", *kind.options])
            say(f"There is no '{rest}' for {kind.name}. Choose one of: {choices}.", "grey")
            return None
        return start_raid(p, [rest])
    if verb in ("leave", "quit", "end"):
        return _leave_raid(p)
    kind = raid_of(p)
    if run and kind:
        open_steps(kind, run)  # fills in the stages of a run from an older save
        _show_progress(p, kind, run)
    else:
        _show_records(p)
    return None


# --- the way through ------------------------------------------------------------
def finish_step(p: Player, step: str) -> None:
    """Call this when a step is done. A boss's death does it by itself."""
    run, kind = p.raid, raid_of(p)
    if not run or not kind or step in run["done"]:
        return
    run["points"] += kind.steps[step].points
    run["done"].append(step)
    if open_steps(kind, run):
        p.location = kind.hub or p.location
        kind.on_step(p, run, step)
        return
    done = record(p, kind.key)
    done["clears"] += 1
    done["best"] = max(done["best"], run["level"])
    run["loot"] = "waiting"
    p.location = kind.vault
    kind.on_win(p, run)


@on_kill.listen(order=AFTER_SLAYER)
def _raid_kill(p: Player, target: str) -> None:
    kind = raid_of(p)
    if kind and MONSTERS[target].get("raid") == kind.key:
        step = next((n for n, s in kind.steps.items() if s.boss == target), None)
        if step:
            finish_step(p, step)


def _reachable(kind: Raid, run: Run, step: str) -> bool:
    return step in run["done"] or step in open_steps(kind, run)


@cmd_go.around
def _guard_the_doors(inner: Callable[..., Any], p: Player, arg: str) -> Any:
    here, way = p.location, arg.strip().lower()
    dest = ROOMS[here]["exits"].get(DIRECTIONS.get(way, way))
    run, kind = raid(p), raid_of(p)
    for other in RAIDS.values():
        step = step_in(other, dest or "")
        if step and not (run and other is kind and _reachable(other, run, step)):
            say(other.sealed(step), "byellow")
            return None
    if kind and dest and here == kind.vault and run and run["loot"] == "waiting":
        say("Open the chest first ('claim'). It will not wait for you.", "byellow")
        return None
    r = inner(p, arg)
    raid(p)  # walking out ends the raid
    return r


# --- the chest ------------------------------------------------------------------
@command("claim")
def cmd_claim(p: Player, _arg: str) -> bool | None:
    run, kind = raid(p), raid_of(p)
    if not run or not kind or p.location != kind.vault or run["loot"] != "waiting":
        say("There is nothing here to claim.", "grey")
        return None
    run["loot"] = "taken"
    chest, unique = kind.chest, None
    if random.random() < kind.unique_chance(run):
        weights = list(chest.uniques.values())
        unique = random.choices(list(chest.uniques), weights=weights)[0]
    shut, opened = chest.art or (CHEST_SHUT, CHEST_OPEN)
    glow = "purple" if unique else "white"
    layer_frames(
        (shut, "brown"),
        (shut, glow),
        (shut, glow, "bold"),
        (opened, glow),
        (opened, "gold", "bold"),
        delay=0.3,
    )
    if unique:
        p.add(unique)
        log_loot(p, unique, 1, chest.source)
        say(f"The light turns PURPLE. {unique.upper()}!", "bmagenta", "bold")
        return True
    size = kind.loot_size(run)
    for item, lo, hi in random.sample(chest.common, 3):
        n = max(1, int(random.randint(lo, hi) * size))
        p.add(item, n)
        log_loot(p, item, n, chest.source)
        print("  " + paint(f"Loot: {item} x{n:,}", "byellow"))
    return True


@log_pages.around
def _add_raid_pages(inner: Callable[..., Any]) -> dict[str, dict[str, Any]]:
    if LOG_PAGES:
        return LOG_PAGES
    inner()
    for kind in RAIDS.values():
        chest = kind.chest
        total = sum(chest.uniques.values())
        LOG_PAGES[chest.page] = {
            "section": "raids",
            "from": [chest.source],
            "items": {
                item: [(chest.source, chest.usual_chance * weight / total)]
                for item, weight in chest.uniques.items()
            },
        }
    return LOG_PAGES


@guide_rows.listen(order=110)
def _guide_rewards(guide: ItemGuide) -> None:
    for kind in RAIDS.values():
        total = sum(kind.chest.uniques.values())
        for item, weight in kind.chest.uniques.items():
            guide.put(item, "get", f"{kind.name}, {weight:g} in {total:g} of its rare rewards")

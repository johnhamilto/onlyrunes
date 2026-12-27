"""Pantry, restoration pool and servant: 'feast', 'bathe' and 'servant'."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, command
from onlyrunes.core.term import say
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.house.building import SAW
from onlyrunes.systems.house.upgrades import need_home


def meals_ready(p: Player) -> list[str]:
    return [f for f in foods_carried(p) if ITEMS[f]["heal"] >= 12 and not ITEMS[f].get("potion")]


@command("feast")
def cmd_feast(p: Player, _a: str) -> None:
    if need_home(p, "pantry"):
        return
    if p.hp >= p.max_hp + 10:
        say("You couldn't eat another bite.", "grey")
        return
    meals = meals_ready(p)
    if not meals:
        say("You need a proper meal: lobster or better.", "byellow")
        return
    p.take(meals[-1])  # the plainest meal that will do
    p.hp = p.max_hp + 10
    say(
        f"You feast on the {meals[-1]}. Health {p.hp}/{p.max_hp}: the extra 10 "
        "lasts until you lose it.",
        "bgreen",
    )


@command("bathe")
def cmd_bathe(p: Player, _a: str) -> None:
    if need_home(p, "restoration pool"):
        return
    p.hp = max(p.hp, p.max_hp)
    p.prayer_points = p.prayer_max()
    p.run_energy = p.spec_energy = 100
    p.stat_drain, p.poison = {}, 0
    p.blessed = 10
    say(
        "The water takes it all: health, prayer, energy, special attack. For "
        "your next 10 kills, prayer drains 25% slower.",
        "bgreen",
    )


@command("servant")
def cmd_servant(p: Player, arg: str) -> bool | None:
    if need_home(p, "servant"):
        return None
    want = arg.strip().lower()
    kinds = [logs for logs in SAW if p.has(logs) and (want in ("", "all") or want in logs)]
    if not kinds:
        say("Your servant saws: " + ", ".join(SAW) + ". You have none of those.", "byellow")
        return None
    done = False
    for logs in kinds:
        plank, fee = SAW[logs]
        fee = -(-fee * 11 // 10)
        n = min(p.count(logs), p.count("coins") // fee)
        if not n:
            say(f"The servant wants {fee} coins for each of the {logs}.", "byellow")
            continue
        p.take(logs, n)
        p.take("coins", n * fee)
        p.add(plank, n)
        done = True
        say(f"Your servant returns with {n:,} {plank}s. (-{n * fee:,} coins)", "bgreen")
    return True if done else None

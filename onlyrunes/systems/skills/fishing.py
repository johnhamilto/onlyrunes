"""Fishing: the spots, what bites there, and the harpoons that speed it up."""

from __future__ import annotations

import random

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    COOK_XP,
    EFFECT_NOTES,
    FISH,
    RAW_TO_COOKED,
    ROOMS,
    add_item,
    command,
)
from onlyrunes.core.term import say
from onlyrunes.systems.commands.runs import REPEAT_SECONDS
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.skills.tools import gather_chance

# Levels, XP and healing are Old School's. Bait is left out.
# spot: (kind of tool, the tool's name)
FISH_SPOTS = {
    "net": ("net", "small fishing net"),
    "rod": ("rod", "fishing rod"),
    "fly": ("fly", "fly fishing rod"),
    "harpoon": ("harpoon", "harpoon"),
    "cage": ("cage", "lobster pot"),
    "reef": ("net", "small fishing net"),
    "vessel": ("vessel", "karambwan vessel"),
    "deep": ("rod", "fishing rod"),
    "dark": ("cage", "lobster pot"),
}


def add_fish() -> None:
    for name, spot, lvl, xp, cook, cook_xp, heal, value, room in (
        ("monkfish", "reef", 62, 120, 62, 150, 16, 220, "fishing_guild"),
        ("karambwan", "vessel", 65, 50, 30, 190, 18, 260, "tai_bwo_wannai"),
        ("anglerfish", "deep", 82, 120, 84, 230, 22, 600, "mos_le_harmless"),
        ("dark crab", "dark", 85, 130, 90, 215, 22, 550, "wilderness_wastes"),
    ):
        add_item("raw " + name, value, members=True)
        add_item(name, int(value * 1.4), heal=heal, members=True)
        FISH[spot] = [("raw " + name, lvl, xp)]
        RAW_TO_COOKED["raw " + name] = (name, "burnt fish", cook)
        COOK_XP["raw " + name] = cook_xp
        ROOMS[room]["fish_tools"] = ROOMS[room].get("fish_tools", []) + [spot]
    EFFECT_NOTES["anglerfish"] = "can take you over your maximum hitpoints"


Fish = tuple[str, int, float]  # raw fish, level, xp


def _fish_pick(p: Player, want: str) -> str | tuple[str, Fish]:
    """(spot, (fish, level, xp)) for 'fish <want>' here, or a refusal as text."""
    spots = room_view(p).get("fish_tools", [])
    if not spots:
        return "No fishing spot here."
    usable = [t for t in spots if p.find_tool(FISH_SPOTS[t][0])]
    if not usable:
        return "You need: " + " or ".join(dict.fromkeys(FISH_SPOTS[t][1] for t in spots))
    if want:
        named = [(t, o) for t in usable for o in FISH[t] if want in o[0]]
        if named and want not in usable:  # a fish by name
            spot, fish = min(named, key=lambda n: (n[1][0] != "raw " + want, n[1][1]))
            if p.lvl("fishing") < fish[1]:
                return f"You need fishing level {fish[1]} to catch {fish[0]}."
            return spot, fish
        by_tool = next((t for t in usable if want in t), None)
        if not by_tool:
            return f"You can't fish '{want}' here. Spots: " + ", ".join(
                f"{t} ({', '.join(o[0].replace('raw ', '') for o in FISH[t])})" for t in usable
            )
        usable = [by_tool]
    able = [(t, o) for t in usable for o in FISH[t] if p.lvl("fishing") >= o[1]]
    able = [x for x in able if x[0] == able[0][0]]
    if not able:
        return f"You need fishing level {FISH[usable[0]][0][1]} to fish here."
    return max(able, key=lambda x: x[1][1])


@command("fish", repeats=True)
@extensible
def cmd_fish(p: Player, arg: str) -> bool | None:
    pick = _fish_pick(p, arg.strip().lower())
    if isinstance(pick, str):
        say(pick)
        return None
    fish, lvl, xp = pick[1]
    say("You cast out your line...")
    if random.random() < gather_chance(p.lvl("fishing"), lvl):
        p.add(fish)
        say(f"You catch some {fish}.")
        p.gain_xp("fishing", xp)
        return True
    say("You fail to catch anything.")
    return False


# --- harpoons ------------------------------------------------------------------
# harpoon: (fishing level, seconds a catch). Old School: 20% and 35% faster.
HARPOONS = {
    "dragon harpoon": (61, REPEAT_SECONDS / 1.2),
    "crystal harpoon": (71, REPEAT_SECONDS / 1.35),
}


def harpoon_seconds(p: Player, arg: str) -> float:
    pick = _fish_pick(p, arg)
    if isinstance(pick, str) or pick[0] != "harpoon":
        return REPEAT_SECONDS
    return min(
        [s for h, (lvl, s) in HARPOONS.items() if p.has(h) and p.lvl("fishing") >= lvl],
        default=REPEAT_SECONDS,
    )

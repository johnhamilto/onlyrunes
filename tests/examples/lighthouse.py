"""An example of new content in one module: a place, an item, a boss, a quest and a skill.

Copy this to onlyrunes/content/<region>/ and add it to content/__init__.py to put it in the
game. tests/test_extending.py plays it."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.core.buttons import Group, room_buttons
from onlyrunes.core.completions import Offer, completes
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_TURN,
    MONSTERS,
    QUEST_SPAWNS,
    REGIONS,
    ROOMS,
    add_item,
    add_mob,
    add_quest,
    command,
)
from onlyrunes.core.term import banner, paint, say
from onlyrunes.core.xp import add_skill
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.records.guide import guide_rows

# ---- the place -----------------------------------------------------------------------
ROOMS["lighthouse"] = {
    "name": "Lighthouse",
    "desc": "A dark lamp above a black sea. ('sail skiff' trains Sailing)",
    "exits": {"south": "port_sarim"},
    "npc": ["dark_lamp"],
}
ROOMS["port_sarim"]["exits"]["lighthouse"] = "lighthouse"
REGIONS["lighthouse"] = "Falador"

# ---- an item -------------------------------------------------------------------------
add_item("storm lantern", 5000, no_ge=True, equip={"slot": "shield", "dmagic": 12, "prayer": 3})


@guide_rows.listen(order=60)
def _where_the_lantern_is(guide) -> None:
    guide.put("storm lantern", "get", "the reward of The Dark Lamp")


# ---- a skill, with its command, what the box suggests, and its button -----------------
add_skill("sailing")
BOATS = {"skiff": (1, 20), "sloop": (30, 90)}  # boat: level, xp


@command("sail", repeats=True)
def cmd_sail(p: Player, arg: str) -> bool | None:
    boat = arg.strip().lower() or "skiff"
    if p.location != "lighthouse" or boat not in BOATS:
        say("Sail what? The boats are at the Lighthouse: " + ", ".join(BOATS) + ".")
        return None
    level, xp = BOATS[boat]
    if p.lvl("sailing") < level:
        say(f"You need sailing level {level} for a {boat}.", "byellow")
        return None
    say(f"You take the {boat} around the rocks.")
    p.gain_xp("sailing", xp)
    return True


@completes("sail")
def _boats(p: Player, _verb: str) -> list[Offer]:
    return [
        (boat, f"Sailing {level}", p.lvl("sailing") >= level) for boat, (level, _x) in BOATS.items()
    ]


@room_buttons(order=45)
def _harbour(p: Player) -> Iterator[Group]:
    if p.location == "lighthouse":
        yield Group("harbour", "gather", [("Sail", "sail"), ("All", "sail all")])


# ---- a boss --------------------------------------------------------------------------
add_mob(
    "the drowned keeper",
    {
        "hp": 40,
        "att": 20,
        "def": 10,
        "maxhit": 6,
        "cb": 40,
        "atktype": ["crush"],
        "weak": "stab",
        "dstab": 0,
        "dslash": 10,
        "dcrush": 10,
        "dmagic": 10,
        "drange": 10,
    },
    [("big bones", 1, 1, 1.0)],
)
MONSTERS["the drowned keeper"]["boss"] = True


def _lamp_glass(p: Player, _m: dict, dmg: int) -> None:
    if dmg > 3:
        p.prayer_points = max(0, p.prayer_points - 1)
        print("  " + paint("Cold light drains your prayer.", "bmagenta"))


ATTACKS = [
    {
        "w": 3,
        "label": "his hook",
        "verb": "swings",
        "color": ("brown",),
        "mult": 1.0,
        "builder": lambda: ["   ?", "  J "],
    },
    {
        "w": 1,
        "label": "the broken lamp",
        "verb": "throws",
        "color": ("bcyan",),
        "mult": 0.8,
        "atype": "magic",
        "effect": _lamp_glass,
        "builder": lambda: ["  o", " * *"],
    },
]
BOSS_TURN["the drowned keeper"] = lambda p, m: boss_take_turn(p, m, ATTACKS)


# ---- a quest ------------------------------------------------------------------------
def _talk(p: Player) -> None:
    stage = p.quests.get("dark_lamp", "not_started")
    if stage == "not_started":
        say('Ada: "The keeper drowned, and he still comes up the stairs. End it."')
        p.quests["dark_lamp"] = "keeper"
    elif stage == "won":
        p.quests["dark_lamp"] = "complete"
        p.add("storm lantern")
        banner("QUEST COMPLETE: The Dark Lamp")
    else:
        say('Ada: "Is he gone?"' if stage == "keeper" else 'Ada: "The lamp burns."')


add_quest(
    "dark_lamp",
    "The Dark Lamp",
    npc="Ada",
    starts="Ada, the Lighthouse",
    points=1,
    talk=_talk,
    hints={"keeper": "defeat the drowned keeper", "won": "tell Ada"},
)
QUEST_SPAWNS.append(
    ("lighthouse", "the drowned keeper", lambda p: p.quests.get("dark_lamp") == "keeper")
)


@on_kill.listen()
def _keeper_dies(p: Player, target: str) -> None:
    if target == "the drowned keeper" and p.quests.get("dark_lamp") == "keeper":
        p.quests["dark_lamp"] = "won"
        say("The water takes him back.", "bcyan")

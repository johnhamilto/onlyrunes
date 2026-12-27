"""Buttons for the sawmill, your house and the carpenters."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.core.buttons import Button, Group, room_buttons
from onlyrunes.core.player import Player, has_upgrade
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.house.building import FURNITURE, SAW
from onlyrunes.systems.house.comforts import meals_ready
from onlyrunes.systems.house.contracts import CARPENTERS
from onlyrunes.systems.house.portal import portal_rooms
from onlyrunes.systems.skills.nests import nests_ready


@room_buttons(order=90)
def _carpentry(p: Player) -> Iterator[Group]:
    if not p.members:
        return
    if p.location == "sawmill":
        for logs in SAW:
            if p.has(logs):
                yield Group(logs, "item", [f"saw {logs} all"])
    elif p.location == "your_house":
        yield from _your_house(p)
    elif p.location in CARPENTERS:
        job = p.carpentry.job
        button: Button = "contract go"
        if not job:
            button = "contract new"
        elif job.town == p.location:
            button = "contract fix"
        yield Group(CARPENTERS[p.location][1], "npc", [button, "contract"])


def _your_house(p: Player) -> Iterator[Group]:
    """One group for each thing you have built, so that they wrap on a narrow screen."""
    can = [
        (xp, name)
        for name, (level, mats, xp, _d) in FURNITURE.items()
        if p.lvl("construction") >= level and all(p.has(i, q) for i, q in mats.items())
    ]
    build = [f"build {max(can)[1]} all"] if can else []
    yield Group("your house", "thing", ["build", *build], words=("house",))
    yield Group("projects", "thing", ["upgrades"])
    nests = nests_ready(p)
    cape = any(p.has(f"{skill} cape") for skill in SKILLS)
    for name, ready, button in (
        ("bird table", nests, (f"nests ({nests})", "nests")),
        ("pool", has_upgrade(p, "restoration pool"), "bathe"),
        ("pantry", has_upgrade(p, "pantry") and meals_ready(p) and p.hp < p.max_hp + 10, "feast"),
        ("servant", has_upgrade(p, "servant") and any(p.has(logs) for logs in SAW), "servant"),
        ("rune altar", has_upgrade(p, "rune altar") and p.has("rune essence"), "craftrune all"),
        ("cape rack", has_upgrade(p, "cape rack"), "rack all" if cape else "rack"),
    ):
        if ready:
            yield Group(name, "thing", [button])
    if has_upgrade(p, "boss portals"):
        for boss in portal_rooms(p):
            yield Group(boss, "thing", [f"portal {boss}"])

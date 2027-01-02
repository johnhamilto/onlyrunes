"""Buttons for monsters, people and stalls."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.core.buttons import Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, NPC_NAMES
from onlyrunes.systems.combat.boss_access import boss_auto_block
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.quests.spawns import room_monsters

#: who a description means by its crowds
_CROWD = {
    "man": ("townsfolk", "locals", "people", "men", "pedestrians"),
    "woman": ("women", "townswomen"),
    "guard": ("guardsmen", "watchmen", "guards"),
    "knight of ardougne": ("Knights of Ardougne", "knights"),
    "vyre": ("Vyres", "vyres"),
    "elf": ("Elves", "elves"),
    "tzhaar-hur": ("TzHaar-Hur traders", "TzHaar-Hur"),
}


@room_buttons(order=10)
def _monsters(p: Player) -> Iterator[Group]:
    for name in room_monsters(p):
        auto = [f"fight {name} auto 5", f"fight {name} auto all"]
        if MONSTERS[name].get("boss") and boss_auto_block(p, name):
            auto = []  # bosses: after enough kills
        steal = [f"pickpocket {name}"] if name in room_view(p).get("pickpocket", []) else []
        yield Group(name, "npc", [f"fight {name}", *auto, *steal, f"examine {name}"])


@room_buttons(order=30)
def _people(p: Player) -> Iterator[Group]:
    room = room_view(p)
    npc = room.get("npc") or []
    keys = npc if isinstance(npc, list) else [npc]
    for key in keys:
        name = NPC_NAMES.get(key, "someone to talk to")
        yield Group(name, "npc", [(f"talk {name}", f"talk {name}" if len(keys) > 1 else "talk")])
    for target in room.get("pickpocket", []):
        if target not in room_monsters(p):  # else with the rest of what you can do to it
            buttons = [f"pickpocket {target}", f"pickpocket {target} all"]
            yield Group(target, "npc", [*buttons], words=_CROWD.get(target, ()))
    for stall in room.get("stalls", []):
        yield Group(stall, "thing", [f"steal {stall}"])


@room_buttons(order=60)
def _slayer_rewards(p: Player) -> Iterator[Group]:
    if p.location == "edgeville" and p.members:
        yield Group("slayer rewards", "npc", ["slayerbuy"])

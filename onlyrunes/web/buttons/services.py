"""Buttons for banks, shops, furnaces, altars and other services."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.core.buttons import Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.core.tables import TRAVEL_HUBS
from onlyrunes.systems.house.upgrades import room_view

#: what the room has -> its name, what to do there, and what a description may call it
_SERVICES: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "bank": ("bank", "bank", ("banker", "bankers", "vault")),
    "shop": ("shop", "shop", ("store", "shopkeeper", "trader", "merchant", "outfitter")),
    "ge": ("Grand Exchange", "ge", ("exchange", "clerks", "traders")),
    "range": ("cooking range", "cook", ("range", "stove", "kitchen", "oven", "cooking fire")),
    "furnace": ("furnace", "smelt", ("furnaces", "forge")),
    "anvil": ("anvil", "smith", ("anvils", "smithy")),
    "spinning_wheel": ("spinning wheel", "spin", ()),
    "tanner": ("tanner", "tan", ("tannery",)),
}


@room_buttons(order=100)
def _services(p: Player) -> Iterator[Group]:
    room = room_view(p)
    for flag, (name, command, words) in _SERVICES.items():
        if room.get(flag):
            more = ["deposit all"] if flag == "bank" else []
            yield Group(name, "thing", [command, *more], words=words)
    if room.get("prayer_altar"):
        yield Group("prayer altar", "thing", ["pray recharge"], words=("altar",))
    if p.location in TRAVEL_HUBS.values():
        yield Group("a place to rest", "thing", ["rest"])

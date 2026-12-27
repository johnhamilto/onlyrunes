"""Buttons for banks, shops, furnaces, altars and other services."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.core.buttons import Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.core.tables import TRAVEL_HUBS
from onlyrunes.systems.house.upgrades import room_view

#: what the room has -> the label, and the command
_SERVICES = {
    "bank": ("Bank", "bank"),
    "shop": ("Shop", "shop"),
    "ge": ("Grand Exchange", "ge"),
    "range": ("Cook", "cook"),
    "furnace": ("Smelt", "smelt"),
    "anvil": ("Smith", "smith"),
    "spinning_wheel": ("Spin", "spin"),
    "tanner": ("Tan", "tan"),
}


@room_buttons(order=100)
def _services(p: Player) -> Iterator[Group]:
    room = room_view(p)
    for flag, button in _SERVICES.items():
        if room.get(flag):
            yield Group(button[0], "service", [button])
    if room.get("prayer_altar"):
        yield Group("prayer altar", "service", [("Recharge prayer", "pray recharge")])
    if p.location in TRAVEL_HUBS.values():
        yield Group("rest spot", "service", [("Rest (restore energy)", "rest")])

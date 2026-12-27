"""Buttons for trees, rocks, water, crops and animals."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.content.asgarnia.wyson import MOLE_PARTS
from onlyrunes.core.buttons import Button, Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.skills.farming import SEEDS, crop_name, patch_seed, patch_state
from onlyrunes.systems.skills.gardeners import GARDENERS

_ANIMALS: dict[str, list[tuple[str, Button]]] = {
    "lumbridge_farm": [
        ("chicken coop", ("Collect egg", "collect")),
        ("cow", ("Milk", "milk")),
        ("wheat field", ("Pick", "pick")),
        ("sheep", ("Shear", "shear")),
    ],
    "cow_field": [("sheep", ("Shear", "shear"))],
    "windmill": [("hopper", ("Mill flour", "mill"))],
}


@room_buttons(order=20)
def _gathering(p: Player) -> Iterator[Group]:
    room = room_view(p)
    for tree in room.get("trees", []):
        yield Group(
            "tree" if tree == "tree" else f"{tree} tree",
            "tree",
            [("Chop", f"chop {tree}"), ("All", f"chop {tree} all")],
        )
    for rock in room.get("rocks", []):
        yield Group(
            f"{rock} rocks", "rock", [("Mine", f"mine {rock}"), ("All", f"mine {rock} all")]
        )
    if room.get("fish_tools"):
        yield Group("fishing spot", "fish", [("Fish", "fish"), ("All", "fish all")])


@room_buttons(order=40)
def _plants(p: Player) -> Iterator[Group]:
    for item in room_view(p).get("pick", []):
        yield Group(item, "gather", [("Pick", f"pick {item}")])


def _patch(p: Player, kind: str) -> Group:
    crop, seed = p.farm.get(f"{p.location}:{kind}"), patch_seed(p, kind)
    farm = f"farm {crop_name(seed)}" if seed else f"farm {kind}"
    everything = ("All", farm + " all")
    if crop:
        ready, left = patch_state(p, crop)
        return Group(
            f"{crop_name(crop['seed'])} " + ("ready" if ready else f"~{left}"),
            "gather",
            [("Pick" if ready else "Water", farm), everything],
        )
    if seed:
        return Group(f"{kind} patch", "gather", [(f"Plant {crop_name(seed)}", farm), everything])
    return Group(f"{kind} patch", "gather", [("No seeds", "farm")])


@room_buttons(order=41)
def _patches(p: Player) -> Iterator[Group]:
    for kind in room_view(p).get("patches", []):
        yield _patch(p, kind)


@room_buttons(order=42)
def _gardeners(p: Player) -> Iterator[Group]:
    if p.location in GARDENERS and p.members:
        name, level, fee = GARDENERS[p.location]
        button = ("Hire?", "hire")
        if p.location in p.gardeners:
            button = ("Report", "gardeners")
        elif p.lvl("farming") >= level and p.has("coins", fee):
            button = (f"Hire ({fee:,})", "hire gardener")
        yield Group(name, "gather", [button])
    parts = sum(p.count(i) for i in MOLE_PARTS)
    if p.location == "falador_park" and parts:
        yield Group(f"mole parts {parts}", "gather", [("Trade", "wyson all")])
    if room_view(p).get("bank") and p.gardeners and any(p.has(seed) for seed in SEEDS):
        yield Group("seeds", "gather", [("Bank them", "deposit seeds")])


@room_buttons(order=80)
def _animals(p: Player) -> Iterator[Group]:
    for name, button in _ANIMALS.get(p.location, []):
        yield Group(name, "gather", [button])
